import frappe
from erpnext.controllers.accounts_controller import get_default_taxes_and_charges, get_taxes_and_charges
from frappe.tests import IntegrationTestCase
from frappe.utils import getdate

from brazil_compliance.patches.v0_10.name_taxpayer_indicators import execute as name_taxpayer_indicators
from brazil_compliance.setup.chart_of_accounts import CHART
from brazil_compliance.setup.company import (
	DEFAULT_ACCOUNTS,
	ERPNEXT_CHART,
	PURCHASE_TEMPLATE,
	SALES_TEMPLATE,
	get_account,
	get_holiday_list,
	set_defaults,
)

# The chart has them in the group of results, and the form of the Company only accepts expense accounts when
# they change. The accounts that ERPNext would choose are in the same situation.
RESULT_ACCOUNTS = {"stock_adjustment_account", "depreciation_expense_account"}
# Account created for the taxes: root type, type, group.
LIABILITIES = ("Liability", "Tax", "OBRIGAÇÕES DE CURTO PRAZO")
CREDITS = ("Asset", "Tax", "CRÉDITOS")
TAX_ACCOUNTS = {
	"Simples Nacional a Recolher": LIABILITIES,
	"(-) Simples Nacional": ("Income", "Tax", "DEDUÇÕES DA RECEITA BRUTA 2"),
	"IBS a Recolher": LIABILITIES,
	"CBS a Recolher": LIABILITIES,
	"IBS a Recuperar": CREDITS,
	"CBS a Recuperar": CREDITS,
	"IRRF a Compensar": CREDITS,
	"PIS Retido a Compensar": CREDITS,
	"COFINS Retida a Compensar": CREDITS,
	"CSLL Retida a Compensar": CREDITS,
	"INSS Retido a Compensar": CREDITS,
	"IRRF Retido de Terceiros a Recolher": LIABILITIES,
	"PIS, COFINS e CSLL Retidos de Terceiros a Recolher": LIABILITIES,
	"INSS Retido de Terceiros a Recolher": LIABILITIES,
}


def new_company(name: str, abbr: str, **values):
	return frappe.get_doc(
		{"doctype": "Company", "company_name": name, "abbr": abbr, "country": "Brazil", **values}
	)


def ensure_warehouse_type():
	"""ERPNext creates it in the setup wizard and needs it to create the warehouses of a company."""
	if not frappe.db.exists("Warehouse Type", "Transit"):
		frappe.get_doc({"doctype": "Warehouse Type", "name": "Transit"}).insert()


