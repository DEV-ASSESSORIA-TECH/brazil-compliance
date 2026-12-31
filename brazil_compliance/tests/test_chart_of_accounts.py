import csv
import io
from pathlib import Path

import frappe
from erpnext.accounts.doctype.account.account import update_account_number
from frappe.tests import IntegrationTestCase

from brazil_compliance.core.activities import MANUFACTURING, SERVICES, TRADE
from brazil_compliance.setup.chart_of_accounts import (
	ACTIVITIES,
	CHART,
	get_account,
	get_coa,
	get_default_codes,
	get_rows,
	select_rows,
)
from brazil_compliance.setup.company import ERPNEXT_CHART, ERPNEXT_KEYS, TAX_TEMPLATES
from brazil_compliance.tests.test_company_setup import ensure_warehouse_type, new_company

GET_CHARTS = "erpnext.accounts.doctype.account.chart_of_accounts.chart_of_accounts.get_charts_for_country"
IMPORT_COA = "erpnext.accounts.doctype.chart_of_accounts_importer.chart_of_accounts_importer.import_coa"
IMPORT_COLUMNS = (
	"Account Name",
	"Parent Account",
	"Account Number",
	"Parent Account Number",
	"Is Group",
	"Account Type",
	"Root Type",
	"Account Currency",
)


def get_fields(*activities):
	return {ACTIVITIES[activity][0]: 1 for activity in activities}


