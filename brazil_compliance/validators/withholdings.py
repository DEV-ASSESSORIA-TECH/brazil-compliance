"""Federal withholdings of invoices of services: IRRF, PIS, COFINS, CSLL and INSS.

The rules are in `core/taxes/withholdings.py`. In sales the customer withholds and in purchases the
company does. The rows of the native template take the taxes out of the total; only their rates are set here.
"""

from dataclasses import asdict

import frappe
from frappe import _
from frappe.utils import flt, getdate

from brazil_compliance.core.taxes.simples import ANNEX_IV, situation_from_crt
from brazil_compliance.core.taxes.withholdings import (
	Party,
	Problem,
	Withholdings,
	apply_minimum,
	calculate_amounts,
	get_problem,
	get_rates,
)
from brazil_compliance.validators.customer import get_customer_address
from brazil_compliance.validators.iss import compare_accounts, get_final_date, load_taxes_template

SALES = "Sales Invoice"
TAXES = ("irrf", "pis", "cofins", "csll", "inss")
# All but the INSS, which does not depend on the type of the service.
INCOME_TAXES = ("irrf", "pis", "cofins", "csll")
# Check of the invoice -> taxes that are not withheld.
WAIVERS = {
	"br_irrf_waived": ("irrf",),
	"br_social_contributions_waived": ("pis", "cofins", "csll"),
	"br_inss_waived": ("inss",),
}
# Company field with the account of the tax row -> taxes that the row has.
SALES_ACCOUNTS = {f"br_{tax}_recoverable_account": (tax,) for tax in TAXES}
PURCHASE_ACCOUNTS = {
	"br_irrf_payable_account": ("irrf",),
	"br_social_contributions_payable_account": ("pis", "cofins", "csll"),
	"br_inss_payable_account": ("inss",),
}
TAX_ACCOUNTS = (*SALES_ACCOUNTS, *PURCHASE_ACCOUNTS)
RATES = {tax: f"br_{tax}_withheld_rate" for tax in TAXES}
AMOUNTS = {tax: f"br_{tax}_withheld_amount" for tax in TAXES}
ROW_FIELDS = ("br_withholding_type", "br_has_inss_withholding")
FIELDS = (
	*WAIVERS,
	"br_inss_deductions",
	"br_withholding_base",
	"br_inss_base",
	*RATES.values(),
	*AMOUNTS.values(),
)


def set_tax_rates(doc, method=None):
	"""`before_validate` hook for Sales and Purchase Invoice: put the rates in the tax rows that came from
	the template, before ERPNext calculates the total. Never creates a row; `compare_with_taxes` warns."""
	company = frappe.get_cached_doc("Company", doc.company) if doc.get("company") else None
	if not company or is_return(doc) or not any(company.get(field) for field in get_accounts(doc)):
		return
	if not get_company(doc):
		clear_previous_rates(doc, company, TAXES)
		return
	# The minimum depends on the amounts, which ERPNext calculates in `validate`, in the same way.
	doc.set_missing_values(for_validate=True)
	load_taxes_template(doc)
	doc.calculate_taxes_and_totals()
	rates, unknown = calculate_rates(doc, company, getdate(get_final_date(doc)))
	clear_previous_rates(doc, company, unknown)
	amounts = asdict(calculate_amounts(rates, *get_bases(doc)))
	total = sum(flt(row.base_net_amount) for row in doc.items)
	for account_field, taxes in get_accounts(doc).items():
		row = get_tax_row(doc, company.get(account_field))
		# What is not known keeps the typed rate.
		if not row or set(taxes) & set(unknown):
			continue
		amount = sum(amounts[tax] for tax in taxes)
		# The rate of the row applies to all the items, also to the ones without withholding.
		rate = flt(amount / total * 100, 9) if total else 0
		row.rate = -rate if doc.doctype == SALES else rate


def clear_previous_rates(doc, company, taxes: tuple[str, ...]) -> None:
	"""Remove the rates calculated before the invoice changed. A typed rate is kept."""
	before = doc.get_doc_before_save()
	if not before:
		return
	for account_field, row_taxes in get_accounts(doc).items():
		account = company.get(account_field)
		row, previous = get_tax_row(doc, account), get_tax_row(before, account)
		calculated = any(before.get(RATES[tax]) for tax in row_taxes)
		if row and previous and calculated and set(row_taxes) <= set(taxes):
			if flt(row.rate - previous.rate, 6) == 0:
				row.rate = 0