class TestCompanySetup(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_warehouse_type()

	def assert_brazilian_accounts(self, company, missing=()):
		for field, account_name in DEFAULT_ACCOUNTS.items():
			if account_name in missing:
				self.assertFalse(company.get(field), field)
				continue
			self.assertEqual(
				frappe.db.get_value("Account", company.get(field), ["account_name", "company", "is_group"]),
				(account_name, company.name, 0),
				field,
			)

	def test_payments_in_cash_use_the_default_cash_account(self):
		if not frappe.db.exists("Mode of Payment", {"type": "Cash"}):
			frappe.get_doc(
				{"doctype": "Mode of Payment", "mode_of_payment": "Brazil Cash", "type": "Cash"}
			).insert()
		mode = frappe.db.get_value("Mode of Payment", {"type": "Cash"})
		for name, abbr, chart in (
			("Brazil Cash Company", "BCC", None),
			("Brazil Cash Company 2", "BC2", ERPNEXT_CHART),
		):
			with self.subTest(chart=chart):
				company = new_company(name, abbr, chart_of_accounts=chart).insert()
				company.reload()
				rows = frappe.get_all(
					"Mode of Payment Account",
					{"parent": mode, "company": company.name},
					pluck="default_account",
				)
				self.assertEqual(rows, [company.default_cash_account])
				self.assertEqual(frappe.db.get_value("Account", rows[0], "account_name"), "Caixa")

	def test_company_with_the_erpnext_chart_is_ready(self):
		company = new_company("Brazil Setup Company", "BSC", chart_of_accounts=ERPNEXT_CHART).insert()
		company.reload()

		self.assertEqual(company.default_currency, "BRL")
		self.assertEqual(company.chart_of_accounts, ERPNEXT_CHART)
		self.assert_brazilian_accounts(company)
		self.assertEqual(company.default_holiday_list, get_holiday_list())
		self.assertEqual(frappe.db.get_value("Account", company.default_cash_account, "account_type"), "Cash")

		# Of the general activity, and not of the rural one, as ERPNext would choose.
		for field, group in {
			"stock_adjustment_account": "CUSTO DOS BENS E SERVIÇOS VENDIDOS 1",
			"depreciation_expense_account": "DESPESAS OPERACIONAIS DAS ATIVIDADES EM GERAL",
			"stock_received_but_not_billed": "OBRIGAÇÕES DE CURTO PRAZO",
		}.items():
			parent = frappe.db.get_value("Account", company.get(field), "parent_account")
			self.assertEqual(frappe.db.get_value("Account", parent, "account_name"), group)
		self.assertFalse(
			frappe.db.exists("Account", {"company": company.name, "account_name": ["like", "%valoración"]})
		)

		# The native validations accept the accounts chosen, except those of `RESULT_ACCOUNTS`.
		for field in DEFAULT_ACCOUNTS.keys() - RESULT_ACCOUNTS:
			account = company.get(field)
			company.set(field, None)
			company.save()
			company.set(field, account)
			company.save()

		# Only on creation: what the accountant changes is kept.
		company.default_bank_account = None
		company.save()
		self.assertFalse(company.reload().default_bank_account)

		copy = new_company(
			"Brazil Setup Copy",
			"BSP",
			create_chart_of_accounts_based_on="Existing Company",
			existing_company=company.name,
		).insert()
		self.assert_brazilian_accounts(copy.reload())

	def get_tax_accounts(self, company):
		return {
			row.account_name: (row.root_type, row.account_type, row.parent_name)
			for row in frappe.get_all(
				"Account",
				{"company": company, "account_name": ["in", list(TAX_ACCOUNTS)]},
				["account_name", "root_type", "account_type", "parent_account.account_name as parent_name"],
			)
		}

	def test_tax_accounts(self):
		company = new_company("Brazil Accounts Group", "BAG", is_group=1, chart_of_accounts=ERPNEXT_CHART)
		company = company.insert().name
		self.assertEqual(self.get_tax_accounts(company), TAX_ACCOUNTS)

		# A chart from before the app had these accounts is completed in the subsidiary, not in the parent.
		for account_name in TAX_ACCOUNTS:
			# The templates of the company use some of them.
			frappe.delete_doc("Account", get_account(company, account_name), force=True)
		subsidiary = new_company("Brazil Accounts Subsidiary", "BAS", parent_company=company).insert().name
		self.assertEqual(self.get_tax_accounts(subsidiary), TAX_ACCOUNTS)
		self.assertFalse(self.get_tax_accounts(company))

		# Without the account that tells the group of the credits, only the credits are not created.
		frappe.delete_doc("Account", get_account(company, "Tributos Municipais a Recuperar"))
		subsidiary = new_company("Brazil Accounts Branch", "BAB", parent_company=company).insert()
		credits = [name for name, values in TAX_ACCOUNTS.items() if values == CREDITS]
		self.assert_brazilian_accounts(subsidiary.reload(), missing=credits)
		self.assertEqual(
			self.get_tax_accounts(subsidiary.name),
			{name: values for name, values in TAX_ACCOUNTS.items() if values != CREDITS},
		)

	def get_templates(self, company):
		return {
			(doctype, title): is_default
			for doctype in (SALES_TEMPLATE, PURCHASE_TEMPLATE)
			for title, is_default in frappe.get_all(
				doctype, {"company": company}, ["title", "is_default"], as_list=True
			)
		}

	def test_tax_templates(self):
		for chart, abbr in ((CHART, "BTC"), (ERPNEXT_CHART, "BTE")):
			with self.subTest(chart=chart):
				self.check_tax_templates(chart, abbr)

	def check_tax_templates(self, chart, abbr):
		company = new_company(f"Brazil Taxes {abbr}", abbr, chart_of_accounts=chart).insert().name
		templates = {
			(SALES_TEMPLATE, "ISS Retido pelo Cliente"): 0,
			(SALES_TEMPLATE, "ISS a Recolher"): 0,
			(SALES_TEMPLATE, "IBS e CBS"): 0,
			(SALES_TEMPLATE, "ISS Retido pelo Cliente e Retenções Federais"): 0,
			(SALES_TEMPLATE, "ISS a Recolher e Retenções Federais"): 0,
			(PURCHASE_TEMPLATE, "ISS Retido de Terceiros"): 0,
			(PURCHASE_TEMPLATE, "Retenções Federais de Terceiros"): 0,
			(PURCHASE_TEMPLATE, "ISS e Retenções Federais de Terceiros"): 0,
		}
		self.assertEqual(self.get_templates(company), templates)
		self.assertFalse(frappe.get_all("Item Tax Template", {"company": company}))
		self.assertFalse(
			frappe.get_all("Account", {"company": company, "account_name": ["in", ["ICMS 19%", "ISS 5%"]]})
		)
		self.assertEqual(self.get_total(company, "Sales Invoice", None), 950)
		self.assertEqual(self.get_total(company, "Sales Invoice", "ISS a Recolher"), 950)
		self.assertEqual(self.get_total(company, "Sales Invoice", "ISS Retido pelo Cliente"), 902.5)
		self.assertEqual(self.get_total(company, "Purchase Invoice", "ISS Retido de Terceiros"), 902.5)

		copy = new_company(
			f"Brazil Taxes Copy {abbr}",
			f"{abbr}P",
			create_chart_of_accounts_based_on="Existing Company",
			existing_company=company,
		).insert()
		self.assertEqual(self.get_templates(copy.name), templates)

		# As the import of a chart of accounts does.
		frappe.get_doc("Company", company).create_default_tax_template()
		created = self.get_templates(company)
		self.assertIn((SALES_TEMPLATE, "Brazil ICMS 19%"), created)
		self.assertFalse(any(created.values()))

	def get_total(self, company, doctype, template):
		"""Total of an invoice of 950, with the taxes that its form brings."""
		master = SALES_TEMPLATE if doctype == "Sales Invoice" else PURCHASE_TEMPLATE
		if template:
			template = frappe.db.get_value(master, {"company": company, "title": template})
			taxes = get_taxes_and_charges(master, template)
		else:
			taxes = get_default_taxes_and_charges(master, company=company)["taxes"]
		invoice = frappe.get_doc(
			{
				"doctype": doctype,
				"company": company,
				"currency": "BRL",
				"conversion_rate": 1,
				"items": [{"item_name": "Suporte", "qty": 5, "rate": 190, "conversion_factor": 1}],
				"taxes": taxes or [],
			}
		)
		invoice.calculate_taxes_and_totals()
		return invoice.grand_total

	def test_other_charts_and_countries(self):
		company = new_company("Brazil Setup Standard", "BSS", chart_of_accounts="Standard").insert().name
		self.assertFalse(self.get_templates(company))
		company = new_company("Foreign Setup Taxes", "FST", country="Canada", default_currency="CAD").insert()
		self.assertIn(1, self.get_templates(company.name).values())

	def test_chosen_values_are_kept(self):
		company = new_company(
			"Brazil Setup Company", "BSC", default_currency="USD", chart_of_accounts="Standard"
		)
		set_defaults(company)
		self.assertEqual((company.default_currency, company.chart_of_accounts), ("USD", "Standard"))

		subsidiary = new_company("Brazil Setup Company", "BSC", parent_company="Parent")
		set_defaults(subsidiary)
		self.assertFalse(subsidiary.chart_of_accounts)

	def test_foreign_company_is_not_changed(self):
		company = new_company("Foreign Setup Company", "FSC", country="Italy")
		set_defaults(company)
		self.assertFalse(company.default_currency)
		self.assertFalse(company.chart_of_accounts)

	def test_holiday_list(self):
		holiday_list = frappe.get_doc("Holiday List", get_holiday_list())
		year = getdate().year
		days = {str(row.holiday_date) for row in holiday_list.holidays}
		self.assertLessEqual({f"{year}-01-01", f"{year}-09-07", f"{year}-11-20", f"{year}-12-25"}, days)
		self.assertEqual(get_holiday_list(), holiday_list.name)

	def test_patch_names_the_taxpayer_indicators(self):
		customer = frappe.get_doc(
			{"doctype": "Customer", "customer_name": "Brazil Patch Customer", "customer_type": "Company"}
		).insert()
		customer.db_set("br_taxpayer_indicator", "9")
		name_taxpayer_indicators()
		self.assertEqual(
			frappe.db.get_value("Customer", customer.name, "br_taxpayer_indicator"), "Não contribuinte"
		)
