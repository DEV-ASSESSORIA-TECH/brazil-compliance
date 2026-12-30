"""Company with its chart of accounts and templates, to submit invoices of services."""

import frappe
from frappe.tests import IntegrationTestCase

NORMAL = "3 - Regime Normal"
# The second is an item of LC 116 that is due in the municipality of the company, as the first.
SOFTWARE, REPAIR = "010101", "140201"
FULL, PROFESSIONS = "000001", "200052"
INDICATOR = "100301"
TEST, CHARGED = "2027-01-10", "2027-03-01"
SANTOS = "3548500"


class LedgerTestCase(IntegrationTestCase):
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
		cls.record(
			"BR ISS Rate",
			{"municipality": SANTOS, "national_service": REPAIR, "rate": 2, "from_date": "2020-01-01"},
		)

	@staticmethod
	def record(doctype, values):
		return (
			frappe.db.exists(doctype, values) or frappe.get_doc({"doctype": doctype, **values}).insert().name
		)

	def item(self, rate=1000, service=SOFTWARE, classification=FULL, **values):
		company = frappe.get_cached_doc("Company", self.company)
		return {
			"item_name": "Suporte",
			"description": "Suporte",
			"uom": self.uom,
			"conversion_factor": 1,
			"qty": 1,
			"rate": rate,
			"income_account": company.default_income_account,
			"cost_center": company.cost_center,
			"br_national_service": service,
			"br_tax_classification": classification,
			"br_operation_indicator": INDICATOR if classification else None,
			**values,
		}

	def draft(self, template, posting_date=CHARGED, **values):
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
				"items": [self.item()],
				**values,
			}
		)
		doc.append_taxes_from_master()
		self.save(doc)
		return doc

	def save(self, doc):
		"""The taxes of the template must be the ones calculated."""
		frappe.clear_messages()
		doc.save()
		self.assertNotIn("in the taxes", frappe.as_json(frappe.get_message_log()))

	def submit(self, template, posting_date=CHARGED, **values):
		doc = self.draft(template, posting_date, **values)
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
