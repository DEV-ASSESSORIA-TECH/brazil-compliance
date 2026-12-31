"""Chart of accounts of this app: accounts common to every company and those of each activity.

`data/chart_of_accounts.csv` has the accounts. `activities` is empty in the common ones, `company_field` is the
default account of the Company that the account fills in, and `key` identifies the ones that the tax templates use.
`br_chart_code` keeps the original code in the Account, so the accountant may change its number and its name.

ERPNext only reads the charts of its own folder. The accounts are created before it looks for them, and it
creates its own only for a company without any.
"""

import csv
from functools import lru_cache

import frappe
from erpnext.accounts.doctype.account.chart_of_accounts import chart_of_accounts as erpnext_charts
from erpnext.accounts.doctype.chart_of_accounts_importer.chart_of_accounts_importer import (
	import_coa as import_erpnext_coa,
)
from erpnext.accounts.doctype.financial_report_template.financial_report_template import (
	sync_financial_report_templates,
)
from erpnext.accounts.utils import get_coa as get_erpnext_coa
from frappe import _

from brazil_compliance.core.activities import (
	MANUFACTURING,
	SERVICES,
	TRADE,
	has_own_chart,
	suggest_activities,
)

CHART = "Brasil - Plano de Contas"
ERPNEXT_CHART = "Brasileira - Planilha de Contas"
# Activity: field of the Company, option of `br_main_activity`.
ACTIVITIES = {
	SERVICES: ("br_provides_services", "Serviços"),
	TRADE: ("br_sells_goods", "Comércio"),
	MANUFACTURING: ("br_manufactures", "Indústria"),
}
MAIN_ACTIVITY = "br_main_activity"
ACTIVITY_FIELDS = (*(field for field, _option in ACTIVITIES.values()), MAIN_ACTIVITY)

# Item Group of ERPNext that receives the accounts of the activity, and the one created when it is taken.
ITEM_GROUPS = {
	SERVICES: ("Services", "Serviços"),
	TRADE: ("Products", "Mercadorias para Revenda"),
	MANUFACTURING: ("Products", "Produtos Fabricados"),
}
# Warehouses that ERPNext creates: number of their account in the manufacturing.
WAREHOUSE_ACCOUNTS = {"Work In Progress": "1.1.5.03", "Finished Goods": "1.1.5.04"}


@lru_cache
def get_rows() -> tuple[dict, ...]:
	path = frappe.get_app_path("brazil_compliance", "data", "chart_of_accounts.csv")
	with open(path, encoding="utf-8", newline="") as file:
		rows = list(csv.DictReader(file))
	for row in rows:
		row["activities"] = row["activities"].split()
		# The number of a root account may have a dot, as in "2.3".
		row["parent"] = None if row["root_type"] else row["code"].rpartition(".")[0]
	groups = {row["parent"] for row in rows}
	root_types = {}
	for row in rows:
		row["is_group"] = row["code"] in groups
		root_types[row["code"]] = row["root_type"] or root_types[row["parent"]]
		row["inherited_root_type"] = root_types[row["code"]]
	return tuple(rows)


def select_rows(activities, common: bool = True) -> list[dict]:
	"""Accounts of the activities, and the common ones, with their groups."""
	rows = {row["code"]: row for row in get_rows()}
	selected = set()
	for row in rows.values():
		if row["is_group"] or not (
			set(row["activities"]) & set(activities) or (common and not row["activities"])
		):
			continue
		code = row["code"]
		while code:
			selected.add(code)
			code = rows[code]["parent"]
	return [row for code, row in rows.items() if code in selected]


def get_tree(activities) -> dict:
	"""The chart as ERPNext reads it from its files."""
	tree, nodes = {}, {}
	for row in select_rows(activities):
		node = {"account_number": row["code"]}
		for field in ("root_type", "account_type"):
			if row[field]:
				node[field] = row[field]
		if row["is_group"]:
			node["is_group"] = 1
		nodes[row["code"]] = node
		(nodes[row["parent"]] if row["parent"] else tree)[row["name"]] = node
	return tree


def get_default_codes(activities) -> dict[str, str]:
	"""Field of the Company: number of its account. The first activity prevails, and any of them over the common
	accounts."""

	def get_priority(row):
		positions = [activities.index(activity) for activity in row["activities"] if activity in activities]
		return min(positions, default=len(activities))

	codes = {}
	for row in sorted(select_rows(activities), key=get_priority):
		if row["company_field"]:
			codes.setdefault(row["company_field"], row["code"])
	return codes


