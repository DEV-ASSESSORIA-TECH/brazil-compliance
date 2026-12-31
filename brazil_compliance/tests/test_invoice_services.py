from unittest.mock import patch

import frappe
from erpnext.accounts.doctype.sales_invoice.sales_invoice import make_sales_return
from frappe.utils import flt, getdate

from brazil_compliance.api import get_invoice_services
from brazil_compliance.tests.ledger import (
	CHARGED,
	PROFESSIONS,
	REPAIR,
	SANTOS,
	SOFTWARE,
	TEST,
	LedgerTestCase,
)
from brazil_compliance.validators import iss, withholdings

INCOME = "Receita de Prestação de Serviços"
ISS_EXPENSE, ISS_PAYABLE = "(-) ISS sobre Serviços", "ISS a Recolher"
CBS, IBS = "CBS a Recolher", "IBS a Recolher"


class TestInvoiceServices(LedgerTestCase):
	"""Invoices with services of more than one NFS-e, with the accounts and templates of a new company."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.db.set_single_value("Selling Settings", "allow_multiple_items", 1)
		frappe.db.set_single_value(
			"Accounts Settings", "allow_multi_currency_invoices_against_single_party_account", 1
		)

	def two_services(self):
		return [self.item(1000), self.item(333.33, REPAIR, PROFESSIONS)]

	def assertLedger(self, doc, **expected):
		ledger = self.ledger(doc)
		self.assertAlmostEqual(sum(ledger.values()), 0, 2)
		for account, balance in expected.items():
			self.assertAlmostEqual(ledger.get(account, 0), balance, 2, account)

	def assertSums(self, doc):
		"""The invoice has exactly the sum of its NFS-e, and charges it."""
		for field in ("iss_base", "iss_amount", "cbs_amount", "ibs_state_amount", "ibs_municipal_amount"):
			total = sum(row.get(field) for row in doc.br_services)
			self.assertAlmostEqual(doc.get(f"br_{field}"), total, 2, field)
		self.assertAlmostEqual(sum(row.net_amount for row in doc.br_services), doc.base_net_total, 2)

	def test_added_template_follows_the_withholding_of_each_service(self):
		items = [{**item, "br_has_inss_withholding": 1} for item in self.two_services()]
		doc = self.draft("ISS Retido pelo Cliente e Retenções Federais", items=items, br_iss_withheld=1)
		doc.br_services[1].iss_withheld = 0
		doc.update({"taxes_and_charges": None, "taxes": []})
		self.save(doc)
		self.assertEqual(doc.taxes_and_charges, "ISS a Recolher e Retenções Federais - BIL")
		self.assertEqual([row.iss_withheld for row in doc.br_services], [1, 0])
		payable = [tax.tax_amount for tax in doc.taxes if ISS_PAYABLE in tax.account_head]
		self.assertEqual(payable, [6.67])

	def test_withheld_iss_adds_its_rows(self):
		def save(items, has_warning=False, **values):
			doc = frappe.copy_doc(self.draft("ISS a Recolher", items=self.two_services()))
			doc.update({"taxes_and_charges": None, "taxes": [], "items": items, "br_services": [], **values})
			doc.save() if has_warning else self.save(doc)
			return doc

		one = [self.item(333.33, REPAIR, PROFESSIONS)]
		# Without the withholding, the missing rows are only a warning.
		doc = save(one, has_warning=True)
		self.assertEqual((doc.taxes, doc.taxes_and_charges), ([], None))
		doc = save(one, br_iss_withheld=1)
		self.assertEqual(doc.taxes_and_charges, "ISS Retido pelo Cliente - BIL")
		# The rate of the municipality, and not the one of the template.
		self.assertEqual((doc.br_iss_rate, doc.taxes[0].rate, doc.taxes[0].tax_amount), (2, -2, -6.67))
		# Other items are not in the ISS. The rows of the IBS and the CBS do not fit this invoice.
		goods = self.item(100, None, None)
		doc = save([*one, goods], has_warning=True, br_iss_withheld=1)
		self.assertEqual((doc.taxes[0].charge_type, doc.taxes[0].tax_amount), ("Actual", -6.67))
		doc = save(self.two_services(), br_iss_withheld=1)
		self.assertEqual(doc.taxes[0].tax_amount, -56.67)
		# Only one of them, in its row.
		doc.update({"br_iss_withheld": 0, "taxes": []})
		doc.save()
		self.assertEqual(doc.taxes, [])
		doc.br_services[1].iss_withheld = 1
		self.save(doc)
		self.assertEqual(doc.taxes_and_charges, "ISS a Recolher - BIL")
		self.assertEqual([row.iss_withheld for row in doc.br_services], [0, 1])
		payable = [tax.tax_amount for tax in doc.taxes if ISS_PAYABLE in tax.account_head]
		self.assertEqual(payable, [50])

	def new_withheld(self, *items, **values):
		"""Draft without tax rows, that receives them when it is saved."""
		doc = frappe.copy_doc(self.draft("ISS a Recolher", items=self.two_services()))
		doc.update({"taxes_and_charges": None, "taxes": [], "items": items, "br_services": []})
		doc.update({"br_iss_withheld": 1, **values})
		doc.save()
		return doc

	def test_added_iss_rows_follow_the_invoice(self):
		service, goods = self.item(1000, REPAIR, PROFESSIONS), self.item(100, None, None)
		doc = self.new_withheld(service, goods)
		self.assertEqual(doc.taxes[0].tax_amount, -20)
		doc.items[0].rate = 2000
		doc.save()
		self.assertEqual(doc.taxes[0].tax_amount, -40)
		# Without the other item, the row has the rate again.
		doc.items = doc.items[:1]
		doc.save()
		self.assertEqual((doc.taxes[0].charge_type, doc.taxes[0].rate), ("On Net Total", -2))
		self.assertEqual(doc.taxes[0].tax_amount, -40)
		# What the user types stays, also in the next saves.
		doc.taxes[0].rate = -3
		doc.save()
		doc.items[0].rate = 1000
		doc.save()
		self.assertEqual((doc.taxes[0].rate, doc.taxes[0].tax_amount), (-3, -30))

	def test_added_template_follows_the_withheld_check(self):
		service = self.item(2000, REPAIR, PROFESSIONS)
		doc = self.new_withheld(service, br_iss_withheld=1)
		for withheld, title, total in (
			(0, "ISS a Recolher", 2000),
			(1, "ISS Retido pelo Cliente", 1960),
			(0, "ISS a Recolher", 2000),
		):
			doc.br_iss_withheld = withheld
			self.save(doc)
			self.assertEqual(doc.taxes_and_charges, f"{title} - BIL")
			# The IBS and the CBS of the test are charged on top.
			ibs_cbs = sum(tax.tax_amount for tax in doc.taxes if "BS a Recolher" in tax.account_head)
			self.assertAlmostEqual(doc.grand_total - ibs_cbs, total, 2)
			doc.reload()
		doc.submit()
		self.assertAlmostEqual(self.ledger(doc)["ISS a Recolher"], -40, 2)

	def test_added_template_with_a_typed_row_does_not_change(self):
		doc = self.new_withheld(self.item(2000, REPAIR, PROFESSIONS))
		doc.br_iss_withheld = 0
		doc.save()
		row = next(tax for tax in doc.taxes if ISS_PAYABLE in tax.account_head)
		row.rate = 3
		doc.save()
		doc.br_iss_withheld = 1
		doc.save()
		self.assertEqual(doc.taxes_and_charges, "ISS a Recolher - BIL")
		self.assertEqual(next(tax.rate for tax in doc.taxes if ISS_PAYABLE in tax.account_head), 3)

	def test_unknown_rate_is_only_over_the_services(self):
		with patch.object(iss, "get_iss_rate", return_value=None):
			doc = self.new_withheld(self.item(1000, REPAIR, PROFESSIONS), self.item(1000, None, None))
			self.assertEqual(doc.taxes[0].tax_amount, -50)
			doc.br_iss_rate = 3
			doc.save()
			self.assertEqual(doc.taxes[0].tax_amount, -30)
			doc.br_iss_rate = 0
			doc.save()
			self.assertEqual(doc.taxes[0].tax_amount, -50)

	def test_chosen_template_is_only_over_the_services(self):
		doc = frappe.copy_doc(self.new_withheld(self.item(1000, REPAIR, PROFESSIONS)))
		doc.update({"br_added_taxes_template": None, "taxes": []})
		doc.append("items", self.item(1000, None, None))
		doc.append_taxes_from_master()
		doc.save()
		self.assertEqual(doc.taxes[0].tax_amount, -20)
		doc.items[0].rate = 2000
		doc.save()
		self.assertEqual(doc.taxes[0].tax_amount, -40)
		copy = frappe.copy_doc(doc)
		copy.items[0].rate = 3000
		copy.save()
		self.assertEqual(copy.taxes[0].tax_amount, -60)
		copy = frappe.copy_doc(doc)
		copy.taxes[0].tax_amount = -33
		copy.save()
		self.assertEqual(copy.taxes[0].tax_amount, -33)
		# The user wants the rate of the template over the whole invoice.
		doc.taxes[0].update({"charge_type": "On Net Total", "rate": -5})
		for _save in range(2):
			doc.save()
			self.assertEqual((doc.taxes[0].charge_type, doc.taxes[0].rate), ("On Net Total", -5))

	def test_rate_over_the_whole_invoice_is_kept_when_it_is_the_one_of_the_municipality(self):
		for is_chosen in (True, False):
			with self.subTest(is_chosen=is_chosen):
				doc = self.new_withheld(self.item(1000), self.item(1000, None, None))
				if is_chosen:
					doc.br_added_taxes_template = None
					doc.save()
				self.assertEqual((doc.br_iss_rate, doc.taxes[0].tax_amount), (5, -50))
				doc.taxes[0].update({"charge_type": "On Net Total", "rate": -5})
				for _save in range(3):
					doc.save()
					doc.reload()
					self.assertEqual(
						(doc.taxes[0].charge_type, doc.taxes[0].tax_amount), ("On Net Total", -100)
					)

	def test_rows_of_the_new_template_keep_their_base(self):
		template = frappe.get_doc(
			"Sales Taxes and Charges Template", "ISS a Recolher e Retenções Federais - BIL"
		)
		inss = next(row for row in template.taxes if "INSS" in row.account_head)
		irrf = next(row for row in template.taxes if "IRRF" in row.account_head)
		inss.update({"charge_type": "On Previous Row Total", "row_id": irrf.idx})
		template.save()
		doc = self.new_withheld(self.item(2000, REPAIR, PROFESSIONS))
		doc.br_iss_withheld = 0
		with patch.object(withholdings, "get_template", return_value=template.name):
			withholdings.change_added_template(doc)
		inss = next(row for row in doc.taxes if "INSS" in row.account_head)
		self.assertIn("IRRF", doc.taxes[int(inss.row_id) - 1].account_head)

	def test_added_iss_row_after_the_rate_is_known(self):
		with patch.object(iss, "get_iss_rate", return_value=None):
			doc = self.new_withheld(self.item(1000, REPAIR, PROFESSIONS))
			self.assertEqual((doc.br_iss_rate, doc.taxes[0].rate), (0, -5))
			doc.br_iss_rate = 3
			doc.save()
		self.assertEqual((doc.br_iss_rate, doc.taxes[0].rate, doc.taxes[0].tax_amount), (3, -3, -30))

	def test_added_iss_row_with_a_discount_on_the_total(self):
		doc = self.new_withheld(
			self.item(100000, REPAIR, PROFESSIONS),
			self.item(10000, None, None),
			apply_discount_on="Grand Total",
			additional_discount_percentage=10,
		)
		self.assertEqual(doc.taxes[0].tax_amount, -doc.br_iss_amount)
		self.assertEqual(doc.br_iss_amount, flt(doc.items[0].base_net_amount * 0.02, 2))

	def test_added_iss_row_has_the_rate_of_the_final_date(self):
		def get_rate(_city, _service, date):
			return 4 if getdate(date) == getdate() else 3

		with patch.object(iss, "get_iss_rate", side_effect=get_rate):
			doc = frappe.copy_doc(self.draft("ISS a Recolher", items=self.two_services()))
			doc.update({"taxes_and_charges": None, "taxes": [], "br_services": [], "br_iss_withheld": 1})
			doc.items = doc.items[1:]
			doc.update({"set_posting_time": 0, "posting_date": "2026-01-15"})
			# Not saved: today is not in a fiscal year of this company.
			doc.run_method("before_validate")
		self.assertEqual((doc.br_iss_rate, doc.taxes[0].rate), (4, -4))

	def test_calculated_rate_is_not_taken_as_typed(self):
		crt = frappe.db.get_value("Company", self.company, "br_crt")
		self.addCleanup(frappe.clear_document_cache, "Company", self.company)
		self.addCleanup(frappe.db.set_value, "Company", self.company, "br_crt", crt)
		frappe.db.set_value("Company", self.company, "br_crt", "1 - Simples Nacional")
		frappe.clear_document_cache("Company", self.company)
		with patch.object(iss, "get_withholding_rate", return_value=(2.01, None)):
			doc = self.new_withheld(self.item(1000), br_iss_withheld=0)
			self.assertEqual(doc.taxes, [])
			doc.br_iss_withheld = 1
			doc.save()
		self.assertEqual((doc.br_iss_rate_from_table, doc.taxes[0].rate), (1, -2.01))
		with patch.object(iss, "get_withholding_rate", return_value=(3.5, None)):
			doc.save()
		self.assertEqual((doc.br_iss_rate, doc.br_iss_rate_from_table, doc.taxes[0].rate), (3.5, 1, -3.5))

	def test_withheld_iss_needs_its_rate_to_be_submitted(self):
		crt = frappe.db.get_value("Company", self.company, "br_crt")
		self.addCleanup(frappe.clear_document_cache, "Company", self.company)
		self.addCleanup(frappe.db.set_value, "Company", self.company, "br_crt", crt)
		frappe.db.set_value("Company", self.company, "br_crt", "1 - Simples Nacional")
		frappe.clear_document_cache("Company", self.company)
		doc = self.draft("ISS Retido pelo Cliente", items=[self.item(1000)], br_iss_withheld=1)
		self.assertRaisesRegex(frappe.ValidationError, "rate is unknown", doc.submit)
		doc = self.draft("ISS Retido pelo Cliente", items=[self.item(1000)], br_iss_withheld=1, br_iss_rate=3)
		doc.submit()
		self.assertEqual(doc.docstatus, 1)

	def test_one_charge_and_one_group_for_each_service(self):
		doc = self.submit("ISS a Recolher", items=self.two_services())
		doc.reload()
		self.assertSums(doc)
		self.assertEqual([row.iss_amount for row in doc.br_services], [50, 6.67])
		self.assertEqual([row.service_municipality for row in doc.br_services], [SANTOS, SANTOS])
		self.assertEqual((doc.br_iss_taxation, doc.br_service_municipality), ("Tributável", SANTOS))
		self.assertEqual([row.ibs_cbs_base for row in doc.br_services], [950, 326.66])
		self.assertEqual([row.cbs_amount for row in doc.br_services], [98.8, 23.78])
		ibs = doc.br_ibs_state_amount + doc.br_ibs_municipal_amount
		self.assertAlmostEqual(doc.grand_total, 1333.33 + 122.58 + ibs, 2)
		self.assertLedger(
			doc,
			**{
				"Clientes": doc.grand_total,
				INCOME: -1333.33,
				ISS_EXPENSE: 56.67,
				ISS_PAYABLE: -56.67,
				CBS: -122.58,
				IBS: -ibs,
			},
		)
		services = get_invoice_services(doc.name)
		self.assertEqual([row.number for row in services], [1, 2])
		self.assertEqual([row.item_rows for row in services], [[row.name] for row in doc.items])
		self.assertEqual([row.national_service for row in services], [SOFTWARE, REPAIR])

	def test_only_one_service_is_withheld(self):
		doc = self.draft("ISS a Recolher", TEST, items=self.two_services())
		self.assertEqual(doc.grand_total, 1333.33)
		doc.br_services[1].iss_withheld = 1
		self.save(doc)
		doc.submit()
		self.assertAlmostEqual(doc.grand_total, 1333.33 - 6.67, 2)
		self.assertLedger(
			doc, **{"Clientes": doc.grand_total, ISS_EXPENSE: 56.67, ISS_PAYABLE: -50, INCOME: -1333.33}
		)

	def test_other_items_do_not_enter_the_taxes(self):
		goods = self.item(500, None, None)
		doc = self.submit("ISS a Recolher", items=[*self.two_services(), goods])
		self.assertEqual((doc.br_iss_base, doc.br_iss_amount), (1333.33, 56.67))
		self.assertLedger(doc, **{INCOME: -1833.33, ISS_EXPENSE: 56.67, CBS: -122.58})

	def test_returns(self):
		invoice = self.submit("ISS a Recolher", items=self.two_services())
		complete = make_sales_return(invoice.name)
		complete.update({"set_posting_time": 1, "posting_date": CHARGED})
		partial = make_sales_return(invoice.name)
		partial.update({"set_posting_time": 1, "posting_date": CHARGED, "items": [partial.items[1]]})
		for doc in (complete, partial):
			with self.subTest(items=len(doc.items)):
				frappe.db.savepoint("before_return")
				doc.insert()
				# Another save does not change the amounts.
				doc.save()
				doc.submit()
				self.assertSums(doc)
				expected = self.ledger(invoice)
				if doc is partial:
					row = invoice.br_services[1]
					self.assertEqual(len(doc.br_services), 1)
					self.assertEqual((doc.br_iss_rate, doc.br_tax_classification), (2, PROFESSIONS))
					ibs = row.ibs_state_amount + row.ibs_municipal_amount
					expected = {
						"Clientes": 333.33 + row.cbs_amount + ibs,
						INCOME: -333.33,
						ISS_EXPENSE: 6.67,
						ISS_PAYABLE: -6.67,
						CBS: -row.cbs_amount,
						IBS: -ibs,
					}
				self.assertLedger(doc, **{account: -balance for account, balance in expected.items()})
				frappe.db.rollback(save_point="before_return")

	def test_rows_of_the_template_return_with_a_single_service(self):
		doc = self.draft("ISS a Recolher", items=self.two_services())
		self.assertEqual({tax.charge_type for tax in doc.taxes}, {"Actual"})
		doc.items = doc.items[:1]
		self.save(doc)
		single = self.draft("ISS a Recolher")
		for tax, other in zip(doc.taxes, single.taxes, strict=True):
			self.assertEqual(
				(tax.charge_type, tax.rate, tax.tax_amount), (other.charge_type, other.rate, other.tax_amount)
			)
		self.assertEqual(doc.grand_total, 1099.75)

	def test_second_service_added_later(self):
		doc = self.draft("ISS a Recolher")
		self.assertEqual(len(doc.br_services), 1)
		doc.append("items", self.item(333.33, REPAIR, PROFESSIONS))
		self.save(doc)
		self.assertEqual([row.iss_rate for row in doc.br_services], [5, 2])
		self.assertEqual([row.tax_classification for row in doc.br_services], ["000001", PROFESSIONS])
		self.assertSums(doc)

	def test_foreign_currency(self):
		doc = self.submit(
			"ISS a Recolher",
			currency="USD",
			conversion_rate=5,
			plc_conversion_rate=5,
			items=[self.item(200), self.item(100, REPAIR, PROFESSIONS)],
		)
		self.assertEqual([row.iss_amount for row in doc.br_services], [50, 10])
		self.assertLedger(doc, **{ISS_EXPENSE: 60, INCOME: -1500})

	def test_invoice_from_before_the_groups(self):
		doc = self.submit("ISS a Recolher")
		current = get_invoice_services(doc.name)
		frappe.db.delete("BR Invoice Service", {"parent": doc.name})
		frappe.db.set_value("Sales Invoice Item", {"parent": doc.name}, "br_service_number", 0)
		doc.reload()
		self.assertEqual(get_invoice_services(doc), current)

	def test_discount_on_the_grand_total(self):
		"""An amount and a percentage: the taxes are the ones of the final net amounts."""
		for discount in ({"discount_amount": 100}, {"additional_discount_percentage": 10}):
			with self.subTest(discount):
				doc = self.draft(
					"ISS a Recolher", items=self.two_services(), apply_discount_on="Grand Total", **discount
				)
				self.assertSums(doc)
				first = [row.iss_base for row in doc.br_services], doc.grand_total
				self.assertEqual(first[0], [item.base_net_amount for item in doc.items])
				self.save(doc)
				self.assertSums(doc)
				self.assertEqual(([row.iss_base for row in doc.br_services], doc.grand_total), first)

	def test_return_after_the_tax_regime_changed(self):
		invoice = self.submit("ISS a Recolher", items=self.two_services())
		company = frappe.get_doc("Company", self.company)
		company.db_set(
			"br_special_tax_regime",
			frappe.get_meta("Company").get_field("br_special_tax_regime").options.split("\n")[-1],
		)
		frappe.clear_document_cache("Company", self.company)
		try:
			doc = make_sales_return(invoice.name)
			doc.update({"set_posting_time": 1, "posting_date": CHARGED, "items": [doc.items[1]]})
			doc.insert()
			doc.submit()
			self.assertLedger(doc, **{ISS_EXPENSE: -6.67, ISS_PAYABLE: 6.67, INCOME: 333.33})
		finally:
			company.db_set("br_special_tax_regime", None)
			frappe.clear_document_cache("Company", self.company)

	def test_return_of_a_service_without_ibs_and_cbs(self):
		untaxed = self.item(200, REPAIR, "410999")
		invoice = self.submit("ISS a Recolher", items=[self.item(1000), untaxed])
		self.assertEqual(invoice.br_services[1].cbs_amount, 0)
		doc = make_sales_return(invoice.name)
		doc.update({"set_posting_time": 1, "posting_date": CHARGED, "items": [doc.items[1]]})
		doc.insert()
		doc.submit()
		self.assertLedger(doc, **{"Clientes": -200, CBS: 0, IBS: 0, ISS_EXPENSE: -4})

	def test_typed_amount_is_kept_in_every_save(self):
		items = [self.item(1000, classification=None), self.item(500, REPAIR, None)]
		doc = self.draft("ISS a Recolher", items=items)
		row = next(tax for tax in doc.taxes if CBS in tax.account_head)
		row.update({"charge_type": "Actual", "rate": 0, "row_id": None, "tax_amount": 20})
		for _ in range(3):
			doc.save()
			self.assertEqual(row.tax_amount, 20)
		doc.items = doc.items[:1]
		doc.save()
		self.assertEqual((row.charge_type, row.tax_amount), ("Actual", 20))

	def test_choice_of_a_row_is_kept_when_the_default_becomes_equal_and_changes_again(self):
		doc = self.draft("ISS a Recolher", TEST, items=self.two_services())
		row = doc.br_services[1]
		row.iss_withheld = 1
		for withheld in (0, 1, 1, 0):
			doc.br_iss_withheld = withheld
			doc.save()
			self.assertEqual([row.iss_withheld for row in doc.br_services], [withheld, 1])
		# Back to the default, the row follows the invoice again.
		doc.br_services[1].iss_withheld = 0
		doc.save()
		doc.br_iss_withheld = 1
		doc.save()
		doc.br_iss_withheld = 0
		doc.save()
		self.assertEqual([row.iss_withheld for row in doc.br_services], [0, 0])

	def test_choice_follows_the_nbs_when_the_classification_changes(self):
		first, second = frappe.get_all("BR NBS", limit=2, pluck="name", order_by="name")
		doc = self.draft(
			"ISS a Recolher", TEST, items=[self.item(br_nbs=first), self.item(500, br_nbs=second)]
		)
		doc.br_services[1].iss_withheld = 1
		doc.save()
		doc.br_tax_classification = PROFESSIONS
		doc.items.reverse()
		for number, item in enumerate(doc.items, 1):
			item.idx = number
		doc.save()
		self.assertEqual([(row.nbs, row.iss_withheld) for row in doc.br_services], [(second, 1), (first, 0)])

	def test_return_after_the_accounts_changed(self):
		invoice = self.submit("ISS a Recolher", items=self.two_services())
		company = frappe.get_doc("Company", self.company)
		payable, cbs = company.br_iss_payable_account, company.br_cbs_payable_account
		# One account has another tax now, and the other is of no tax.
		company.db_set({"br_iss_payable_account": cbs, "br_cbs_payable_account": None})
		frappe.clear_document_cache("Company", self.company)
		try:
			doc = make_sales_return(invoice.name)
			doc.update({"set_posting_time": 1, "posting_date": CHARGED, "items": [doc.items[1]]})
			doc.insert()
			doc.save()
			doc.submit()
			row = invoice.br_services[1]
			self.assertLedger(
				doc, **{ISS_EXPENSE: -6.67, ISS_PAYABLE: 6.67, CBS: row.cbs_amount, INCOME: 333.33}
			)
		finally:
			company.db_set({"br_iss_payable_account": payable, "br_cbs_payable_account": cbs})
			frappe.clear_document_cache("Company", self.company)
