"""Defaults of a new Company in Brazil: currency, chart, default accounts, tax templates and holidays.

ERPNext creates the accounts, warehouses and cost centers in the `on_update` of the Company, and
picks as default any account of the right type. The Brazilian chart has several of each, so the
defaults are chosen here by name, after ERPNext finishes. Existing companies are not changed here;
`site_defaults` has what the installation changes in them.
"""

import frappe
from erpnext.accounts.doctype.account.account import get_account_autoname
from frappe.model.rename_doc import rename_doc
from frappe.utils import getdate

CURRENCY = "BRL"
CHART = "Brasileira - Planilha de Contas"

# Company field: account of the Brazilian chart.
DEFAULT_ACCOUNTS = {
	"default_receivable_account": "Clientes",
	"default_payable_account": "Fornecedores",
	"default_bank_account": "Bancos",
	"default_cash_account": "Caixa",
	"default_income_account": "Receita da Prestação de Serviços – Mercado Interno",  # noqa: RUF001
	"service_expense_account": "Custo dos Serviços Prestados em Geral",
	"round_off_account": "Arredondamentos",
	# ERPNext would choose the accounts of the rural activity, the only ones with these types in the chart.
	"stock_adjustment_account": "AJUSTES DE ESTOQUES DECORRENTES DE ARBITRAMENTO 1",
	"depreciation_expense_account": "Encargos de Depreciação e Amortização 2",
	"stock_received_but_not_billed": "Mercadorias Recebidas e Não Faturadas",
	"br_iss_expense_account": "(-) ISS 1",
	"br_iss_payable_account": "ISS a Recolher",
	"br_cbs_payable_account": "CBS a Recolher",
	"br_ibs_payable_account": "IBS a Recolher",
	"br_irrf_recoverable_account": "IRRF a Compensar",
	"br_pis_recoverable_account": "PIS Retido a Compensar",
	"br_cofins_recoverable_account": "COFINS Retida a Compensar",
	"br_csll_recoverable_account": "CSLL Retida a Compensar",
	"br_inss_recoverable_account": "INSS Retido a Compensar",
	"br_irrf_payable_account": "IRRF Retido de Terceiros a Recolher",
	"br_social_contributions_payable_account": "PIS, COFINS e CSLL Retidos de Terceiros a Recolher",
	"br_inss_payable_account": "INSS Retido de Terceiros a Recolher",
}
# Type the chart leaves empty or, for the cash account, sets as Bank.
ACCOUNT_TYPES = {
	"Caixa": "Cash",
	"(-) ISS 1": "Tax",
	"AJUSTES DE ESTOQUES DECORRENTES DE ARBITRAMENTO 1": "Stock Adjustment",
	"Encargos de Depreciação e Amortização 2": "Depreciation",
}
# The chart has this account in Spanish, copied from the Mexican one, with a space before the name.
RENAMED_ACCOUNTS = {" Gastos incluidos en la valoración": "Mercadorias Recebidas e Não Faturadas"}
# Accounts that tell a copy of the Brazilian chart from other charts.
CHART_ACCOUNTS = ("(-) Outras Despesas Financeiras 1", "Tributos Municipais a Recolher")
# Account missing from the chart: account in the same group, type. Not created without the former.
NEW_ACCOUNTS = {
	"Arredondamentos": ("(-) Outras Despesas Financeiras 1", "Round Off"),
	"ISS a Recolher": ("Tributos Municipais a Recolher", "Tax"),
	"ISS Retido de Terceiros a Recolher": ("Tributos Municipais a Recolher", "Tax"),
	"Simples Nacional a Recolher": ("Tributos Municipais a Recolher", "Tax"),
	"(-) Simples Nacional": ("(-) ISS 1", "Tax"),
	"IBS a Recolher": ("Tributos Municipais a Recolher", "Tax"),
	"CBS a Recolher": ("Tributos Municipais a Recolher", "Tax"),
	"IBS a Recuperar": ("Tributos Municipais a Recuperar", "Tax"),
	"CBS a Recuperar": ("Tributos Municipais a Recuperar", "Tax"),
	"IRRF a Compensar": ("Tributos Municipais a Recuperar", "Tax"),
	"PIS Retido a Compensar": ("Tributos Municipais a Recuperar", "Tax"),
	"COFINS Retida a Compensar": ("Tributos Municipais a Recuperar", "Tax"),
	"CSLL Retida a Compensar": ("Tributos Municipais a Recuperar", "Tax"),
	"INSS Retido a Compensar": ("Tributos Municipais a Recuperar", "Tax"),
	"IRRF Retido de Terceiros a Recolher": ("Tributos Municipais a Recolher", "Tax"),
	"PIS, COFINS e CSLL Retidos de Terceiros a Recolher": ("Tributos Municipais a Recolher", "Tax"),
	"INSS Retido de Terceiros a Recolher": ("Tributos Municipais a Recolher", "Tax"),
}