def get_account(company: str, code: str) -> str | None:
	"""Enabled account that has the code in this chart, whatever its number and name are now."""
	return frappe.db.get_value("Account", {"company": company, "br_chart_code": code, "disabled": 0})


def has_chart(company: str) -> bool:
	return bool(frappe.db.exists("Account", {"company": company, "br_chart_code": ["is", "set"]}))


def get_key_accounts(company: str) -> dict[str, str | None]:
	"""Accounts used by the tax templates, by key."""
	return {row["key"]: get_account(company, row["code"]) for row in get_rows() if row["key"]}


def set_codes(codes: dict[str, str]) -> None:
	frappe.db.bulk_update(
		"Account", {name: {"br_chart_code": code} for name, code in codes.items()}, update_modified=False
	)


def copy_codes(company: str, source: str) -> None:
	"""ERPNext copies the number and the name of the accounts of another company, but not the code."""
	fields = ["name", "account_number", "account_name", "br_chart_code"]
	codes = {
		(account.account_number, account.account_name): account.br_chart_code
		for account in frappe.get_all("Account", {"company": source, "br_chart_code": ["is", "set"]}, fields)
	}
	accounts = frappe.get_all("Account", {"company": company}, fields)
	set_codes(
		{
			account.name: code
			for account in accounts
			if (code := codes.get((account.account_number, account.account_name)))
		}
	)


def get_activities(doc) -> list[str]:
	"""Activities checked in the Company, the main one first."""
	activities = [activity for activity, (field, _option) in ACTIVITIES.items() if doc.get(field)]
	return sorted(activities, key=lambda activity: ACTIVITIES[activity][1] != doc.get(MAIN_ACTIVITY))


def set_activities(doc, activities) -> None:
	for activity, (field, _option) in ACTIVITIES.items():
		doc.set(field, int(activity in activities))
	doc.set(MAIN_ACTIVITY, ACTIVITIES[activities[0]][1] if activities else None)


def fill_activities(doc) -> None:
	"""Choose the activities of a new company that has none: those of the company whose accounts it copies, or
	those of its CNAEs."""
	if get_activities(doc):
		return
	source = doc.get("parent_company")
	# The field keeps its value when the user goes back to a chart.
	if not source and doc.get("create_chart_of_accounts_based_on") == "Existing Company":
		source = doc.get("existing_company")
	if source:
		values = frappe.db.get_value("Company", source, ACTIVITY_FIELDS, as_dict=True)
		if values and (activities := get_activities(values)):
			set_activities(doc, activities)
		return
	if doc.get("chart_of_accounts") != CHART:
		return
	cnaes = [doc.get("br_main_cnae"), *(row.cnae for row in doc.get("br_secondary_cnaes") or [])]
	set_activities(doc, suggest_activities(cnaes) or [SERVICES])
	if not has_own_chart(doc.get("br_main_cnae")):
		frappe.msgprint(get_missing_chart_message(), title=_("Chart of Accounts"), indicator="orange")


def get_missing_chart_message() -> str:
	return _(
		"The chart of accounts does not yet have the accounts of rural activities and associations. Review it with your accountant"
	)


def set_main_activity(doc) -> None:
	"""The main activity is one of those checked."""
	activities = get_activities(doc)
	doc.set(MAIN_ACTIVITY, ACTIVITIES[activities[0]][1] if activities else None)


def create_chart(doc, method=None) -> None:
	"""`after_insert` hook for Company, before ERPNext looks for the accounts in `on_update`."""
	if doc.get("country") != "Brazil" or doc.get("chart_of_accounts") != CHART or doc.get("existing_company"):
		return
	if frappe.local.flags.ignore_chart_of_accounts:
		return
	previous = frappe.local.flags.ignore_root_company_validation
	frappe.local.flags.ignore_root_company_validation = True
	try:
		sync_financial_report_templates()
		erpnext_charts.create_charts(doc.name, custom_chart=get_tree(get_activities(doc)))
	finally:
		frappe.local.flags.ignore_root_company_validation = previous
	set_codes(
		dict(frappe.get_all("Account", {"company": doc.name}, ["name", "account_number"], as_list=True))
	)
	doc.create_default_warehouses()


