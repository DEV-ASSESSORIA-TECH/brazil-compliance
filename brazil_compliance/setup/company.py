"""Defaults of a new Company in Brazil: currency, chart, default accounts, tax templates and holidays.

`chart_of_accounts` creates the chart of this app and its default accounts. With the Brazilian chart of ERPNext,
which picks as default any account of the right type and has several of each, the defaults are chosen here by
name, after ERPNext finishes. Existing companies are not changed here;
`site_defaults` has what the installation changes in them.
"""

import frappe
from erpnext.accounts.doctype.account.account import get_account_autoname
from frappe.model.rename_doc import rename_doc
from frappe.utils import getdate

from brazil_compliance.setup import chart_of_accounts

CURRENCY = "BRL"
# Chart of ERPNext, which the app used before having its own. Companies that copy it still receive these accounts.
ERPNEXT_CHART = "Brasileira - Planilha de Contas"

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
IBS_CBS = {"cbs_payable": 0, "ibs_payable": 0}
# Deducted from the price. `validators.withholdings` sets the rates in each invoice.
WITHHELD_BY_CUSTOMER = {
	"irrf_recoverable": 0,
	"pis_recoverable": 0,
	"cofins_recoverable": 0,
	"csll_recoverable": 0,
	"inss_recoverable": 0,
}
WITHHELD_FROM_SUPPLIER = {"irrf_payable": 0, "social_contributions_payable": 0, "inss_payable": 0}
# Description of the row, when it is not the name of the account.
DESCRIPTIONS = {
	"cbs_payable": "CBS",
	"ibs_payable": "IBS",
	"irrf_recoverable": "IRRF retido",
	"pis_recoverable": "PIS retido",
	"cofins_recoverable": "COFINS retida",
	"csll_recoverable": "CSLL retida",
	# The name that the invoice must show (IN RFB 2.110/2022, art. 121).
	"inss_recoverable": "Retenção para a Previdência Social",
}
# Templates that `validators.withholdings` uses in an invoice without tax rows.
SALES_ISS = "ISS a Recolher"
SALES_WITHHELD_ISS = "ISS Retido pelo Cliente"
SALES_WITHHOLDINGS = "ISS a Recolher e Retenções Federais"
SALES_WITHHOLDINGS_AND_ISS = "ISS Retido pelo Cliente e Retenções Federais"
PURCHASE_WITHHOLDINGS = "Retenções Federais de Terceiros"
# DocType, title: rate by key of the account. None is a default: the right one depends on each transaction.
TAX_TEMPLATES = {
	(SALES_TEMPLATE, SALES_WITHHELD_ISS): {"iss_expense": -ISS_RATE, **IBS_CBS},
	(SALES_TEMPLATE, SALES_ISS): {"iss_expense": -ISS_RATE, **IBS_CBS, "iss_payable": ISS_RATE},
	(SALES_TEMPLATE, "IBS e CBS"): IBS_CBS,
	(SALES_TEMPLATE, SALES_WITHHOLDINGS_AND_ISS): {
		"iss_expense": -ISS_RATE,
		**IBS_CBS,
		**WITHHELD_BY_CUSTOMER,
	},
	(SALES_TEMPLATE, SALES_WITHHOLDINGS): {
		"iss_expense": -ISS_RATE,
		**IBS_CBS,
		"iss_payable": ISS_RATE,
		**WITHHELD_BY_CUSTOMER,
	},
	(PURCHASE_TEMPLATE, "ISS Retido de Terceiros"): {"iss_withheld": ISS_RATE},
	(PURCHASE_TEMPLATE, PURCHASE_WITHHOLDINGS): WITHHELD_FROM_SUPPLIER,
	(PURCHASE_TEMPLATE, "ISS e Retenções Federais de Terceiros"): {
		"iss_withheld": ISS_RATE,
		**WITHHELD_FROM_SUPPLIER,
	},
}
# Key of `data/chart_of_accounts.csv`: account of the chart of ERPNext.
ERPNEXT_KEYS = {
	"iss_expense": "(-) ISS 1",
	"iss_payable": "ISS a Recolher",
	"iss_withheld": "ISS Retido de Terceiros a Recolher",
	"cbs_payable": "CBS a Recolher",
	"ibs_payable": "IBS a Recolher",
	"irrf_recoverable": "IRRF a Compensar",
	"pis_recoverable": "PIS Retido a Compensar",
	"cofins_recoverable": "COFINS Retida a Compensar",
	"csll_recoverable": "CSLL Retida a Compensar",
	"inss_recoverable": "INSS Retido a Compensar",
	"irrf_payable": "IRRF Retido de Terceiros a Recolher",
	"social_contributions_payable": "PIS, COFINS e CSLL Retidos de Terceiros a Recolher",
	"inss_payable": "INSS Retido de Terceiros a Recolher",
}