SALES_TEMPLATE = "Sales Taxes and Charges Template"
PURCHASE_TEMPLATE = "Purchase Taxes and Charges Template"
# ERPNext creates "Brazil ICMS 19%" and others, which add to the price taxes that are already in it.
ERPNEXT_TEMPLATES = "Brazil "
# The maximum, which the customer withholds when the NFS-e has no rate. The municipality defines the rate.
ISS_RATE = 5
# Added to the price. `validators.ibs_cbs` sets the rates in each invoice.
IBS_CBS = {"CBS a Recolher": 0, "IBS a Recolher": 0}
# Deducted from the price. `validators.withholdings` sets the rates in each invoice.
WITHHELD_BY_CUSTOMER = {
	"IRRF a Compensar": 0,
	"PIS Retido a Compensar": 0,
	"COFINS Retida a Compensar": 0,
	"CSLL Retida a Compensar": 0,
	"INSS Retido a Compensar": 0,
}
WITHHELD_FROM_SUPPLIER = {
	"IRRF Retido de Terceiros a Recolher": 0,
	"PIS, COFINS e CSLL Retidos de Terceiros a Recolher": 0,
	"INSS Retido de Terceiros a Recolher": 0,
}
DESCRIPTIONS = {
	"CBS a Recolher": "CBS",
	"IBS a Recolher": "IBS",
	"IRRF a Compensar": "IRRF retido",
	"PIS Retido a Compensar": "PIS retido",
	"COFINS Retida a Compensar": "COFINS retida",
	"CSLL Retida a Compensar": "CSLL retida",
	# The name that the invoice must show (IN RFB 2.110/2022, art. 121).
	"INSS Retido a Compensar": "Retenção para a Previdência Social",
}
# DocType, title: rate by account. None is a default: the right one depends on each transaction.
TAX_TEMPLATES = {
	(SALES_TEMPLATE, "ISS Retido pelo Cliente"): {"(-) ISS 1": -ISS_RATE, **IBS_CBS},
	(SALES_TEMPLATE, "ISS a Recolher"): {"(-) ISS 1": -ISS_RATE, **IBS_CBS, "ISS a Recolher": ISS_RATE},
	(SALES_TEMPLATE, "IBS e CBS"): IBS_CBS,
	(SALES_TEMPLATE, "ISS Retido pelo Cliente e Retenções Federais"): {
		"(-) ISS 1": -ISS_RATE,
		**IBS_CBS,
		**WITHHELD_BY_CUSTOMER,
	},
	(SALES_TEMPLATE, "ISS a Recolher e Retenções Federais"): {
		"(-) ISS 1": -ISS_RATE,
		**IBS_CBS,
		"ISS a Recolher": ISS_RATE,
		**WITHHELD_BY_CUSTOMER,
	},
	(PURCHASE_TEMPLATE, "ISS Retido de Terceiros"): {"ISS Retido de Terceiros a Recolher": ISS_RATE},
	(PURCHASE_TEMPLATE, "Retenções Federais de Terceiros"): WITHHELD_FROM_SUPPLIER,
	(PURCHASE_TEMPLATE, "ISS e Retenções Federais de Terceiros"): {
		"ISS Retido de Terceiros a Recolher": ISS_RATE,
		**WITHHELD_FROM_SUPPLIER,
	},
}

HOLIDAY_LIST = "Feriados Nacionais do Brasil"
HOLIDAY_YEARS = 5


def set_defaults(doc, method=None):
	"""`before_validate` hook for Company. Fills only what was left empty."""
	if not doc.is_new() or doc.get("country") != "Brazil":
		return
	doc.default_currency = doc.default_currency or CURRENCY
	# ERPNext would use its generic chart. A subsidiary copies the chart of its parent company.
	based_on_company = doc.create_chart_of_accounts_based_on == "Existing Company"
	if not (doc.chart_of_accounts or doc.existing_company or doc.parent_company or based_on_company):
		doc.create_chart_of_accounts_based_on = "Standard Template"
		doc.chart_of_accounts = CHART


def set_up_company(doc, method=None):
	"""`on_update` hook for Company, which runs after ERPNext creates the accounts. Only on creation."""
	if not doc.flags.in_insert or doc.get("country") != "Brazil":
		return
	set_default_accounts(doc)
	remove_erpnext_templates(doc.name)
	create_tax_templates(doc.name)
	if not doc.default_holiday_list:
		doc.db_set("default_holiday_list", get_holiday_list())


def set_default_accounts(doc) -> None:
	"""Choose the default accounts of a company with the Brazilian chart, or with a copy of it."""
	if doc.chart_of_accounts != CHART and not doc.existing_company:
		return
	if not all(get_account(doc.name, account_name) for account_name in CHART_ACCOUNTS):
		return

	# A subsidiary keeps the names of its parent company, which the consolidated reports compare.
	if not doc.parent_company:
		for account_name, new_name in RENAMED_ACCOUNTS.items():
			rename_account(doc.name, account_name, new_name)
	for account_name, (sibling, account_type) in NEW_ACCOUNTS.items():
		if get_account(doc.name, sibling) and not get_account(doc.name, account_name):
			create_account(doc.name, account_name, sibling, account_type)
	for account_name, account_type in ACCOUNT_TYPES.items():
		if name := get_account(doc.name, account_name):
			account = frappe.get_doc("Account", name)
			if account.account_type != account_type:
				account.account_type = account_type
				account.flags.ignore_permissions = True
				account.save()

	for field, account_name in DEFAULT_ACCOUNTS.items():
		if account := get_account(doc.name, account_name):
			doc.db_set(field, account)
	if doc.default_cash_account:
		doc.set_mode_of_payment_account()