def set_up_chart(doc) -> None:
	"""Complete the new company: default accounts, and the accounts missing in a copy of the chart."""
	source = doc.get("existing_company")
	if source:
		copy_codes(doc.name, source)
	if not has_chart(doc.name):
		return
	activities = get_activities(doc)
	if source:
		copied = get_activities(frappe.db.get_value("Company", source, ACTIVITY_FIELDS, as_dict=True))
		add_accounts(doc, [activity for activity in activities if activity not in copied])
	set_default_accounts(doc, activities)
	set_up_stock(doc, activities)


def update_activities(doc) -> None:
	"""Add the accounts of the activities checked in a company that already exists. Nothing is removed."""
	before = doc.get_doc_before_save()
	if not before:
		return
	previous, activities = get_activities(before), get_activities(doc)
	added = [activity for activity in activities if activity not in previous]
	if not added:
		return
	if not has_chart(doc.name):
		if not frappe.flags.in_setup_wizard:
			frappe.msgprint(
				_("{0} has another chart of accounts, so no account was created for its activities").format(
					frappe.bold(doc.name)
				),
				title=_("Chart of Accounts"),
				indicator="orange",
			)
		return
	created = add_accounts(doc, added)
	set_default_accounts(doc, activities, replace=bool(doc.flags.replace_default_accounts))
	set_up_stock(doc, activities)
	if created and not frappe.flags.in_setup_wizard:
		frappe.msgprint(
			_("Accounts created: {0}").format(", ".join(created))
			+ "<br><br>"
			+ _(
				"The default accounts already filled in did not change. Check them, mainly the Default Inventory Account."
			),
			title=_("Chart of Accounts"),
			indicator="blue",
		)


def add_accounts(doc, activities) -> list[str]:
	"""Create the accounts of the activities that the company does not have."""
	filters = {"company": doc.name, "br_chart_code": ["is", "set"]}
	accounts = dict(frappe.get_all("Account", filters, ["br_chart_code", "name"], as_list=True))
	created, without_number = [], []
	previous = frappe.local.flags.ignore_root_company_validation
	# ERPNext only accepts new accounts in the parent company, and copies them to its subsidiaries.
	frappe.local.flags.ignore_root_company_validation = bool(doc.parent_company)
	try:
		for row in select_rows(activities, common=False):
			code = row["code"]
			if code in accounts:
				continue
			if name := get_same_account(doc.name, row):
				set_codes({name: code})
				accounts[code] = name
				continue
			number_in_use = frappe.db.exists("Account", {"company": doc.name, "account_number": code})
			account = frappe.new_doc(
				"Account",
				company=doc.name,
				account_name=row["name"],
				account_number=None if number_in_use else code,
				br_chart_code=code,
				parent_account=accounts.get(row["parent"]),
				root_type=row["inherited_root_type"],
				account_type=row["account_type"],
				is_group=int(row["is_group"]),
			)
			account.flags.ignore_permissions = True
			accounts[code] = account.insert().name
			created.append(account.name)
			if number_in_use:
				without_number.append(f"{code} - {row['name']}")
	finally:
		frappe.local.flags.ignore_root_company_validation = previous
	if without_number:
		frappe.msgprint(
			_(
				"The company already uses these numbers in other accounts, so these were created without one: {0}"
			).format(", ".join(without_number)),
			title=_("Chart of Accounts"),
			indicator="orange",
		)
	return created


def get_same_account(company: str, row: dict) -> str | None:
	"""Account that the accountant created before the app needed it."""
	filters = {
		"company": company,
		"account_name": row["name"],
		"is_group": int(row["is_group"]),
		"root_type": row["inherited_root_type"],
		"br_chart_code": ["is", "not set"],
	}
	account = frappe.db.get_value("Account", filters, ["name", "account_type"], as_dict=True)
	return account.name if account and (account.account_type or "") == row["account_type"] else None


def set_default_accounts(doc, activities, replace: bool = True) -> None:
	for field, code in get_default_codes(activities).items():
		if (replace or not doc.get(field)) and (account := get_account(doc.name, code)):
			doc.db_set(field, account)
	if doc.default_cash_account:
		doc.set_mode_of_payment_account()


def set_up_stock(doc, activities) -> None:
	if MANUFACTURING in activities:
		set_warehouse_accounts(doc.name)
	# The company has a single default account of each kind, which is enough for a single activity.
	if len(activities) > 1:
		for activity in activities:
			set_item_group_accounts(doc.name, activity)


