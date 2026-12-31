"""What the taxes of the invoices have in common: services, date, rows of the template and warnings."""

import frappe
from frappe.utils import flt, fmt_money, nowdate

# Differences up to this value come from rounding each item.
TOLERANCE = 0.05
# A discount on the grand total depends on the taxes, which depend on it: each attempt is much closer.
MAX_ATTEMPTS = 10


def get_services(doc) -> list[str]:
	"""National codes of the items, without repetition."""
	return list(dict.fromkeys(row.br_national_service for row in doc.items if row.get("br_national_service")))


def get_final_date(doc):
	"""Date of the invoice after ERPNext replaces the one that the user did not set."""
	kept = doc.get("set_posting_time") or frappe.flags.in_import or doc.flags.from_restore
	return doc.posting_date if kept and doc.posting_date else nowdate()


def load_taxes_template(doc) -> None:
	"""ERPNext can add the rows of the template during `validate`, right before the totals: add them now, in
	the same way. The setting excludes the one that adds rows from the items."""
	if doc.get("taxes") or not doc.get("taxes_and_charges"):
		return
	if frappe.get_single_value("Accounts Settings", "add_taxes_from_taxes_and_charges_template"):
		doc.set_taxes_and_charges()


def repeat_until_stable(doc, update) -> None:
	"""Repeat `update`, which changes the tax rows, until the discount shared over the items stops changing."""
	for _attempt in range(MAX_ATTEMPTS):
		amounts = [item.base_net_amount for item in doc.items]
		update()
		doc.calculate_taxes_and_totals()
		if amounts == [item.base_net_amount for item in doc.items]:
			break


def round_amount(value: float, precision: int | None) -> float:
	"""The amount of a return is the one of its invoice with the opposite sign: some rounding methods of
	Frappe round half cents to different sides."""
	return flt(abs(value), precision) * (-1 if value < 0 else 1)


def compare_accounts(doc, company, expected: dict[str, float], message: str, warnings: list[str]) -> None:
	"""Warn with `message` about each account of the Company whose taxes differ from the expected amount."""
	for field, value in expected.items():
		account = company.get(field)
		if not account:
			continue
		charged = sum(
			flt(tax.base_tax_amount_after_discount_amount) for tax in doc.taxes if tax.account_head == account
		)
		if abs(charged - value) > TOLERANCE:
			currency = company.default_currency
			warnings.append(
				message.format(
					frappe.bold(account),
					fmt_money(charged, currency=currency),
					fmt_money(value, currency=currency),
				)
			)


def show_warnings(warnings: list[str], title: str) -> None:
	if warnings:
		frappe.msgprint(
			warnings if len(warnings) > 1 else warnings[0],
			title=title,
			indicator="orange",
			as_list=len(warnings) > 1,
		)