def validate_withholdings(doc, method=None):
	"""`validate` hook for Sales and Purchase Invoice of companies in Brazil."""
	if is_return(doc):
		repeat_returned_invoice(doc)
		return
	company = get_company(doc)
	if not company:
		for field in FIELDS:
			doc.set(field, None)
		return

	set_inss_deductions(doc)
	rates, unknown = calculate_rates(doc, company, getdate(doc.posting_date))
	warnings = []
	if len(get_types(doc)) > 1:
		warnings.append(
			_(
				"The invoice has services with different types of federal withholding. Use an invoice for each one: the IRRF, the PIS, the COFINS and the CSLL were not calculated."
			)
		)
	elif unknown:
		warnings.append(
			_(
				"The IRRF, the PIS, the COFINS and the CSLL were not calculated: public bodies withhold by their own table. Type the rates in the taxes of the invoice."
			)
		)
	set_values(doc, rates, *get_bases(doc))
	if rates != Withholdings():
		warn_missing_option(doc, warnings)
	compare_with_taxes(doc, company, unknown, warnings)
	if warnings:
		frappe.msgprint(
			warnings if len(warnings) > 1 else warnings[0],
			title=_("Check the Federal Withholdings"),
			indicator="orange",
			as_list=len(warnings) > 1,
		)


def get_company(doc):
	"""The Company, when it is in Brazil and the invoice has a service with withholdings."""
	if doc.get("is_opening") == "Yes" or not any(row.get(field) for row in doc.items for field in ROW_FIELDS):
		return None
	company = frappe.get_cached_doc("Company", doc.company)
	return company if company.country == "Brazil" and situation_from_crt(company.get("br_crt")) else None


def is_return(doc) -> bool:
	return bool(doc.get("is_return") and doc.get("return_against"))


def get_accounts(doc) -> dict[str, tuple[str, ...]]:
	return SALES_ACCOUNTS if doc.doctype == SALES else PURCHASE_ACCOUNTS


def get_types(doc) -> list[str]:
	return list(dict.fromkeys(row.br_withholding_type for row in doc.items if row.get("br_withholding_type")))


def calculate_rates(doc, company, day) -> tuple[Withholdings, tuple[str, ...]]:
	"""Rates to withhold, already without the waived ones and the ones below the minimum, and the taxes
	that are not known."""
	types = get_types(doc)
	service_type = types[0] if len(types) == 1 else None
	own = Party(simples_option=situation_from_crt(company.br_crt).option)
	other = get_customer(doc) if doc.doctype == SALES else get_supplier(doc)
	provider, payer = (own, other) if doc.doctype == SALES else (other, own)
	inss_annexes = {row.get("br_simples_annex") for row in doc.items if row.get("br_has_inss_withholding")}
	rates = get_rates(
		service_type,
		provider,
		payer,
		invoice_date=day,
		payment_date=get_payment_date(doc, day),
		has_inss=bool(inss_annexes),
		annex=ANNEX_IV if inss_annexes == {ANNEX_IV} else None,
	)
	waived = {tax: 0 for field, taxes in WAIVERS.items() if doc.get(field) for tax in taxes}
	rates = Withholdings(**{**asdict(rates), **waived})
	unknown = ()
	problem = get_problem(service_type, provider, payer)
	if problem == Problem.PUBLIC_ADMINISTRATION or len(types) > 1:
		unknown = tuple(tax for tax in INCOME_TAXES if tax not in waived)
	return apply_minimum(rates, *get_bases(doc)), unknown


def get_customer(doc) -> Party:
	if not doc.get("customer"):
		return Party()
	customer = frappe.get_cached_doc("Customer", doc.customer)
	if doc.get("customer_address"):
		country = frappe.db.get_value("Address", doc.customer_address, "country")
	else:
		country = (get_customer_address(customer) or {}).get("country")
	return Party(
		simples_option=customer.get("br_simples_nacional_option"),
		# Without an address, the customer is in the country of the company.
		is_brazilian_company=customer.customer_type != "Individual" and country in (None, "", "Brazil"),
		is_public_administration=bool(customer.get("br_public_administration")),
	)


def get_supplier(doc) -> Party:
	if not doc.get("supplier"):
		return Party()
	supplier = frappe.get_cached_doc("Supplier", doc.supplier)
	return Party(
		simples_option=supplier.get("br_simples_nacional_option"),
		is_brazilian_company=supplier.supplier_type != "Individual"
		and supplier.country in (None, "", "Brazil"),
	)


def get_payment_date(doc, day):
	"""The last due date: the PIS, the COFINS and the CSLL are withheld in the payment."""
	dates = [getdate(row.due_date) for row in doc.get("payment_schedule") or [] if row.due_date]
	if doc.get("due_date"):
		dates.append(getdate(doc.due_date))
	return max([day, *dates])