HOLIDAY_LIST = "Feriados Nacionais do Brasil"
HOLIDAY_YEARS = 5


def set_defaults(doc, method=None):
	"""`before_validate` hook for Company. Fills only what was left empty."""
	if doc.get("country") != "Brazil":
		return
	if not doc.is_new():
		if frappe.flags.importing_chart_of_accounts:
			chart_of_accounts.set_party_accounts(doc)
		chart_of_accounts.set_main_activity(doc)
		return
	doc.default_currency = doc.default_currency or CURRENCY
	# ERPNext would use its generic chart. A subsidiary copies the chart of its parent company.
	based_on_company = doc.create_chart_of_accounts_based_on == "Existing Company"
	if not (doc.chart_of_accounts or doc.existing_company or doc.parent_company or based_on_company):
		doc.create_chart_of_accounts_based_on = "Standard Template"
		doc.chart_of_accounts = chart_of_accounts.CHART
	# The setup wizard creates the company before its activities are known: see `setup.wizard`.
	if not frappe.flags.in_setup_wizard:
		chart_of_accounts.fill_activities(doc)
	chart_of_accounts.set_main_activity(doc)


def set_up_company(doc, method=None):
	"""`on_update` hook for Company, which runs after ERPNext creates the accounts. Later, only new
	activities change something."""
	if doc.get("country") != "Brazil":
		return
	if not doc.flags.in_insert:
		chart_of_accounts.update_activities(doc)
		return
	chart_of_accounts.set_up_chart(doc)
	set_default_accounts(doc)
	set_cash_payment_account(doc)
	remove_erpnext_templates(doc.name)
	create_tax_templates(doc.name)
	if not doc.default_holiday_list:
		doc.db_set("default_holiday_list", get_holiday_list())


def set_default_accounts(doc) -> None:
	"""Choose the default accounts of a company with the Brazilian chart of ERPNext, or with a copy of it."""
	if doc.chart_of_accounts != ERPNEXT_CHART and not doc.existing_company:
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


def set_cash_payment_account(doc) -> None:
	"""ERPNext gives the payments in cash the first cash account of the new company, before its default one is
	chosen here."""
	if not doc.default_cash_account:
		return
	doc.set_mode_of_payment_account()
	cash = frappe.db.get_value("Mode of Payment", {"type": "Cash"})
	if not cash:
		return
	row = {"parent": cash, "parenttype": "Mode of Payment", "company": doc.name}
	frappe.db.set_value("Mode of Payment Account", row, "default_account", doc.default_cash_account)
	frappe.clear_document_cache("Mode of Payment", cash)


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
	if chart_of_accounts.has_chart(company):
		accounts = chart_of_accounts.get_key_accounts(company)
	else:
		accounts = {key: get_account(company, account_name) for key, account_name in ERPNEXT_KEYS.items()}
	for (doctype, title), rates in TAX_TEMPLATES.items():
		if not all(accounts[key] for key in rates):
			continue
		template = frappe.new_doc(doctype, title=title, company=company)
		for key, rate in rates.items():
			row = {
				"charge_type": "On Net Total",
				"account_head": accounts[key],
				"description": DESCRIPTIONS.get(key)
				or frappe.db.get_value("Account", accounts[key], "account_name"),
				"rate": rate,
				"cost_center": cost_center,
			}
			if key in IBS_CBS and "iss_expense" in rates:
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
