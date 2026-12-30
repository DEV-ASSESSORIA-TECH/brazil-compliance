"""Tax rows of a sales invoice whose services go in more than one NFS-e.

A row of ERPNext has one rate over the whole invoice, and each service has its own: the rows of the ISS, the
IBS and the CBS receive their amounts. Never creates a row."""

import frappe
from frappe.utils import flt

from brazil_compliance.core.taxes.simples import situation_from_crt
from brazil_compliance.validators import ibs_cbs, iss
from brazil_compliance.validators.invoice import get_final_date, get_services, load_taxes_template
from brazil_compliance.validators.invoice_services import (
	TABLE,
	ServiceInvoice,
	get_parts,
	get_returned_parts,
	is_divided,
)

ACCOUNTS = ("br_iss_expense_account", "br_iss_payable_account", *ibs_cbs.TAX_ACCOUNTS)
# A discount in percentage depends on the taxes, which depend on it: each attempt is much closer.
MAX_ATTEMPTS = 10
CHARGE_TYPES = ("On Net Total", "On Previous Row Total", "Actual")


def set_tax_rows(doc, method=None):
	"""`before_validate` hook for Sales Invoice, before ERPNext calculates the total."""
	company = get_company(doc)
	if not company:
		return
	is_return = bool(doc.get("is_return") and doc.get("return_against"))
	parts = get_returned_parts(doc) if is_return else get_parts(doc)
	if not is_divided(parts):
		return
	# The amounts of the items, which ERPNext calculates in `validate`, in the same way.
	doc.set_missing_values(for_validate=True)
	load_taxes_template(doc)
	doc.calculate_taxes_and_totals()
	if is_return:
		set_return_rows(doc, company)
		return
	for _attempt in range(MAX_ATTEMPTS):
		amounts = [item.base_net_amount for item in doc.items]
		set_calculated_rows(doc, company, get_parts(doc))
		# A discount on the grand total is shared in another way when the rows have amounts, not rates.
		doc.calculate_taxes_and_totals()
		if amounts == [item.base_net_amount for item in doc.items]:
			break


def set_calculated_rows(doc, company, parts: list) -> None:
	for part in parts:
		part.posting_date = get_final_date(doc)
	iss.calculate_iss(doc, company, parts)
	expected = iss.get_expected_taxes(company, parts) or {}
	warnings = ibs_cbs.calculate_ibs_cbs(doc, company, parts)
	if not warnings and situation_from_crt(company.get("br_crt")):
		expected.update(ibs_cbs.get_expected_taxes(parts))
	before = doc.get_doc_before_save()
	for account, amount in get_amounts_by_account(company, expected).items():
		if row := get_tax_row(doc, account):
			set_amount(doc, row, amount)
			# A return finds the row by it, even when the Company has other accounts by then.
			row.br_company_accounts = ",".join(field for field in ACCOUNTS if company.get(field) == account)
	# What is no longer known does not keep the amount calculated before. A typed one is kept.
	for account in get_accounts(company, set(ACCOUNTS) - set(expected)):
		if has_calculated_amount(doc, before, account):
			get_tax_row(doc, account).tax_amount = 0


def set_return_rows(doc, company) -> None:
	"""ERPNext copies the rows of the invoice, with the whole amount: the return has only its items."""
	iss.repeat_returned_invoice(doc)
	ibs_cbs.repeat_returned_invoice(doc)
	invoice = frappe.get_doc("Sales Invoice", doc.return_against)
	accounts = get_invoice_accounts(company, invoice)
	returned = get_possible_amounts(accounts, get_returned_parts(doc))
	original = get_possible_amounts(accounts, get_saved_parts(invoice))
	for account in get_accounts(accounts, ACCOUNTS):
		row = get_tax_row(doc, account)
		# An amount that is not the calculated one was typed in the invoice.
		position = find_calculated(invoice, account, original)
		if row and row.charge_type == "Actual" and position is not None:
			set_amount(doc, row, returned[position][account])


