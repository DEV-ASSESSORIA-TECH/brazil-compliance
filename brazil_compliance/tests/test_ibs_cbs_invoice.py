from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from brazil_compliance.validators import ibs_cbs

NORMAL = "3 - Regime Normal"
SIMPLES = "1 - Simples Nacional"
ABOVE_SUBLIMIT = "2 - Simples Nacional - excesso de sublimite de receita bruta"
MEI = "4 - Simples Nacional - Microempreendedor Individual (MEI)"
SOFTWARE, WORKS = "010101", "070201"
FULL, PROFESSIONS, PROUNI, EXPORT = "000001", "200052", "200025", "410004"
FIXED, DEFERRED, GOODS, EXPIRED = "221001", "515001", "620001", "220001"
NOT_REVENUE, NOT_IN_SIMPLES = "410999", "010001"
INDICATOR, OTHER_INDICATOR, GOODS_INDICATOR = "100301", "100302", "010201"
TEST, CHARGED = "2027-01-10", "2027-03-01"
CBS_ACCOUNT, IBS_ACCOUNT = "Brazil Test CBS", "Brazil Test IBS"
SANTOS = "3548500"


class TestIbsCbsInInvoice(IntegrationTestCase):
	"""Runs the hook on unsaved invoices: a site without the setup wizard has no Company to invoice."""

	def setUp(self):
		self.company = frappe._dict(
			name="Brazil Test IBS Company", country="Brazil", default_currency="BRL", br_crt=NORMAL
		)
		original = frappe.get_cached_doc

		def fake(doctype, *args, **kwargs):
			if doctype == "Company" and args[0] == self.company.name:
				return self.company
			return original(doctype, *args, **kwargs)

		patcher = patch.object(frappe, "get_cached_doc", fake)
		patcher.start()
		self.addCleanup(patcher.stop)

		# The rates of the Simples Nacional have their own tests, with the revenue of the company.
		self.simples_rates = ({"CBS": 1.73, "IBS": 0.02}, None)
		patcher = patch.object(ibs_cbs, "get_document_rates", lambda *args: self.simples_rates)
		patcher.start()
		self.addCleanup(patcher.stop)

	def tearDown(self):
		frappe.db.rollback()

	def invoice(self, *classifications, service=SOFTWARE, amount=1000, **values):
		doc = frappe.new_doc("Sales Invoice")
		doc.update(
			{
				"company": self.company.name,
				"posting_date": CHARGED,
				"items": [
					{
						"br_national_service": service,
						"br_tax_classification": classification,
						"br_operation_indicator": INDICATOR,
						"base_net_amount": amount,
					}
					for classification in classifications
				],
				**values,
			}
		)
		return doc

	def validate(self, doc):
		"""Validate and return the warnings."""
		frappe.clear_messages()
		ibs_cbs.validate_ibs_cbs(doc)
		return frappe.as_json(frappe.get_message_log())

	def amounts(self, doc):
		return (doc.br_ibs_cbs_base, *(doc.get(field) for field in ibs_cbs.AMOUNTS.values()))

	def simples(self, doc):
		return (
			doc.br_simples_revenue,
			*(doc.get(field) for pair in ibs_cbs.SIMPLES_AMOUNTS.items() for field in pair),
		)

	def test_base_excludes_the_iss_and_items_that_are_not_services(self):
		doc = self.invoice(FULL, br_iss_amount=20)
		doc.append("items", {"base_net_amount": 500})
		self.assertEqual(self.validate(doc), "[]")
		self.assertEqual((doc.br_ibs_cbs_cst, doc.br_operation_indicator), ("000", INDICATOR))
		self.assertEqual(
			(doc.br_cbs_rate, doc.br_ibs_state_rate, doc.br_ibs_municipal_rate), (10.4, 0.05, 0.05)
		)
		self.assertEqual(self.amounts(doc), (980, 101.92, 0.49, 0.49))

	def test_reduction_of_each_tax(self):
		for classification, cbs, ibs, amounts in (
			(PROFESSIONS, 7.28, 0.035, (728, 3.5, 3.5)),
			(PROUNI, 0, 0.02, (0, 2, 2)),
		):
			with self.subTest(classification=classification):
				doc = self.invoice(classification, amount=10000)
				self.assertEqual(self.validate(doc), "[]")
				self.assertAlmostEqual(doc.br_cbs_rate, cbs)
				self.assertAlmostEqual(doc.br_ibs_state_rate, ibs)
				self.assertEqual(self.amounts(doc), (10000, *amounts))

	def test_phase_by_date(self):
		for day, charged, base in (("2026-12-31", 0, 0), (TEST, 0, 1000), (CHARGED, 1, 1000)):
			with self.subTest(day=day):
				doc = self.invoice(FULL, posting_date=day)
				self.assertEqual(self.validate(doc), "[]")
				self.assertEqual((doc.br_ibs_cbs_charged, doc.br_ibs_cbs_base), (charged, base))
		for crt, warns in ((NORMAL, True), (ABOVE_SUBLIMIT, True), (SIMPLES, True), (MEI, False)):
			with self.subTest(day="2028-01-01", crt=crt):
				self.company.br_crt = crt
				doc = self.invoice(FULL, posting_date="2028-01-01")
				self.assertEqual(self.validate(doc) != "[]", warns)
				self.assertEqual(self.amounts(doc), (0, 0, 0, 0))

	def test_simples_nacional(self):
		for crt, regular, day, cbs, ibs in (
			(SIMPLES, 0, CHARGED, 0, 0),
			(SIMPLES, 1, TEST, 104, 0.5),
			(ABOVE_SUBLIMIT, 0, TEST, 0, 0),
			(ABOVE_SUBLIMIT, 0, CHARGED, 0, 0.5),
			(ABOVE_SUBLIMIT, 1, CHARGED, 104, 0.5),
			(MEI, 1, CHARGED, 0, 0),
			(None, 0, CHARGED, 0, 0),
		):
			with self.subTest(crt=crt, regular=regular, day=day):
				self.company.update(br_crt=crt, br_ibs_cbs_regular_regime=regular)
				doc = self.invoice(FULL, posting_date=day)
				self.assertEqual(self.validate(doc), "[]")
				self.assertEqual(doc.br_tax_classification, FULL)
				self.assertEqual((doc.br_cbs_amount, doc.br_ibs_state_amount), (cbs, ibs))
				in_das = not regular and day == CHARGED and crt in (SIMPLES, ABOVE_SUBLIMIT)
				self.assertEqual(bool(doc.br_simples_revenue), in_das)

	def test_simples_nacional_in_the_das(self):
		for crt, ibs, base in ((SIMPLES, (0.02, 0.2), 0), (ABOVE_SUBLIMIT, (0, 0), 980)):
			# Neither the reduction of the classification nor the ISS changes them.
			for classification in (FULL, PROFESSIONS):
				with self.subTest(crt=crt, classification=classification):
					self.company.br_crt = crt
					doc = self.invoice(classification, br_iss_amount=20)
					self.assertEqual(self.validate(doc), "[]")
					self.assertEqual(self.simples(doc), (1000, 1.73, 17.3, *ibs))
					self.assertEqual((doc.br_ibs_cbs_base, doc.br_cbs_amount), (base, 0))

	def test_revenue_of_the_classification_in_simples_nacional(self):
		self.company.br_crt = SIMPLES
		for classification, revenue, warns in (
			(EXPORT, 1000, False),
			(NOT_REVENUE, 0, False),
			(NOT_IN_SIMPLES, 0, True),
			(GOODS, 0, True),
			(None, 0, True),
		):
			with self.subTest(classification=classification):
				doc = self.invoice(classification)
				self.assertEqual(self.validate(doc) != "[]", warns)
				self.assertEqual(self.simples(doc), (revenue, 0, 0, 0, 0))

	def test_missing_data_of_the_simples_nacional(self):
		self.simples_rates = ({}, "the revenue is not informed")
		for crt, base in ((SIMPLES, 0), (ABOVE_SUBLIMIT, 1000)):
			with self.subTest(crt=crt):
				self.company.br_crt = crt
				doc = self.invoice(FULL)
				self.assertIn("the revenue is not informed", self.validate(doc))
				self.assertEqual(self.simples(doc), (0, 0, 0, 0, 0))
				# The IBS out of the DAS does not depend on them.
				self.assertEqual(doc.br_ibs_cbs_base, base)

	def test_operation_without_taxation_has_no_amounts(self):
		doc = self.invoice(EXPORT)
		self.assertEqual(self.validate(doc), "[]")
		self.assertEqual((doc.br_ibs_cbs_cst, *self.amounts(doc)), ("410", 0, 0, 0, 0))

	def test_not_calculated_with_a_warning(self):
		for classification in (None, FIXED, DEFERRED, GOODS, EXPIRED):
			with self.subTest(classification=classification):
				doc = self.invoice(classification)
				self.assertNotEqual(self.validate(doc), "[]")
				self.assertEqual(self.amounts(doc), (0, 0, 0, 0))
		for indicator in (None, GOODS_INDICATOR):
			with self.subTest(indicator=indicator):
				doc = self.invoice(FULL)
				doc.items[0].br_operation_indicator = indicator
				self.assertNotEqual(self.validate(doc), "[]")
				self.assertEqual(self.amounts(doc), (0, 0, 0, 0))
		doc = self.invoice(FULL)
		doc.flags.br_iss_is_unknown = True
		self.assertNotEqual(self.validate(doc), "[]")
		customer = frappe.get_doc(
			{"doctype": "Customer", "customer_name": "Brazil Test IBS", "br_public_administration": 1}
		).insert()
		doc = self.invoice(FULL, customer=customer.name)
		self.assertNotEqual(self.validate(doc), "[]")
		self.assertEqual(self.amounts(doc), (0, 0, 0, 0))

	def test_default_follows_the_items_and_a_chosen_value_is_kept(self):
		doc = self.invoice(FULL)
		self.validate(doc)
		doc.items[0].br_tax_classification = PROFESSIONS
		self.validate(doc)
		self.assertEqual(doc.br_tax_classification, PROFESSIONS)
		doc.update({"br_tax_classification": EXPORT, "br_operation_indicator": OTHER_INDICATOR})
		doc.items[0].br_tax_classification = FULL
		self.validate(doc)
		self.assertEqual((doc.br_tax_classification, doc.br_operation_indicator), (EXPORT, OTHER_INDICATOR))

	def test_items_with_different_classifications_have_no_default(self):
		doc = self.invoice(FULL, PROFESSIONS)
		self.assertNotEqual(self.validate(doc), "[]")
		self.assertFalse(doc.br_tax_classification)
		doc.br_tax_classification = FULL
		self.assertEqual(self.validate(doc), "[]")
		self.assertEqual(doc.br_ibs_cbs_base, 2000)

	def test_different_services_are_not_calculated(self):
		doc = self.invoice(FULL, FULL)
		doc.items[1].br_national_service = WORKS
		# The ISS warns about them.
		self.assertEqual(self.validate(doc), "[]")
		self.assertEqual(self.amounts(doc), (0, 0, 0, 0))

	def test_return_repeats_its_invoice(self):
		# The Company and the item have changed since the invoice.
		self.company.br_crt = SIMPLES
		values = {
			"br_tax_classification": PROFESSIONS,
			"br_operation_indicator": INDICATOR,
			"br_ibs_cbs_cst": "200",
			"br_ibs_cbs_charged": 0,
			"br_cbs_rate": 7.28,
			"br_ibs_state_rate": 0.035,
			"br_ibs_municipal_rate": 0.035,
			"br_ibs_cbs_base": 980,
		}
		for invoice, expected in ((values, (-490, -35.67, -0.17, -0.17)), ({}, (0, 0, 0, 0))):
			doc = self.invoice(
				FULL, amount=-500, br_iss_amount=-10, is_return=1, return_against="Brazil Test Invoice"
			)
			with (
				self.subTest(invoice=invoice),
				patch.object(ibs_cbs.frappe.db, "get_value", return_value=frappe._dict(invoice)),
			):
				self.assertEqual(self.validate(doc), "[]")
				self.assertEqual(doc.br_tax_classification, invoice.get("br_tax_classification"))
				self.assertEqual(self.amounts(doc), expected)

	def test_return_in_simples_nacional(self):
		self.simples_rates = ({"CBS": 9, "IBS": 9}, None)
		invoice = frappe._dict(
			br_tax_classification=FULL,
			br_simples_cbs_rate=1.73,
			br_simples_ibs_rate=0.02,
			br_simples_revenue=1000,
		)
		doc = self.invoice(FULL, amount=-500, is_return=1, return_against="Brazil Test Invoice")
		with patch.object(ibs_cbs.frappe.db, "get_value", return_value=invoice):
			self.assertEqual(self.validate(doc), "[]")
		self.assertEqual(self.simples(doc), (-500, 1.73, -8.65, 0.02, -0.1))
		self.assertEqual(doc.br_ibs_cbs_base, 0)

	def with_taxes(self, cbs=0, ibs=0, classification=FULL, before=None, **values):
		"""Invoice with the rows of a template, after the rates are set."""
		self.company.update(br_cbs_payable_account=CBS_ACCOUNT, br_ibs_payable_account=IBS_ACCOUNT)
		taxes = [
			{"account_head": account, "charge_type": "On Net Total", "rate": rate}
			for account, rate in ((CBS_ACCOUNT, cbs), (IBS_ACCOUNT, ibs))
		]
		doc = self.invoice(classification, taxes=taxes, set_posting_time=1, **values)
		doc._doc_before_save = before
		ibs_cbs.set_tax_rates(doc)
		return doc

	def tax_rates(self, doc):
		return tuple(tax.rate for tax in doc.taxes)

	def test_tax_rates(self):
		for crt, regular, classification, day, expected in (
			(NORMAL, 0, FULL, CHARGED, (10.4, 0.1)),
			(NORMAL, 0, PROFESSIONS, CHARGED, (7.28, 0.07)),
			(NORMAL, 0, EXPORT, CHARGED, (0, 0)),
			# Only a test, whatever is missing to calculate it.
			(NORMAL, 0, FULL, TEST, (0, 0)),
			(NORMAL, 0, None, TEST, (0, 0)),
			(NORMAL, 0, FULL, "2026-12-31", (0, 0)),
			(SIMPLES, 0, FULL, CHARGED, (0, 0)),
			(SIMPLES, 1, FULL, CHARGED, (10.4, 0.1)),
			(ABOVE_SUBLIMIT, 0, FULL, CHARGED, (0, 0.1)),
			(MEI, 0, FULL, CHARGED, (0, 0)),
			# Unknown: the typed rate is kept.
			(NORMAL, 0, None, CHARGED, (3, 2)),
			(NORMAL, 0, FIXED, CHARGED, (3, 2)),
			(NORMAL, 0, FULL, "2028-01-01", (3, 2)),
			(None, 0, FULL, CHARGED, (3, 2)),
		):
			with self.subTest(crt=crt, regular=regular, classification=classification, day=day):
				self.company.update(br_crt=crt, br_ibs_cbs_regular_regime=regular)
				doc = self.with_taxes(3, 2, classification, posting_date=day)
				self.assertEqual(self.tax_rates(doc), expected)

	def test_calculated_tax_rate_does_not_stay_when_unknown(self):
		before = self.with_taxes()
		self.validate(before)
		doc = self.with_taxes(10.4, 2, FIXED, before=before)
		self.assertEqual(self.tax_rates(doc), (0, 2))

	def test_tax_rates_are_not_changed(self):
		doc = self.with_taxes(3, 2, is_return=1, return_against="Brazil Test Invoice")
		self.assertEqual(self.tax_rates(doc), (3, 2))
		doc = self.with_taxes(3, 2)
		doc.append("items", {"base_net_amount": 500})
		doc.taxes[0].rate = 3
		ibs_cbs.set_tax_rates(doc)
		self.assertEqual(self.tax_rates(doc), (3, 0.1))

	def test_difference_from_the_taxes_warns(self):
		doc = self.with_taxes()
		message = self.validate(doc)
		self.assertIn(CBS_ACCOUNT, message)
		self.assertIn(IBS_ACCOUNT, message)
		for tax, amount in zip(doc.taxes, (104, 1), strict=True):
			tax.base_tax_amount_after_discount_amount = amount
		self.assertEqual(self.validate(doc), "[]")
		doc.posting_date = TEST
		self.assertIn(CBS_ACCOUNT, self.validate(doc))

	def test_does_not_apply(self):
		for country, service, values in (
			("Portugal", SOFTWARE, {}),
			("Brazil", None, {}),
			("Brazil", SOFTWARE, {"is_opening": "Yes"}),
		):
			with self.subTest(country=country, service=service, values=values):
				self.company.country = country
				doc = self.invoice(FULL, service=service, br_tax_classification=FULL, **values)
				self.assertEqual(self.validate(doc), "[]")
				self.assertFalse(any(doc.get(field) for field in ibs_cbs.FIELDS))


