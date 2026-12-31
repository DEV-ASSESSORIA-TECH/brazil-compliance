from unittest.mock import patch

import frappe
from erpnext.accounts.doctype.purchase_invoice.purchase_invoice import make_debit_note
from erpnext.accounts.doctype.sales_invoice.sales_invoice import make_sales_return
from frappe.tests import IntegrationTestCase

from brazil_compliance.core.taxes.withholdings import COMMISSION, LABOR, PROFESSIONAL
from brazil_compliance.validators import purchase_iss
from brazil_compliance.validators.withholdings import AMOUNTS, FIELDS, RATES, TAXES

NORMAL = "3 - Regime Normal"
SIMPLES = "1 - Simples Nacional"
SIMPLES_OVER_SUBLIMIT = "2 - Simples Nacional - excesso de sublimite de receita bruta"
WITH_PIS_AND_COFINS, WITHOUT_PIS_AND_COFINS = "2027-02-28", "2027-03-01"
SALES_TEMPLATE = "ISS Retido pelo Cliente e Retenções Federais"
PURCHASE_TEMPLATE = "Retenções Federais de Terceiros"
RECOVERABLE = (
	"IRRF a Compensar",
	"PIS Retido a Compensar",
	"COFINS Retida a Compensar",
	"CSLL Retida a Compensar",
	"INSS Retido a Compensar",
)
PAYABLE = (
	"IRRF Retido de Terceiros a Recolher",
	"PIS, COFINS e CSLL Retidos de Terceiros a Recolher",
	"INSS Retido de Terceiros a Recolher",
)