class TestChartOfAccounts(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_warehouse_type()
		# ERPNext creates it in the setup wizard.
		if not frappe.db.exists("Item Group", {"is_group": 1, "parent_item_group": ["is", "not set"]}):
			frappe.get_doc(
				{"doctype": "Item Group", "item_group_name": "Brazil Chart Groups", "is_group": 1}
			).insert()

	def get_codes(self, company):
		return set(frappe.get_all("Account", {"company": company}, pluck="account_number"))

	def assert_defaults(self, company, activities):
		for field, code in get_default_codes(activities).items():
			self.assertEqual(company.get(field), get_account(company.name, code), field)

	def test_file(self):
		rows = {row["code"]: row for row in get_rows()}
		self.assertEqual(len(rows), len(get_rows()))
		# The tax templates and the accountant find an account by its name.
		self.assertEqual(len({row["name"] for row in rows.values()}), len(rows))
		company = frappe.get_meta("Company")
		types = frappe.get_meta("Account").get_field("account_type").options.split("\n")
		for code, row in rows.items():
			with self.subTest(code=code):
				self.assertTrue(row["parent"] is None or rows[row["parent"]]["is_group"])
				self.assertIn(row["account_type"], types)
				self.assertLessEqual(set(row["activities"]), set(ACTIVITIES))
				if row["company_field"]:
					self.assertEqual(company.get_field(row["company_field"]).options, "Account")
				if row["is_group"]:
					self.assertFalse(row["activities"] or row["company_field"] or row["key"])
		roots = {row["root_type"] for row in rows.values() if row["root_type"]}
		self.assertEqual(roots, {"Asset", "Liability", "Equity", "Income", "Expense"})
		# Every company receives the accounts of the taxes.
		keys = {row["key"]: row["activities"] for row in rows.values() if row["key"]}
		self.assertEqual(keys, {key: [] for key in ERPNEXT_KEYS})
		self.assertLessEqual({key for rates in TAX_TEMPLATES.values() for key in rates}, set(keys))

	def test_activities_choose_the_accounts(self):
		for activities in ((SERVICES,), (TRADE,), (MANUFACTURING,), tuple(ACTIVITIES)):
			with self.subTest(activities=activities):
				abbr = "BC" + "".join(activity[0].upper() for activity in activities)
				company = new_company(f"Brazil Chart {abbr}", abbr, **get_fields(*activities)).insert()
				company.reload()
				self.assertEqual(company.chart_of_accounts, CHART)
				self.assertEqual(
					self.get_codes(company.name), {row["code"] for row in select_rows(activities)}
				)
				self.assert_defaults(company, list(activities))
				self.assertEqual(company.br_main_activity, ACTIVITIES[activities[0]][1])
				self.assertTrue(company.default_warehouse)
				# The native validations accept every default account.
				company.save()

	def test_activities_from_the_cnae(self):
		company = new_company(
			"Brazil Chart Cnae", "BCC", br_main_cnae="4751201", br_secondary_cnaes=[{"cnae": "6204000"}]
		).insert()
		self.assertTrue(company.br_provides_services and company.br_sells_goods)
		self.assertFalse(company.br_manufactures)
		self.assertEqual(company.br_main_activity, "Comércio")
		self.assert_defaults(company.reload(), [TRADE, SERVICES])

		# Without a CNAE, and with one that the chart does not cover yet, the company provides services.
		frappe.clear_messages()
		company = new_company("Brazil Chart Rural", "BCR", br_main_cnae="0111301").insert()
		self.assertEqual(company.br_main_activity, "Serviços")
		self.assertIn("rural", frappe.as_json(frappe.get_message_log()).lower())

	def test_new_activity_later(self):
		company = new_company("Brazil Chart Later", "BCL", **get_fields(SERVICES)).insert().reload()
		income = company.default_income_account
		# A deleted account does not come back.
		frappe.delete_doc("Account", get_account(company.name, "3.3.3.09"))

		company.br_sells_goods = 1
		company.save()
		self.assertEqual(
			self.get_codes(company.name),
			{row["code"] for row in select_rows([SERVICES, TRADE])} - {"3.3.3.09"},
		)
		self.assertEqual(company.reload().default_income_account, income)
		self.assertEqual(company.br_main_activity, "Serviços")

		# Not even without any activity for a while, the accounts chosen by the accountant are replaced.
		cash = get_account(company.name, "1.1.1.02")
		company.update({"br_sells_goods": 0, "br_provides_services": 0, "default_cash_account": cash})
		company.save()
		self.assertTrue(get_account(company.name, "3.1.1.02"))
		company.br_sells_goods = 1
		company.save()
		company.reload()
		self.assertEqual((company.default_cash_account, company.default_income_account), (cash, income))

	def test_accountant_changes_the_chart(self):
		company = new_company("Brazil Chart Changed", "BCG", is_group=1, **get_fields(SERVICES)).insert()
		account = lambda code: get_account(company.name, code)  # noqa: E731
		renumbered = {"1.1.3.05": "1.1.3.99", "3.1": "4", "3.1.1": "4.1"}
		for code, number in renumbered.items():
			name = frappe.db.get_value("Account", account(code), "account_name")
			update_account_number(account(code), f"{name} X", number)

		def add(name, number, parent, **values):
			return (
				frappe.get_doc(
					{
						"doctype": "Account",
						"company": company.name,
						"account_name": name,
						"account_number": number,
						"parent_account": account(parent),
						**values,
					}
				)
				.insert()
				.name
			)

		# Numbers of the chart taken by other accounts, and one of its accounts with another number.
		licenses = add("Receita de Licenças", "3.1.1.02", "3.1.1")
		add("Outros Custos", "3.2.2", "3.2")
		goods = add("Mercadorias para Revenda", "1.1.5.20", "1.1.5", account_type="Stock")

		company.reload()
		company.br_sells_goods = 1
		company.save()
		sales = account("3.1.1.02")
		self.assertNotEqual(sales, licenses)
		self.assertEqual(
			frappe.db.get_value("Account", sales, ["account_name", "account_number", "parent_account"]),
			("Receita de Revenda de Mercadorias", None, account("3.1.1")),
		)
		self.assertIn("3.1.1.02 - Receita de Revenda", frappe.as_json(frappe.get_message_log()))
		self.assertEqual(account("1.1.5.01"), goods)
		self.assertTrue(frappe.db.get_value("Account", account("3.2.2"), "is_group"))
		codes = frappe.get_all(
			"Account", {"company": company.name, "br_chart_code": ["is", "set"]}, pluck="br_chart_code"
		)
		self.assertCountEqual(codes, [row["code"] for row in select_rows([SERVICES, TRADE])])

		# The subsidiary copies the chart as it is now.
		branch = new_company("Brazil Chart Changed 2", "BCH", parent_company=company.name).insert().reload()
		self.assert_defaults(branch, [SERVICES, TRADE])
		templates = {"company": branch.name}
		self.assertEqual(
			frappe.db.count("Sales Taxes and Charges Template", templates),
			sum(doctype == "Sales Taxes and Charges Template" for doctype, _title in TAX_TEMPLATES),
		)
		# ERPNext copies to it an account that the parent company receives later.
		company.reload()
		company.br_manufactures = 1
		company.save()
		self.assertTrue(get_account(branch.name, "3.1.1.03"))

	def test_disabled_account_is_not_a_default(self):
		company = new_company("Brazil Chart Disabled", "BCI", **get_fields(SERVICES)).insert().reload()
		frappe.db.set_value("Account", get_account(company.name, "3.3.1.05"), "disabled", 1)
		company.update({"write_off_account": None, "br_sells_goods": 1})
		company.save()
		self.assertFalse(company.reload().write_off_account)

	def test_forgotten_existing_company(self):
		other = new_company("Brazil Chart Source", "BCSR", **get_fields(MANUFACTURING)).insert()
		company = new_company(
			"Brazil Chart New",
			"BCN",
			create_chart_of_accounts_based_on="Standard Template",
			chart_of_accounts=CHART,
			existing_company=other.name,
			br_main_cnae="6204000",
		).insert()
		self.assertEqual(company.br_main_activity, "Serviços")
		self.assertFalse(company.br_manufactures)

	def test_import_of_a_chart_from_a_file(self):
		company = new_company("Brazil Chart Import", "BCIM", **get_fields(SERVICES)).insert()
		rows = select_rows([SERVICES])
		names = {row["code"]: row["name"] for row in rows}
		content = io.StringIO()
		writer = csv.writer(content)
		writer.writerow(IMPORT_COLUMNS)
		for row in rows:
			parent = row["parent"] or ""
			writer.writerow(
				(
					row["name"],
					names.get(parent, ""),
					row["code"],
					parent,
					int(row["is_group"]),
					row["account_type"],
					row["inherited_root_type"],
					"BRL",
				)
			)
		file = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "br_chart_import.csv",
				"content": content.getvalue(),
				"is_private": 1,
			}
		).insert()
		self.addCleanup(Path(file.get_full_path()).unlink, missing_ok=True)

		frappe.get_attr(frappe.override_whitelisted_method(IMPORT_COA))(file.file_url, company.name)
		company.reload()
		numbers = [
			frappe.db.get_value("Account", company.get(field), "account_number")
			for field in ("default_receivable_account", "default_payable_account")
		]
		self.assertEqual(numbers, ["1.1.2.01", "2.1.2.01"])

	def test_item_groups_and_warehouses(self):
		company = new_company(
			"Brazil Chart Mixed", "BCX", **get_fields(SERVICES, TRADE, MANUFACTURING)
		).insert()
		accounts = {
			row.income_account: (row.parent, row.default_cogs_account)
			for row in frappe.get_all(
				"Item Default",
				{"parenttype": "Item Group", "company": company.name},
				["parent", "income_account", "default_cogs_account"],
			)
		}
		account = lambda code: get_account(company.name, code)  # noqa: E731
		self.assertEqual(accounts.keys(), {account("3.1.1.01"), account("3.1.1.02"), account("3.1.1.03")})
		self.assertFalse(accounts[account("3.1.1.01")][1])
		self.assertEqual(accounts[account("3.1.1.02")][1], account("3.2.2.01"))
		self.assertEqual(accounts[account("3.1.1.03")][1], account("3.2.3.01"))
		self.assertEqual(len({group for group, _cost in accounts.values()}), 3)

		warehouses = frappe.get_all("Warehouse", {"company": company.name}, pluck="account")
		self.assertLessEqual({account("1.1.5.03"), account("1.1.5.04")}, set(warehouses))

		# With a single activity, the default accounts of the company are enough.
		company = new_company("Brazil Chart Single", "BCU", **get_fields(TRADE)).insert()
		self.assertFalse(frappe.db.exists("Item Default", {"company": company.name}))

	def test_subsidiary_and_copy(self):
		parent = new_company("Brazil Chart Parent", "BCP", is_group=1, **get_fields(TRADE)).insert()
		subsidiary = new_company("Brazil Chart Branch", "BCB", parent_company=parent.name).insert().reload()
		self.assertEqual(self.get_codes(subsidiary.name), self.get_codes(parent.name))
		self.assertEqual(subsidiary.br_main_activity, "Comércio")
		self.assert_defaults(subsidiary, [TRADE])

		# Of the subsidiary only.
		subsidiary.br_manufactures = 1
		subsidiary.save()
		self.assertTrue(get_account(subsidiary.name, "3.1.1.03"))
		self.assertFalse(get_account(parent.name, "3.1.1.03"))

		# ERPNext copies the new accounts of the parent.
		parent.reload().br_provides_services = 1
		parent.save()
		self.assertTrue(get_account(parent.name, "3.1.1.01") and get_account(subsidiary.name, "3.1.1.01"))

	def test_other_charts_are_not_changed(self):
		company = new_company("Brazil Chart Other", "BCO", chart_of_accounts=ERPNEXT_CHART).insert().reload()
		count = frappe.db.count("Account", {"company": company.name})
		company.br_sells_goods = 1
		company.save()
		self.assertEqual(frappe.db.count("Account", {"company": company.name}), count)

		company = new_company("Foreign Chart", "FCH", country="Canada", default_currency="CAD").insert()
		self.assertFalse(company.get("br_main_activity"))
		self.assertFalse(get_account(company.name, "1.1.1.01"))

	def test_native_screens_show_the_chart(self):
		get_charts = frappe.get_attr(frappe.override_whitelisted_method(GET_CHARTS))
		self.assertEqual(
			get_charts("Brazil", with_standard=True), [CHART, "Standard", "Standard with Numbers"]
		)
		self.assertEqual(get_charts("Brazil"), [CHART])
		self.assertNotIn(CHART, get_charts("Canada"))
		roots = get_coa("Account", "Todas as Contas", is_root=True, chart=CHART)
		self.assertEqual(
			[row["value"] for row in roots][:3], ["1 - Ativo", "2 - Passivo", "2.3 - Patrimônio Líquido"]
		)
		self.assertIn("1.1 - Ativo Circulante", [row["value"] for row in get_coa("", "1 - Ativo")])
		self.assertTrue(get_coa("", "All Accounts", chart=ERPNEXT_CHART))