class TestIbsCbsInTheLedger(IntegrationTestCase):
	"""Submits invoices of a new company, with its accounts and templates."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		# The setup wizard creates them.
		cls.record("Warehouse Type", {"name": "Transit"})
		cls.record("Party Type", {"party_type": "Customer", "account_type": "Receivable"})
		cls.company = (
			frappe.get_doc(
				{
					"doctype": "Company",
					"company_name": "Brazil IBS Ledger",
					"abbr": "BIL",
					"country": "Brazil",
					"br_crt": NORMAL,
					"br_tax_regime": "Lucro Presumido",
					"br_ibge_municipality_code": SANTOS,
				}
			)
			.insert()
			.name
		)
		cls.customer = cls.record("Customer", {"customer_name": "Brazil IBS Ledger Customer"})
		cls.uom = cls.record("UOM", {"uom_name": "Brazil Test Unit"})
		cls.price_list = cls.record(
			"Price List", {"price_list_name": "Brazil Test Prices", "selling": 1, "currency": "BRL"}
		)
		if not frappe.db.exists(
			"Fiscal Year", {"year_start_date": ["<=", TEST], "year_end_date": [">=", CHARGED], "disabled": 0}
		):
			cls.record(
				"Fiscal Year",
				{"year": "Brazil 2027", "year_start_date": "2027-01-01", "year_end_date": "2027-12-31"},
			)
		cls.record(
			"BR ISS Rate",
			{"municipality": SANTOS, "national_service": SOFTWARE, "rate": 5, "from_date": "2020-01-01"},
		)

	@staticmethod
	def record(doctype, values):
		return (
			frappe.db.exists(doctype, values) or frappe.get_doc({"doctype": doctype, **values}).insert().name
		)

	def submit(self, template, posting_date=CHARGED, **values):
		company = frappe.get_doc("Company", self.company)
		doc = frappe.get_doc(
			{
				"doctype": "Sales Invoice",
				"company": self.company,
				"customer": self.customer,
				"set_posting_time": 1,
				"posting_date": posting_date,
				"due_date": posting_date,
				"currency": "BRL",
				"conversion_rate": 1,
				"selling_price_list": self.price_list,
				"price_list_currency": "BRL",
				"plc_conversion_rate": 1,
				"taxes_and_charges": f"{template} - BIL",
				"items": [
					{
						"item_name": "Suporte",
						"description": "Suporte",
						"uom": self.uom,
						"conversion_factor": 1,
						"qty": 1,
						"rate": 1000,
						"income_account": company.default_income_account,
						"cost_center": company.cost_center,
						"br_national_service": SOFTWARE,
						"br_tax_classification": FULL,
						"br_operation_indicator": INDICATOR,
					}
				],
				**values,
			}
		)
		doc.append_taxes_from_master()
		frappe.clear_messages()
		doc.insert()
		self.assertNotIn("in the taxes", frappe.as_json(frappe.get_message_log()))
		doc.submit()
		return doc

	def ledger(self, doc):
		"""Balance by account name."""
		return {
			row.account_name: row.debit - row.credit
			for row in frappe.get_all(
				"GL Entry",
				{"voucher_no": doc.name, "is_cancelled": 0},
				["account.account_name as account_name", "debit", "credit"],
			)
		}

	def test_ledger(self):
		income = "Receita de Prestação de Serviços"
		for template, day, values, expected in (
			# As in the NFS-e: the net amount plus the CBS and the IBS, over 950.
			(
				"ISS a Recolher",
				CHARGED,
				{},
				{
					"Clientes": 1099.75,
					income: -1000,
					"(-) ISS sobre Serviços": 50,
					"ISS a Recolher": -50,
					"CBS a Recolher": -98.8,
					"IBS a Recolher": -0.95,
				},
			),
			(
				"ISS Retido pelo Cliente",
				CHARGED,
				{"br_iss_withheld": 1},
				{
					"Clientes": 1049.75,
					income: -1000,
					"(-) ISS sobre Serviços": 50,
					"CBS a Recolher": -98.8,
					"IBS a Recolher": -0.95,
				},
			),
			(
				"ISS a Recolher",
				TEST,
				{},
				{"Clientes": 1000, income: -1000, "(-) ISS sobre Serviços": 50, "ISS a Recolher": -50},
			),
		):
			with self.subTest(template=template, day=day):
				doc = self.submit(template, day, **values)
				self.assertEqual(doc.br_ibs_cbs_base, 950)
				ledger = self.ledger(doc)
				self.assertEqual(ledger.keys(), expected.keys())
				for account, balance in expected.items():
					self.assertAlmostEqual(ledger[account], balance, 2, account)

	def test_simples_nacional_in_the_regular_regime(self):
		frappe.db.set_value("Company", self.company, {"br_crt": SIMPLES, "br_ibs_cbs_regular_regime": 1})
		frappe.clear_document_cache("Company", self.company)
		doc = self.submit("IBS e CBS")
		self.assertEqual(doc.grand_total, 1105)
		self.assertEqual(
			[(tax.description, tax.rate, tax.tax_amount) for tax in doc.taxes],
			[("CBS", 10.4, 104), ("IBS", 0.1, 1)],
		)
