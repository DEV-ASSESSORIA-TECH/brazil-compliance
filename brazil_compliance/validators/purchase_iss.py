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
# The amount itself: another one in the row was typed, also in a copy of the invoice.
AMOUNT_FIELD = "br_calculated_amount"
SERVICE_FIELDS = ("br_national_service", "br_withholding_type", "br_has_inss_withholding")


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
	is_return = bool(doc.get("is_return") and doc.get("return_against"))
	if row.charge_type == "On Net Total":
		clear_calculated(row)
		# A return repeats the base of its invoice, which can be from before this calculation.
		if is_return:
			return
		services = get_services(doc)
		if not row.rate or not services or len(services) == len(doc.items):
			return
		rate = row.rate
	elif row.get(RATE_FIELD) and not was_typed(doc, row, is_return):
		rate = row.get(RATE_FIELD)
	else:
		# From now on, the amount is the one of the user.
		clear_calculated(row)
		return
	if is_return:
		repeat_services(doc)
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
		row.update({"charge_type": "On Net Total", "rate": rate})
		clear_calculated(row)
		return
	base = sum(flt(item.net_amount) for item in services)
	amount = flt(base * rate / 100, row.precision("tax_amount"))
	row.update({"charge_type": "Actual", "rate": 0, "tax_amount": amount})
	row.update({RATE_FIELD: rate, AMOUNT_FIELD: amount})


def clear_calculated(row) -> None:
	row.update({RATE_FIELD: 0, AMOUNT_FIELD: 0})


def was_typed(doc, row, is_return: bool) -> bool:
	calculated = flt(row.get(AMOUNT_FIELD))
	if is_return and doc.is_new():
		# ERPNext changes only the sign of the amount of the row that it copies.
		calculated = -calculated
	return bool(flt(flt(row.tax_amount) - calculated, 6))


def repeat_services(doc) -> None:
	"""The items of a return are services as in the invoice, whatever has changed in their Item since then."""
	items = {
		row.name: row
		for row in frappe.get_all(
			"Purchase Invoice Item", {"parent": doc.return_against}, ["name", *SERVICE_FIELDS]
		)
	}
	for item in doc.items:
		if original := items.get(item.get("purchase_invoice_item")):
			item.update({field: original[field] for field in SERVICE_FIELDS})


def get_services(doc) -> list:
	"""Items with a national code or with federal withholdings."""
	return [item for item in doc.items if any(item.get(field) for field in SERVICE_FIELDS)]


def get_tax_row(doc):
	"""The row that takes the ISS out of the total, when there is only one."""
	account = (
		get_key_accounts(doc.company)[KEY]
		if has_chart(doc.company)
		else get_account(doc.company, ERPNEXT_KEYS[KEY])
	)
	rows = [row for row in doc.taxes if account and row.account_head == account]
	# ERPNext refuses an amount included in the price.
	if (
		len(rows) != 1
		or rows[0].charge_type not in ("On Net Total", "Actual")
		or rows[0].get("included_in_print_rate")
	):
		return None
	return rows[0] if rows[0].add_deduct_tax == "Deduct" else None
