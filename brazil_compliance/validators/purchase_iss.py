"""ISS withheld from the supplier in a purchase invoice.

The rate is the one of the tax row, and ERPNext would apply it to the goods of the invoice too: when there are
other items, the row receives the amount over the services."""

import frappe
from frappe.utils import flt

from brazil_compliance.setup.chart_of_accounts import get_key_accounts, has_chart
from brazil_compliance.setup.company import ERPNEXT_KEYS, get_account
from brazil_compliance.validators.invoice import load_taxes_template, repeat_until_stable

KEY = "iss_withheld"
# Rate that gave the amount of the row, which ERPNext does not keep in a row with an amount.
RATE_FIELD = "br_calculated_rate"


def set_tax_row(doc, method=None):
	"""`before_validate` hook for Purchase Invoice, before the federal withholdings. The total of a draft does
	not change while it is submitted."""
	doc.flags.br_purchase_iss_rate = None
	if doc.docstatus != 0 or doc.get("is_opening") == "Yes" or not doc.get("company"):
		return
	if frappe.get_cached_value("Company", doc.company, "country") != "Brazil":
		return
	load_taxes_template(doc)
	row = get_tax_row(doc)
	if not row:
		return
	if row.charge_type == "On Net Total":
		row.set(RATE_FIELD, 0)
		services = get_services(doc)
		if not row.rate or not services or len(services) == len(doc.items):
			return
		rate = row.rate
	elif row.get(RATE_FIELD) and not was_typed(doc, row):
		rate = row.get(RATE_FIELD)
	else:
		# From now on, the amount is the one of the user.
		row.set(RATE_FIELD, 0)
		return
	doc.flags.br_purchase_iss_rate = flt(rate)
	doc.set_missing_values(for_validate=True)
	doc.calculate_taxes_and_totals()
	repeat_until_stable(doc, lambda: update_tax_row(doc))


def update_tax_row(doc) -> None:
	"""Put the ISS over the services in the row, when `set_tax_row` found that it follows them."""
	rate = doc.flags.br_purchase_iss_rate
	row = get_tax_row(doc) if rate else None
	if not row:
		return
	services = get_services(doc)
	if len(services) == len(doc.items):
		row.update({"charge_type": "On Net Total", "rate": rate, RATE_FIELD: 0})
		return
	base = sum(flt(item.net_amount) for item in services)
	amount = flt(base * rate / 100, row.precision("tax_amount"))
	row.update({"charge_type": "Actual", "rate": 0, "tax_amount": amount, RATE_FIELD: rate})


def was_typed(doc, row) -> bool:
	"""Whether the user changed the amount after the last save, or the one copied to a return."""
	before, sign = doc.get_doc_before_save(), 1
	if not before and doc.get("is_return") and doc.get("return_against"):
		before, sign = frappe.get_doc(doc.doctype, doc.return_against), -1
	previous = before and get_tax_row(before)
	return bool(previous and flt(flt(row.tax_amount) - sign * flt(previous.tax_amount), 6))


def get_services(doc) -> list:
	"""Items with a national code in their Item, or that have federal withholdings."""
	codes = {item.item_code for item in doc.items if item.item_code}
	services = set(
		frappe.get_all(
			"Item", {"name": ["in", list(codes)], "br_national_service": ["is", "set"]}, pluck="name"
		)
		if codes
		else ()
	)
	return [
		item
		for item in doc.items
		if item.item_code in services
		or item.get("br_withholding_type")
		or item.get("br_has_inss_withholding")
	]


def get_tax_row(doc):
	"""The row that takes the ISS out of the total, when there is only one."""
	account = (
		get_key_accounts(doc.company)[KEY]
		if has_chart(doc.company)
		else get_account(doc.company, ERPNEXT_KEYS[KEY])
	)
	rows = [row for row in doc.taxes if account and row.account_head == account]
	if len(rows) != 1 or rows[0].charge_type not in ("On Net Total", "Actual"):
		return None
	return rows[0] if rows[0].add_deduct_tax == "Deduct" else None