def restore_tax_rows(doc, method=None):
	"""`before_validate` hook for Sales Invoice, before the ones that put the rates in the rows: an invoice that
	had several services and now has one uses the rows of the template again."""
	before = doc.get_doc_before_save()
	if not before or len(before.get(TABLE) or []) < 2 or doc.get("is_return"):
		return
	company = frappe.get_cached_doc("Company", doc.company)
	if get_company(doc) and is_divided(get_parts(doc)):
		return
	template = {}
	if doc.get("taxes_and_charges"):
		rows = frappe.get_cached_doc("Sales Taxes and Charges Template", doc.taxes_and_charges).taxes
		template = {row.account_head: row for row in rows}
	for account in get_accounts(company, ACCOUNTS):
		if has_calculated_amount(doc, before, account):
			source = template.get(account) or frappe._dict(charge_type="On Net Total")
			values = {"charge_type": source.charge_type, "rate": flt(source.rate), "row_id": source.row_id}
			get_tax_row(doc, account).update({**values, "tax_amount": 0, "br_company_accounts": None})


def get_company(doc):
	"""The Company, when it is in Brazil and the invoice has services."""
	if doc.get("is_opening") == "Yes" or not doc.get("company"):
		return None
	company = frappe.get_cached_doc("Company", doc.company)
	return company if company.country == "Brazil" and get_services(doc) else None


def get_invoice_accounts(company, invoice) -> dict[str, str | None]:
	"""Accounts of the Company, by field, as they were when the invoice was calculated."""
	accounts = {field: company.get(field) for field in ACCOUNTS}
	for row in invoice.taxes:
		for field in (row.get("br_company_accounts") or "").split(","):
			if field in accounts:
				accounts[field] = row.account_head
	return accounts


def get_accounts(company, fields) -> set[str]:
	return {company.get(field) for field in fields if company.get(field)}


def get_amounts_by_account(company, expected: dict[str, float]) -> dict[str, float]:
	"""Taxes that share an account share the row."""
	amounts = {}
	for field, amount in expected.items():
		if account := company.get(field):
			amounts[account] = amounts.get(account, 0) + amount
	return amounts


def get_tax_row(doc, account: str):
	"""The row of the account, when there is only one. ERPNext refuses an amount included in the price."""
	rows = [tax for tax in doc.taxes if tax.account_head == account]
	if len(rows) != 1 or rows[0].charge_type not in CHARGE_TYPES or rows[0].get("included_in_print_rate"):
		return None
	return rows[0]


def set_amount(doc, row, amount: float) -> None:
	amount = to_invoice_currency(doc, row, amount)
	row.update({"charge_type": "Actual", "rate": 0, "row_id": None, "tax_amount": amount})


def has_calculated_amount(doc, before, account: str) -> bool:
	"""Whether the row still has the amount of the last version, when that one had several services."""
	if not before or len(before.get(TABLE) or []) < 2:
		return False
	row, previous = get_tax_row(doc, account), get_tax_row(before, account)
	if not row or not previous or row.charge_type != "Actual":
		return False
	if flt(flt(row.tax_amount) - flt(previous.tax_amount), 6):
		return False
	company = frappe.get_cached_doc("Company", before.company)
	possible = get_possible_amounts(company, get_saved_parts(before))
	return find_calculated(before, account, possible) is not None


def get_saved_parts(invoice) -> list:
	return [ServiceInvoice(invoice, row, []) for row in invoice.get(TABLE)]


def get_possible_amounts(company, parts: list) -> list[dict[str, float]]:
	"""Amounts of the parts by account, with the ISS out of the DAS and in it: the Company may have another
	regime now than when the invoice was calculated."""
	return [
		get_amounts_by_account(
			company, {**iss.get_account_totals(parts, in_simples), **ibs_cbs.get_expected_taxes(parts)}
		)
		for in_simples in (False, True)
	]


def find_calculated(invoice, account: str, possible: list[dict[str, float]]) -> int | None:
	"""Position of the amounts that explain the row of a saved invoice. None when it was typed."""
	row = get_tax_row(invoice, account)
	if not row or row.charge_type != "Actual":
		return None
	for position, amounts in enumerate(possible):
		if flt(flt(row.tax_amount) - to_invoice_currency(invoice, row, amounts[account]), 6) == 0:
			return position
	return None


def to_invoice_currency(doc, row, amount: float) -> float:
	return flt(amount / (flt(doc.conversion_rate) or 1), row.precision("tax_amount"))