def get_bases(doc) -> tuple[float, float]:
	"""Price of the services, in the company currency: the base of the INSS does not have the deductions."""
	base = sum(flt(row.base_net_amount) for row in doc.items if row.get("br_withholding_type"))
	return base, max(get_inss_services(doc) - flt(doc.get("br_inss_deductions")), 0)


def get_inss_services(doc) -> float:
	return sum(flt(row.base_net_amount) for row in doc.items if row.get("br_has_inss_withholding"))


def set_inss_deductions(doc) -> None:
	services = flt(get_inss_services(doc), doc.precision("br_inss_deductions"))
	if not services:
		doc.br_inss_deductions = 0
	if not 0 <= flt(doc.br_inss_deductions) <= services:
		frappe.throw(
			_("The deductions of the INSS base must be between zero and the price of the services"),
			title=_("Invalid INSS Deductions"),
		)


def set_values(doc, rates: Withholdings, base: float, inss_base: float) -> None:
	doc.br_withholding_base = flt(base, doc.precision("br_withholding_base"))
	doc.br_inss_base = flt(inss_base, doc.precision("br_inss_base"))
	amounts = calculate_amounts(rates, doc.br_withholding_base, doc.br_inss_base)
	for tax in TAXES:
		doc.set(RATES[tax], getattr(rates, tax))
		doc.set(AMOUNTS[tax], flt(getattr(amounts, tax), doc.precision(AMOUNTS[tax])))


def repeat_returned_invoice(doc) -> None:
	"""A return reverses the withholdings of its invoice, in proportion to the returned items."""
	fields = (*WAIVERS, *RATES.values(), "br_inss_base", "br_inss_deductions")
	invoice = frappe.db.get_value(doc.doctype, doc.return_against, fields, as_dict=True) or frappe._dict()
	doc.update({field: invoice.get(field) for field in (*WAIVERS, *RATES.values())})
	item_doctype = f"{doc.doctype} Item"
	items = {
		row.name: row
		for row in frappe.get_all(item_doctype, {"parent": doc.return_against}, ["name", *ROW_FIELDS])
	}
	link = "sales_invoice_item" if doc.doctype == SALES else "purchase_invoice_item"
	for row in doc.items:
		if returned := items.get(row.get(link)):
			row.update({field: returned[field] for field in ROW_FIELDS})

	services = flt(invoice.br_inss_base) + flt(invoice.br_inss_deductions)
	returned_services = get_inss_services(doc)
	doc.br_inss_deductions = flt(
		returned_services * flt(invoice.br_inss_deductions) / services if services else 0,
		doc.precision("br_inss_deductions"),
	)
	base = sum(flt(row.base_net_amount) for row in doc.items if row.get("br_withholding_type"))
	rates = Withholdings(**{tax: flt(doc.get(field)) for tax, field in RATES.items()})
	set_values(doc, rates, base, returned_services - doc.br_inss_deductions)


def warn_missing_option(doc, warnings: list[str]) -> None:
	"""The option of the other party decides what is withheld."""
	doctype = "Customer" if doc.doctype == SALES else "Supplier"
	party = doc.get(doctype.lower())
	if not party or frappe.get_cached_value(doctype, party, "br_simples_nacional_option"):
		return
	if doctype == "Customer" and frappe.get_cached_value(doctype, party, "br_public_administration"):
		return
	warnings.append(
		_("Fill in the Simples Nacional Option of {0}: without it, {0} is treated as not opted.").format(
			frappe.bold(party)
		)
	)


def get_tax_row(doc, account: str | None):
	"""The row that takes the tax out of the total, when there is only one."""
	rows = [tax for tax in doc.taxes if account and tax.account_head == account]
	if len(rows) != 1 or rows[0].charge_type != "On Net Total":
		return None
	return rows[0] if doc.doctype == SALES or rows[0].add_deduct_tax == "Deduct" else None


def compare_with_taxes(doc, company, unknown: tuple[str, ...], warnings: list[str]) -> None:
	"""Warn when the taxes in the accounts of the Company differ from the withholdings."""
	sign = -1 if doc.doctype == SALES else 1
	expected = {
		account_field: sign * sum(flt(doc.get(AMOUNTS[tax])) for tax in taxes)
		for account_field, taxes in get_accounts(doc).items()
		if not set(taxes) & set(unknown)
	}
	message = _(
		"Account {0} has {1} in the taxes, but the withholdings of this invoice require {2}. Check the taxes template."
	)
	compare_accounts(doc, company, expected, message, warnings)