def get_native_names(name: str) -> set[str]:
	"""Names that ERPNext gives to a record of its setup, in the language of the site or of the user."""
	return {name, _(name), _(name, lang=frappe.db.get_default("lang"))}


def set_warehouse_accounts(company: str) -> None:
	"""Work in progress and finished goods have their own accounts, while they have no stock movement."""
	for warehouse_name, code in WAREHOUSE_ACCOUNTS.items():
		filters = {
			"company": company,
			"warehouse_name": ["in", list(get_native_names(warehouse_name))],
			"account": ["is", "not set"],
		}
		warehouse, account = frappe.db.get_value("Warehouse", filters), get_account(company, code)
		if warehouse and account and not frappe.db.exists("Stock Ledger Entry", {"warehouse": warehouse}):
			frappe.db.set_value("Warehouse", warehouse, "account", account)


def set_item_group_accounts(company: str, activity: str) -> None:
	"""Income and cost of what each activity sells, in its Item Group."""
	codes = get_default_codes([activity])
	income = get_account(company, codes["default_income_account"])
	if not income or frappe.db.exists(
		"Item Default", {"parenttype": "Item Group", "company": company, "income_account": income}
	):
		return
	values = {"company": company, "income_account": income}
	if activity != SERVICES:
		cost = get_account(company, codes["default_expense_account"])
		values.update(default_cogs_account=cost, expense_account=cost)

	group = get_item_group(company, *ITEM_GROUPS[activity])
	if not group:
		return
	group.append("item_group_defaults", values)
	group.flags.ignore_permissions = True
	group.save()


def get_item_group(company: str, native_name: str, own_name: str):
	"""The group of ERPNext, or one of the app when the company already uses the former for something else."""
	for name in (*sorted(get_native_names(native_name)), own_name):
		if not frappe.db.exists("Item Group", {"name": name, "is_group": 0}):
			continue
		group = frappe.get_doc("Item Group", name)
		if not any(row.company == company for row in group.item_group_defaults):
			return group
	root = frappe.db.get_value("Item Group", {"is_group": 1, "parent_item_group": ["is", "not set"]})
	if not root or frappe.db.exists("Item Group", own_name):
		return None
	return frappe.new_doc("Item Group", item_group_name=own_name, parent_item_group=root)


@frappe.whitelist()
def get_charts_for_country(country: str, with_standard: bool | str = False) -> list[str]:
	"""Replaces the ERPNext method: for Brazil, the chart of this app takes the place of the one of ERPNext, which
	has expenses as income. A company that already uses that one keeps it."""
	charts = erpnext_charts.get_charts_for_country(country, with_standard)
	if country != "Brazil":
		return charts
	return [CHART, *(chart for chart in charts if chart != ERPNEXT_CHART)]


@frappe.whitelist()
def get_coa(
	doctype: str, parent: str, is_root: bool | str | None = None, chart: str | None = None
) -> list[dict]:
	"""Replaces the ERPNext method, which shows a chart in the setup wizard, with the accounts of every activity."""
	if (chart or frappe.flags.chart) != CHART:
		return get_erpnext_coa(doctype, parent, is_root, chart)
	# "Expand all" asks for the children without the chart.
	frappe.flags.chart = CHART
	accounts = erpnext_charts.build_tree_from_json(CHART, chart_data=get_tree(list(ACTIVITIES)))
	# In the setup wizard, the browser may send the name of the root in a language that the server does not use yet.
	names = {account["value"] for account in accounts}
	return [
		account for account in accounts if account["parent_account"] == (parent if parent in names else None)
	]


@frappe.whitelist()
def import_coa(file_name: str, company: str):
	"""Replaces the ERPNext method, which imports a chart from a file: see `set_party_accounts`."""
	frappe.flags.importing_chart_of_accounts = True
	try:
		return import_erpnext_coa(file_name, company)
	finally:
		frappe.flags.importing_chart_of_accounts = False


def set_party_accounts(doc) -> None:
	"""After an import, ERPNext takes any account of the type, even one of advances, which it then refuses."""
	for field, account_type, root_type in (
		("default_receivable_account", "Receivable", "Asset"),
		("default_payable_account", "Payable", "Liability"),
	):
		filters = {
			"company": doc.name,
			"account_type": account_type,
			"root_type": root_type,
			"is_group": 0,
			"account_currency": doc.default_currency,
		}
		if account := frappe.db.get_value("Account", filters, order_by="lft asc"):
			doc.set(field, account)