class TestWithholdings(IntegrationTestCase):
	"""Invoices of a new company, with its accounts and templates."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		# The setup wizard creates them.
		cls.record("Warehouse Type", {"name": "Transit"})
		cls.record("Party Type", {"party_type": "Customer", "account_type": "Receivable"})
		cls.record("Party Type", {"party_type": "Supplier", "account_type": "Payable"})
		cls.company = cls.record(
			"Company",
			{
				"company_name": "Brazil Withholdings",
				"abbr": "BWH",
				"country": "Brazil",
				"br_crt": NORMAL,
				"br_tax_regime": "Lucro Presumido",
			},
		)
		cls.uom = cls.record("UOM", {"uom_name": "Brazil Test Unit"})
		cls.price_lists = {
			kind: cls.record(
				"Price List", {"price_list_name": f"Brazil Test {kind}", kind: 1, "currency": "BRL"}
			)
			for kind in ("selling", "buying")
		}
		if not frappe.db.exists(
			"Fiscal Year",
			{"year_start_date": ["<=", "2027-01-01"], "year_end_date": [">=", "2027-12-31"], "disabled": 0},
		):
			cls.record(
				"Fiscal Year",
				{"year": "Brazil 2027", "year_start_date": "2027-01-01", "year_end_date": "2027-12-31"},
			)

	@staticmethod
	def record(doctype, values):
		return (
			frappe.db.exists(doctype, values) or frappe.get_doc({"doctype": doctype, **values}).insert().name
		)

	def setUp(self):
		frappe.db.savepoint("withholdings")
		self.addCleanup(frappe.clear_cache)
		self.addCleanup(frappe.db.rollback, save_point="withholdings")

	def party(self, doctype, **values):
		values = {"br_simples_nacional_option": "Não optante", **values}
		if doctype == "Supplier":
			values.setdefault("country", "Brazil")
		return (
			frappe.get_doc(
				{
					"doctype": doctype,
					f"{doctype.lower()}_name": f"Brazil {frappe.generate_hash(length=8)}",
					**values,
				}
			)
			.insert()
			.name
		)

	def invoice(self, *services, **values):
		"""Saved invoice, with the rows of its template."""
		doc = self.invoice_values(*services, **values)
		doc.append_taxes_from_master()
		if doc.doctype == "Sales Invoice":
			# The municipal rate of the ISS has its own tests.
			doc.taxes[0].rate = 0
		frappe.clear_messages()
		return doc.insert()

	def invoice_values(
		self, *services, doctype="Sales Invoice", party=None, day=WITH_PIS_AND_COFINS, **values
	):
		"""Each service is `(type, price)` or `(type, price, has_inss)`."""
		sales = doctype == "Sales Invoice"
		company = frappe.get_doc("Company", self.company)
		kind = "Customer" if sales else "Supplier"
		price_list = "selling" if sales else "buying"
		return frappe.get_doc(
			{
				"doctype": doctype,
				"company": self.company,
				kind.lower(): self.party(kind, **(party or {})),
				"set_posting_time": 1,
				"posting_date": day,
				"due_date": day,
				"currency": "BRL",
				"conversion_rate": 1,
				f"{price_list}_price_list": self.price_lists[price_list],
				"price_list_currency": "BRL",
				"plc_conversion_rate": 1,
				"taxes_and_charges": f"{SALES_TEMPLATE if sales else PURCHASE_TEMPLATE} - BWH",
				"items": [self.row(sales, company, *service) for service in services],
				**values,
			}
		)

	def row(self, sales, company, service_type, price, has_inss=0):
		return {
			"item_name": "Serviço",
			"description": f"{service_type} {price}",
			"uom": self.uom,
			"conversion_factor": 1,
			"qty": 2,
			"rate": price / 2,
			"cost_center": company.cost_center,
			"income_account" if sales else "expense_account": company.default_income_account
			if sales
			else company.service_expense_account or company.default_expense_account,
			"br_withholding_type": service_type,
			"br_has_inss_withholding": has_inss,
		}

	def messages(self):
		return frappe.as_json(frappe.get_message_log())

	def amounts(self, doc):
		return tuple(doc.get(AMOUNTS[tax]) or 0 for tax in TAXES)

	def ledger(self, doc):
		"""Balance by account name."""
		return {
			row.account_name: frappe.utils.flt(row.debit - row.credit, 2)
			for row in frappe.get_all(
				"GL Entry",
				{"voucher_no": doc.name, "is_cancelled": 0},
				["account.account_name as account_name", "debit", "credit"],
			)
		}

	def test_sales(self):
		doc = self.invoice((LABOR, 5000, 1), br_inss_deductions=1000)
		self.assertEqual((doc.br_withholding_base, doc.br_inss_base), (5000, 4000))
		self.assertEqual(self.amounts(doc), (50, 32.5, 150, 50, 440))
		self.assertEqual(doc.grand_total, 4277.5)
		self.assertNotIn("withholdings of this invoice", self.messages())
		doc.submit()
		ledger = self.ledger(doc)
		self.assertEqual(
			{account: ledger.get(account) for account in ("Clientes", *RECOVERABLE)},
			dict(zip(("Clientes", *RECOVERABLE), (4277.5, 50, 32.5, 150, 50, 440), strict=True)),
		)

		credit_note = make_sales_return(doc.name)
		credit_note.update({"set_posting_time": 1, "posting_date": WITHOUT_PIS_AND_COFINS})
		credit_note.items[0].qty = -1
		credit_note.insert().submit()
		# Half of the invoice, with its rates, whatever the date.
		self.assertEqual(self.amounts(credit_note), (-25, -16.25, -75, -25, -220))
		self.assertEqual((credit_note.br_inss_deductions, credit_note.br_inss_base), (-500, -2000))
		self.assertEqual(credit_note.grand_total, -2138.75)
		self.assertNotIn("withholdings of this invoice", self.messages())

	def test_purchase(self):
		doc = self.invoice((LABOR, 5000, 1), doctype="Purchase Invoice", bill_no="1")
		self.assertEqual(self.amounts(doc), (50, 32.5, 150, 50, 550))
		self.assertEqual(doc.grand_total, 4167.5)
		self.assertNotIn("withholdings of this invoice", self.messages())
		doc.submit()
		ledger = self.ledger(doc)
		self.assertEqual(
			{account: ledger.get(account) for account in ("Fornecedores", *PAYABLE)},
			dict(zip(("Fornecedores", *PAYABLE), (-4167.5, -50, -232.5, -550), strict=True)),
		)
		debit_note = make_debit_note(doc.name)
		debit_note.update({"set_posting_time": 1, "posting_date": WITHOUT_PIS_AND_COFINS})
		debit_note.insert()
		self.assertEqual(debit_note.grand_total, -4167.5)
		self.assertEqual(self.amounts(debit_note), (-50, -32.5, -150, -50, -550))

	def invoice_without_taxes(self, *services, template=None, **values):
		"""As the form saves it when the rows of the template were cleared or never chosen."""
		doc = self.invoice_values(*services, **values)
		doc.taxes_and_charges = template and f"{template} - BWH"
		return doc

	def test_missing_rows_are_added(self):
		service = (PROFESSIONAL, 1000)
		for template in (None, PURCHASE_TEMPLATE):
			with self.subTest(template=template):
				doc = self.invoice_without_taxes(
					service, template=template, doctype="Purchase Invoice", bill_no="1"
				).insert()
				self.assertEqual(doc.taxes_and_charges, f"{PURCHASE_TEMPLATE} - BWH")
				self.assertEqual((len(doc.taxes), doc.grand_total), (3, 938.5))
				self.assertNotIn("withholdings of this invoice", self.messages())
				doc.submit()
		for withheld, title in ((0, "ISS a Recolher e Retenções Federais"), (1, SALES_TEMPLATE)):
			with self.subTest(withheld=withheld):
				doc = self.invoice_without_taxes(service, br_iss_withheld=withheld).insert()
				self.assertEqual(doc.taxes_and_charges, f"{title} - BWH")

	def test_rows_are_not_added_without_a_withholding(self):
		for service, values in (
			((None, 1000), {}),
			((PROFESSIONAL, 100), {}),
			((PROFESSIONAL, 1000), {"br_irrf_waived": 1, "br_social_contributions_waived": 1}),
		):
			with self.subTest(service=service, values=values):
				doc = self.invoice_without_taxes(service, **values).insert()
				self.assertFalse(doc.taxes)

	def test_rows_are_not_added_while_submitting(self):
		doc = self.invoice_without_taxes(
			(PROFESSIONAL, 1000), doctype="Purchase Invoice", bill_no="1"
		).insert()
		frappe.db.delete("Purchase Taxes and Charges", {"parent": doc.name})
		doc = frappe.get_doc(doc.doctype, doc.name)
		frappe.clear_messages()
		doc.submit()
		self.assertEqual((len(doc.taxes), doc.grand_total), (0, 1000))
		self.assertIn("withholdings of this invoice", self.messages())

	def test_iss_paid_in_the_das_is_not_deducted(self):
		frappe.db.set_value("Company", self.company, "br_crt", SIMPLES)
		frappe.clear_document_cache("Company", self.company)
		doc = self.invoice_without_taxes((LABOR, 1000, 1))
		doc.items[0].br_simples_annex = "Anexo IV"
		doc.insert()
		self.assertEqual((doc.br_inss_withheld_amount, doc.grand_total), (110, 890))
		# The template that was added is not a choice, whether the rows were cleared or waived in between.
		doc.taxes = []
		doc.save()
		self.assertEqual(doc.grand_total, 890)
		doc.update({"br_inss_waived": 1, "taxes": []})
		doc.save()
		self.assertEqual((doc.taxes, doc.grand_total), ([], 1000))
		doc.br_inss_waived = 0
		doc.save()
		self.assertEqual(doc.grand_total, 890)
		# The rates of a chosen template are kept.
		doc = self.invoice_without_taxes((LABOR, 1000, 1), template=SALES_TEMPLATE)
		doc.items[0].br_simples_annex = "Anexo IV"
		self.assertEqual(doc.insert().grand_total, 840)
		# Over the sublimit, the ISS is paid as in the regular regime.
		frappe.db.set_value("Company", self.company, "br_crt", SIMPLES_OVER_SUBLIMIT)
		frappe.clear_document_cache("Company", self.company)
		doc = self.invoice_without_taxes((LABOR, 1000, 1))
		doc.items[0].br_simples_annex = "Anexo IV"
		self.assertEqual(doc.insert().taxes_and_charges, "ISS a Recolher e Retenções Federais - BWH")

	def test_payment_after_february_has_no_pis_and_cofins(self):
		for values in ({"due_date": WITHOUT_PIS_AND_COFINS}, {"day": WITHOUT_PIS_AND_COFINS}):
			with self.subTest(values=values):
				# The CSLL of 10.00 alone is not above the minimum.
				doc = self.invoice((PROFESSIONAL, 1000), **values)
				self.assertEqual(self.amounts(doc), (15, 0, 0, 0, 0))
				doc = self.invoice((PROFESSIONAL, 2000), **values)
				self.assertEqual(self.amounts(doc), (30, 0, 0, 20, 0))

	def test_who_withholds(self):
		service = (PROFESSIONAL, 1000)
		for doctype, party, services, expected in (
			("Sales Invoice", {}, [service], (15, 6.5, 30, 10, 0)),
			("Sales Invoice", {}, [(COMMISSION, 1000)], (15, 0, 0, 0, 0)),
			# The row has the amount: a rate over all the items would be rounded by ERPNext.
			("Sales Invoice", {}, [service, (None, 500)], (15, 6.5, 30, 10, 0)),
			("Sales Invoice", {}, [(PROFESSIONAL, 100000), (None, 33333)], (1500, 650, 3000, 1000, 0)),
			("Purchase Invoice", {}, [(PROFESSIONAL, 100000), (None, 33333)], (1500, 650, 3000, 1000, 0)),
			# The IRRF of 7.50 is below the minimum.
			("Sales Invoice", {}, [(PROFESSIONAL, 500)], (0, 3.25, 15, 5, 0)),
			("Sales Invoice", {"customer_type": "Individual"}, [service], (0, 0, 0, 0, 0)),
			# A CPF is of a person, whatever the type.
			("Sales Invoice", {"tax_id": "529.982.247-25"}, [service], (0,) * 5),
			("Purchase Invoice", {"tax_id": "529.982.247-25"}, [service], (0,) * 5),
			(
				"Sales Invoice",
				{"br_simples_nacional_option": "ME/EPP"},
				[(LABOR, 1000, 1)],
				(0, 0, 0, 0, 110),
			),
			("Purchase Invoice", {"br_simples_nacional_option": "ME/EPP"}, [(LABOR, 1000, 1)], (0,) * 5),
			("Purchase Invoice", {"supplier_type": "Individual"}, [service], (0,) * 5),
			("Purchase Invoice", {"country": "Portugal"}, [service], (0,) * 5),
		):
			with self.subTest(doctype=doctype, party=party, services=services):
				doc = self.invoice(*services, doctype=doctype, party=party, bill_no="1")
				self.assertEqual(self.amounts(doc), expected)
				self.assertAlmostEqual(doc.net_total - doc.grand_total, sum(expected), 2)
				self.assertNotIn("withholdings of this invoice", self.messages())

	def test_company_in_simples_nacional(self):
		frappe.db.set_value("Company", self.company, "br_crt", SIMPLES)
		frappe.clear_document_cache("Company", self.company)
		for annex, expected in (("Anexo III", 0), ("Anexo IV", 110)):
			with self.subTest(annex=annex):
				doc = self.invoice((LABOR, 1000, 1))
				doc.items[0].br_simples_annex = annex
				doc.save()
				self.assertEqual(self.amounts(doc), (0, 0, 0, 0, expected))
				self.assertEqual(doc.grand_total, 1000 - expected)

	def test_only_the_annex_iv_has_inss_in_simples_nacional(self):
		frappe.db.set_value("Company", self.company, "br_crt", SIMPLES)
		frappe.clear_document_cache("Company", self.company)
		doc = self.invoice((LABOR, 1000, 1), (LABOR, 600, 1))
		doc.items[0].br_simples_annex, doc.items[1].br_simples_annex = "Anexo IV", "Anexo III"
		doc.save()
		self.assertEqual((doc.br_inss_base, self.amounts(doc)), (1000, (0, 0, 0, 0, 110)))
		self.assertEqual(doc.grand_total, 1490)
		doc.submit()
		frappe.db.set_value("Company", self.company, "br_crt", NORMAL)
		frappe.clear_document_cache("Company", self.company)
		credit_note = make_sales_return(doc.name)
		credit_note.update({"set_posting_time": 1, "posting_date": WITHOUT_PIS_AND_COFINS})
		credit_note.insert()
		self.assertEqual((credit_note.br_inss_base, credit_note.grand_total), (-1000, -1490))

	def get_account(self, account_name):
		return frappe.db.get_value("Account", {"company": self.company, "account_name": account_name})

	def set_company_account(self, field, account_name):
		account = self.get_account(account_name)
		frappe.db.set_value("Company", self.company, field, account)
		frappe.clear_document_cache("Company", self.company)

	def test_taxes_with_the_same_account_share_the_row(self):
		self.set_company_account("br_pis_recoverable_account", "COFINS Retida a Compensar")
		doc = self.invoice((PROFESSIONAL, 1000))
		row = next(
			tax for tax in doc.taxes if tax.account_head == self.get_account("COFINS Retida a Compensar")
		)
		self.assertEqual((row.rate, row.tax_amount), (-3.65, -36.5))
		self.assertEqual(doc.grand_total, 938.5)
		self.assertNotIn("withholdings of this invoice", self.messages())

	def test_the_shared_row_has_the_sum_of_the_rounded_amounts(self):
		doc = self.invoice((LABOR, 1000.51), doctype="Purchase Invoice", bill_no="1")
		self.assertEqual(self.amounts(doc), (10.01, 6.5, 30.02, 10.01, 0))
		row = next(tax for tax in doc.taxes if "PIS, COFINS e CSLL" in tax.account_head)
		self.assertEqual((row.charge_type, row.tax_amount), ("Actual", 46.53))

	def test_return_warns_when_the_accounts_changed(self):
		doc = self.invoice((LABOR, 5000, 1), br_inss_deductions=1000).submit()
		self.set_company_account("br_inss_recoverable_account", "Clientes")
		credit_note = make_sales_return(doc.name)
		credit_note.update({"set_posting_time": 1, "posting_date": WITHOUT_PIS_AND_COFINS})
		credit_note.items[0].qty = -1
		frappe.clear_messages()
		credit_note.insert()
		self.assertIn("withholdings of this invoice", self.messages())

	def test_waivers(self):
		doc = self.invoice((LABOR, 1000.51, 1), br_irrf_waived=1, br_inss_waived=1)
		self.assertEqual(self.amounts(doc), (0, 6.5, 30.02, 10.01, 0))
		doc.update({"br_irrf_waived": 0, "br_inss_waived": 0, "br_social_contributions_waived": 1})
		doc.save()
		self.assertEqual(self.amounts(doc), (10.01, 0, 0, 0, 110.06))
		self.assertAlmostEqual(doc.net_total - doc.grand_total, 120.07, 2)

	def test_calculated_rates_do_not_stay_when_the_service_changes(self):
		doc = self.invoice((LABOR, 1000, 1))
		self.assertTrue(any(tax.rate for tax in doc.taxes))
		doc.items[0].update({"br_withholding_type": None, "br_has_inss_withholding": 0})
		doc.save()
		self.assertEqual(doc.grand_total, 1000)
		self.assertFalse(any(doc.get(field) for field in FIELDS))

	def test_rows_follow_the_items(self):
		doc = self.invoice((PROFESSIONAL, 1000), (None, 500))
		irrf = next(tax for tax in doc.taxes if tax.account_head == self.get_account("IRRF a Compensar"))
		self.assertEqual((irrf.charge_type, irrf.tax_amount), ("Actual", -15))
		doc.items[0].rate = 1000
		doc.save()
		self.assertEqual((irrf.charge_type, irrf.tax_amount), ("Actual", -30))
		doc.items[1].br_withholding_type = PROFESSIONAL
		doc.save()
		self.assertEqual((irrf.charge_type, irrf.rate, irrf.tax_amount), ("On Net Total", -1.5, -37.5))
		doc.items[1].br_withholding_type = None
		doc.save()
		for row in doc.items:
			row.br_withholding_type = None
		doc.save()
		self.assertEqual((irrf.charge_type, irrf.rate, doc.grand_total), ("On Net Total", 0, 2500))

	def test_typed_rates_of_a_public_body_are_kept(self):
		doc = self.invoice((LABOR, 1000, 1), party={"br_public_administration": 1})
		self.assertIn("public bodies", self.messages())
		self.assertEqual(self.amounts(doc), (0, 0, 0, 0, 110))
		irrf = next(tax for tax in doc.taxes if tax.account_head == self.get_account("IRRF a Compensar"))
		irrf.rate = -4.8
		frappe.clear_messages()
		doc.save()
		self.assertEqual(doc.grand_total, 842)
		self.assertNotIn("withholdings of this invoice", self.messages())

	def test_different_types_are_not_calculated(self):
		doc = self.invoice((PROFESSIONAL, 1000), (LABOR, 1000, 1))
		self.assertIn("different types", self.messages())
		self.assertEqual(self.amounts(doc), (0, 0, 0, 0, 110))
		self.assertEqual(doc.grand_total, 1890)

	def test_different_types_do_not_matter_without_a_withholding(self):
		doc = self.invoice(
			(PROFESSIONAL, 1000),
			(LABOR, 1000),
			doctype="Purchase Invoice",
			party={"br_simples_nacional_option": "MEI"},
		)
		self.assertNotIn("different types", self.messages())
		self.assertEqual(doc.grand_total, 2000)

	def test_discount_on_the_total_is_the_same_in_every_save(self):
		doc = self.invoice(
			(LABOR, 5000, 1),
			doctype="Purchase Invoice",
			bill_no="1",
			apply_discount_on="Grand Total",
			discount_amount=123.45,
		)
		total = doc.grand_total
		for _save in range(3):
			doc.reload()
			doc.save()
			self.assertEqual(doc.grand_total, total)
		# The discount is taken from what is paid: 5000 less the withholdings of 16.65%.
		self.assertAlmostEqual(total, 5000 * (1 - 0.1665) - 123.45, 1)
		self.assertNotIn("withholdings of this invoice", self.messages())
		doc.submit()
		self.assertEqual(doc.grand_total, total)
		debit_note = make_debit_note(doc.name)
		debit_note.insert()
		self.assertAlmostEqual(debit_note.grand_total, -total, 2)

	def test_purchase_iss_is_only_over_the_services(self):
		doc = self.invoice_values(
			(LABOR, 5000, 1),
			(None, 200),
			doctype="Purchase Invoice",
			bill_no="1",
			taxes_and_charges="ISS e Retenções Federais de Terceiros - BWH",
		)
		doc.append_taxes_from_master()
		doc.insert()
		self.assertEqual((doc.taxes[0].tax_amount, doc.grand_total), (250, 4117.5))
		doc.items[0].rate = 2000
		doc.save()
		self.assertEqual(doc.taxes[0].tax_amount, 200)
		# Without the goods the row has its rate again, and with them the rate that was typed.
		goods = doc.items.pop()
		doc.save()
		self.assertEqual((doc.taxes[0].charge_type, doc.taxes[0].rate), ("On Net Total", 5))
		doc.taxes[0].rate = 2
		doc.append("items", {**goods.as_dict(no_default_fields=True), "name": None})
		doc.save()
		self.assertEqual(doc.taxes[0].tax_amount, 80)
		doc.reload()
		doc.submit()
		debit_note = make_debit_note(doc.name)
		debit_note.items = debit_note.items[1:]
		debit_note.insert()
		self.assertEqual(debit_note.taxes[0].tax_amount, 0)

	def mixed_purchase(self, **values):
		doc = self.invoice_values(
			(None, 1000),
			(None, 200),
			doctype="Purchase Invoice",
			bill_no="1",
			taxes_and_charges="ISS Retido de Terceiros - BWH",
			**values,
		)
		doc.items[0].br_national_service = "010101"
		doc.append_taxes_from_master()
		return doc

	def test_return_of_a_purchase_repeats_its_services_and_base(self):
		doc = self.mixed_purchase().insert()
		self.assertEqual(doc.taxes[0].tax_amount, 50)
		doc.submit()
		debit_note = make_debit_note(doc.name)
		# The Item is no longer a service.
		debit_note.items[0].br_national_service = None
		debit_note.insert()
		self.assertEqual((debit_note.taxes[0].tax_amount, debit_note.grand_total), (-50, -doc.grand_total))
		# An invoice from before the calculation over the services.
		doc = self.mixed_purchase()
		doc.bill_no = "2"
		with patch.object(purchase_iss, "get_services", return_value=[]):
			doc.insert()
			doc.submit()
		self.assertEqual(doc.taxes[0].tax_amount, 60)
		debit_note = make_debit_note(doc.name)
		debit_note.insert()
		self.assertEqual((debit_note.taxes[0].tax_amount, debit_note.grand_total), (-60, -doc.grand_total))

	def test_copy_of_a_purchase_keeps_only_what_was_typed(self):
		doc = self.mixed_purchase().insert()
		copy = frappe.copy_doc(doc)
		copy.items[0].rate *= 2
		copy.insert()
		self.assertEqual(copy.taxes[0].tax_amount, 100)
		copy = frappe.copy_doc(doc)
		copy.taxes[0].tax_amount = 33
		copy.insert()
		self.assertEqual(copy.taxes[0].tax_amount, 33)

	def test_purchase_iss_included_in_the_price_is_not_changed(self):
		doc = self.mixed_purchase()
		doc.taxes[0].included_in_print_rate = 1
		purchase_iss.set_tax_row(doc)
		self.assertEqual(doc.taxes[0].charge_type, "On Net Total")

	def test_typed_purchase_iss_is_kept(self):
		doc = self.invoice_values(
			(LABOR, 1000),
			(None, 200),
			doctype="Purchase Invoice",
			taxes_and_charges="ISS Retido de Terceiros - BWH",
		)
		doc.append_taxes_from_master()
		doc.insert()
		self.assertEqual(doc.taxes[0].tax_amount, 50)
		doc.taxes[0].tax_amount = 33
		doc.save()
		doc.items[0].rate = 1000
		doc.save()
		self.assertEqual(doc.taxes[0].tax_amount, 33)

	def test_warnings(self):
		self.invoice((PROFESSIONAL, 1000), party={"br_simples_nacional_option": None})
		self.assertIn("Simples Nacional Option", self.messages())
		doc = self.invoice((PROFESSIONAL, 1000))
		# The other rows stay, so the ones of the template are not added.
		doc.taxes = [tax for tax in doc.taxes if tax.account_head != self.get_account("IRRF a Compensar")]
		frappe.clear_messages()
		doc.save()
		self.assertEqual(self.amounts(doc), (15, 6.5, 30, 10, 0))
		self.assertIn("IRRF a Compensar - BWH", self.messages())
		self.assertRaises(frappe.ValidationError, self.invoice, (LABOR, 1000, 1), br_inss_deductions=1000.01)

	def test_invoices_without_withholdings(self):
		for values in ({}, {"is_opening": "Yes"}):
			with self.subTest(values=values):
				service = (PROFESSIONAL, 1000) if values else (None, 1000)
				doc = self.invoice(service, **values)
				self.assertFalse(any(doc.get(field) for field in (*RATES.values(), *AMOUNTS.values())))
				self.assertEqual(doc.grand_total, 1000)