def remove_erpnext_templates(company: str) -> None:
	"""Remove the tax templates that ERPNext created for the new company, and their accounts."""
	filters = {"company": company, "title": ["like", f"{ERPNEXT_TEMPLATES}%"]}
	accounts = set()
	for doctype in (SALES_TEMPLATE, PURCHASE_TEMPLATE, "Item Tax Template"):
		for name in frappe.get_all(doctype, filters, pluck="name"):
			accounts.update(
				row.get("account_head") or row.tax_type for row in frappe.get_doc(doctype, name).taxes
			)
			delete(doctype, name)

	groups = {frappe.db.get_value("Account", account, "parent_account") for account in accounts}
	for group in groups:
		children = set(frappe.get_all("Account", {"parent_account": group}, pluck="name"))
		# A group with other accounts came from the chart of accounts.
		if children <= accounts:
			for name in (*children, group):
				delete("Account", name)


def delete(doctype: str, name: str) -> None:
	frappe.delete_doc(doctype, name, ignore_permissions=True, delete_permanently=True)


def create_tax_templates(company: str) -> None:
	"""Create the templates whose accounts are in the chart of the company."""
	cost_center = frappe.db.get_value("Company", company, "cost_center")
	for (doctype, title), rates in TAX_TEMPLATES.items():
		accounts = {account_name: get_account(company, account_name) for account_name in rates}
		if not all(accounts.values()):
			continue
		template = frappe.new_doc(doctype, title=title, company=company)
		for account_name, rate in rates.items():
			row = {
				"charge_type": "On Net Total",
				"account_head": accounts[account_name],
				"description": DESCRIPTIONS.get(account_name, account_name),
				"rate": rate,
				"cost_center": cost_center,
			}
			if account_name in IBS_CBS and "(-) ISS 1" in rates:
				# The ISS, deducted in the first row, is not in the base (LC 214/2025, art. 12, § 2º, V).
				row.update(charge_type="On Previous Row Total", row_id=1)
			if doctype == PURCHASE_TEMPLATE:
				row.update(category="Total", add_deduct_tax="Deduct")
			template.append("taxes", row)
		template.flags.ignore_permissions = True
		template.insert()


def unset_default_template(doc, method=None):
	"""`before_insert` hook for the tax templates. ERPNext also creates its own, with ICMS as default, when
	a chart of accounts is imported or the country of the Company changes."""
	from_erpnext = doc.flags.ignore_validate and (doc.title or "").startswith(ERPNEXT_TEMPLATES)
	if from_erpnext and frappe.db.get_value("Company", doc.company, "country") == "Brazil":
		doc.is_default = 0


def get_account(company: str, account_name: str) -> str | None:
	return frappe.db.get_value(
		"Account", {"company": company, "account_name": account_name, "is_group": 0, "disabled": 0}
	)


def create_account(company: str, account_name: str, sibling: str, account_type: str) -> None:
	account = frappe.get_doc(
		{
			"doctype": "Account",
			"account_name": account_name,
			"company": company,
			"parent_account": frappe.db.get_value("Account", get_account(company, sibling), "parent_account"),
			"account_type": account_type,
		}
	)
	account.flags.ignore_permissions = True
	account.insert()


def rename_account(company: str, account_name: str, new_name: str) -> None:
	account = get_account(company, account_name)
	if not account or get_account(company, new_name):
		return
	number = frappe.db.get_value("Account", account, "account_number")
	new_id = get_account_autoname(number, new_name, company)
	# A group or a disabled account may have the name.
	if frappe.db.exists("Account", new_id):
		return
	frappe.db.set_value("Account", account, "account_name", new_name)
	rename_doc(
		"Account",
		account,
		new_id,
		ignore_permissions=True,
		show_alert=False,
	)


def get_holiday_list() -> str:
	"""The list of national holidays in force, created when there is none."""
	from holidays import country_holidays

	today = getdate()
	filters = {
		"holiday_list_name": ["like", f"{HOLIDAY_LIST}%"],
		"from_date": ["<=", today],
		"to_date": [">=", today],
	}
	if name := frappe.db.get_value("Holiday List", filters, order_by="to_date desc"):
		return name

	last_year = today.year + HOLIDAY_YEARS - 1
	holidays = country_holidays("BR", years=range(today.year, last_year + 1), language="pt_BR")
	holiday_list = frappe.get_doc(
		{
			"doctype": "Holiday List",
			"holiday_list_name": f"{HOLIDAY_LIST} {today.year}-{last_year}",
			"from_date": f"{today.year}-01-01",
			"to_date": f"{last_year}-12-31",
			"country": "BR",
			"holidays": [
				{"holiday_date": day, "description": description}
				for day, description in sorted(holidays.items())
			],
		}
	)
	holiday_list.flags.ignore_permissions = True
	return holiday_list.insert().name
