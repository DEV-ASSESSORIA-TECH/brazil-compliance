import frappe
from erpnext.accounts.doctype.sales_invoice.sales_invoice import make_sales_return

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
