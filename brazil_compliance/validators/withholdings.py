"""Federal withholdings of invoices of services: IRRF, PIS, COFINS, CSLL and INSS.

The rules are in `core/taxes/withholdings.py`. In sales the customer withholds and in purchases the
company does. The rows of the native template take the taxes out of the total: they are added here when the
invoice has none, and their values are set.
"""

from dataclasses import asdict

import frappe
from frappe import _
from frappe.utils import flt, getdate

from brazil_compliance.core.taxes.simples import ANNEX_IV, ME_EPP, situation_from_crt
from brazil_compliance.core.taxes.withholdings import (
	Party,
	Problem,
	Withholdings,
	apply_minimum,
	calculate_amounts,
	get_problem,
	get_rates,
)
from brazil_compliance.setup.company import (
	PURCHASE_TEMPLATE,
	PURCHASE_WITHHOLDINGS,
	SALES_ISS,
	SALES_TEMPLATE,
	SALES_WITHHELD_ISS,
	SALES_WITHHOLDINGS,
	SALES_WITHHOLDINGS_AND_ISS,
)
from brazil_compliance.validators import iss, service_taxes
from brazil_compliance.validators.customer import get_customer_address
from brazil_compliance.validators.invoice import (
	compare_accounts,
	get_final_date,
	get_services,
	load_taxes_template,
	show_warnings,
)
from brazil_compliance.validators.invoice_services import get_parts, is_divided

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
SERVICE_FIELDS = ("br_withholding_type", "br_has_inss_withholding")
ROW_FIELDS = (*SERVICE_FIELDS, "br_simples_annex")
FIELDS = (
	*WAIVERS,
	"br_inss_deductions",
	"br_withholding_base",
	"br_inss_base",
	*RATES.values(),
	*AMOUNTS.values(),
)


def add_tax_rows(doc, method=None):
	"""`before_validate` hook for Sales and Purchase Invoice, before the ones that set the rates: an invoice with
	something to withhold, the ISS of a sale included, and no tax rows receives the ones of its template or,
	without one, of the template of its case. A tax that is not withheld has its own check."""
	# The total of a draft does not change while it is submitted; the comparisons with the taxes warn.
	if doc.get("taxes") or doc.docstatus != 0 or is_return(doc) or doc.flags.dont_auto_add_taxes:
		return
	company = get_company(doc)
	has_withholdings = bool(company and get_accounts(doc, company))
	iss_company = get_company_with_withheld_iss(doc)
	if not has_withholdings and not iss_company:
		return
	doc.set_missing_values(for_validate=True)
	doc.calculate_taxes_and_totals()
	if has_withholdings:
		rates, _unknown = calculate_rates(doc, company, getdate(get_final_date(doc)))
		has_withholdings = rates != Withholdings()
	if doc.get("taxes") or not (has_withholdings or iss_company):
		return
	company = company or iss_company
	# A template that was added here before is not a choice of the user.
	chosen = doc.get("taxes_and_charges")
	if chosen and chosen == doc.get("br_added_taxes_template"):
		chosen = None
	doc.taxes_and_charges = chosen or get_template(doc, company, has_withholdings)
	if doc.doctype == SALES:
		doc.br_added_taxes_template = None if chosen else doc.taxes_and_charges
	doc.append_taxes_from_master()
	if not doc.taxes:
		return
	if not chosen and doc.doctype == SALES:
		# `set_added_iss_rows` puts the rate, after the hooks that find it.
		doc.flags.br_added_tax_rows = True
		if in_das(doc, company):
			for row in get_iss_rows(doc, company).values():
				row.rate = 0
	frappe.msgprint(
		_("Taxes added from the template {0}").format(frappe.bold(doc.taxes_and_charges)),
		alert=True,
		indicator="blue",
	)


def get_company_with_withheld_iss(doc):
	"""The Company of a Sales Invoice in which the customer withholds the ISS of a service."""
	if doc.doctype != SALES or doc.get("is_opening") == "Yes" or not get_services(doc):
		return None
	company = frappe.get_cached_doc("Company", doc.company)
	if company.country != "Brazil" or not situation_from_crt(company.get("br_crt")):
		return None
	if not company.get("br_iss_expense_account"):
		return None
	return company if any(part.get("br_iss_withheld") for part in get_parts(doc)) else None


def set_added_iss_rows(doc, method=None):
	"""`before_validate` hook for Sales Invoice: the ISS rows of a template added by `add_tax_rows` follow the
	ISS of the draft in every save, until the user changes them. With several services,
	`service_taxes.set_tax_rows` puts their amounts."""
	is_new = doc.flags.pop("br_added_tax_rows", False)
	template = doc.get("br_added_taxes_template")
	if not template or template != doc.get("taxes_and_charges") or doc.docstatus != 0 or is_return(doc):
		return
	company = service_taxes.get_company(doc)
	if not company or not situation_from_crt(company.get("br_crt")):
		return
	parts = get_parts(doc)
	if is_divided(parts):
		return
	rows = {
		sign: row
		for sign, row in get_iss_rows(doc, company).items()
		if is_new or is_automatic(doc, company, sign, row)
	}
	if not rows:
		return
	if in_das(doc, company):
		for row in rows.values():
			set_rate(row, 0)
		return
	# ERPNext puts this date in `validate`, and the rate depends on it.
	doc.posting_date = get_final_date(doc)
	doc.set_missing_values(for_validate=True)
	only_services = all(item.get("br_national_service") for item in doc.items)
	for _attempt in range(service_taxes.MAX_ATTEMPTS):
		doc.calculate_taxes_and_totals()
		amounts = [item.base_net_amount for item in doc.items]
		iss.calculate_iss(doc, company, parts)
		if doc.flags.br_iss_is_unknown:
			return
		for sign, row in rows.items():
			if only_services:
				set_rate(row, sign * flt(doc.br_iss_rate))
			else:
				# A rate would be over the other items too.
				service_taxes.set_amount(doc, row, sign * doc.br_iss_amount)
		# A discount on the grand total depends on the rows, which depend on it.
		doc.calculate_taxes_and_totals()
		if amounts == [item.base_net_amount for item in doc.items]:
			break


def in_das(doc, company) -> bool:
	"""Whether the ISS of the invoice is paid in the DAS, and not in its tax rows."""
	return not doc.get("br_iss_withheld") and situation_from_crt(company.br_crt).iss_in_simples


def get_iss_rows(doc, company) -> dict:
	"""Rows of the ISS by the sign of their amount."""
	return {
		sign: row
		for field, sign in (("br_iss_expense_account", -1), ("br_iss_payable_account", 1))
		if company.get(field) and (row := service_taxes.get_tax_row(doc, company.get(field)))
	}


def set_rate(row, rate: float) -> None:
	row.update({"charge_type": "On Net Total", "rate": rate, "row_id": None})


def is_automatic(doc, company, sign: int, row) -> bool:
	"""Whether the row still has what the template or the last save put in it."""
	before = doc.get_doc_before_save()
	previous = before and get_iss_rows(before, company).get(sign)
	if not previous:
		return False
	from_template = row.charge_type == "On Net Total" and flt(row.rate) == flt(
		frappe.db.get_value(
			"Sales Taxes and Charges",
			{
				"parent": doc.taxes_and_charges,
				"parenttype": SALES_TEMPLATE,
				"account_head": row.account_head,
			},
			"rate",
		)
	)
	if len(before.get("br_services") or []) > 1:
		# `service_taxes.restore_tax_rows` put the row of the template back.
		return from_template
	if row.charge_type != previous.charge_type:
		return False
	if row.charge_type == "Actual":
		calculated = service_taxes.to_invoice_currency(before, previous, sign * flt(before.br_iss_amount))
		return flt(row.tax_amount - previous.tax_amount, 6) == flt(previous.tax_amount - calculated, 6) == 0
	if flt(row.rate - previous.rate, 6):
		return False
	# Without a known rate, the row keeps the one of the template.
	return not flt(previous.rate - sign * flt(before.br_iss_rate), 6) or (
		not before.br_iss_rate and from_template
	)


def get_template(doc, company, has_withholdings: bool) -> str | None:
	"""Template that `setup.company` creates in a new company for the taxes that this invoice withholds."""
	doctype, title = PURCHASE_TEMPLATE, PURCHASE_WITHHOLDINGS
	if doc.doctype == SALES:
		doctype = SALES_TEMPLATE
		in_simples = situation_from_crt(company.br_crt).iss_in_simples
		# Each NFS-e of the invoice can have its own withholding.
		to_pay = not in_simples and any(not part.get("br_iss_withheld") for part in get_parts(doc) or [doc])
		if has_withholdings:
			title = SALES_WITHHOLDINGS if to_pay else SALES_WITHHOLDINGS_AND_ISS
		else:
			title = SALES_ISS if to_pay else SALES_WITHHELD_ISS
	return frappe.db.get_value(doctype, {"company": doc.company, "title": title, "disabled": 0})


def set_tax_rates(doc, method=None):
	"""`before_validate` hook for Sales and Purchase Invoice: put the withholdings in the tax rows that came
	from the template, before ERPNext calculates the total. Never creates a row; `compare_with_taxes` warns."""
	company = frappe.get_cached_doc("Company", doc.company) if doc.get("company") else None
	if not company or not get_accounts(doc, company):
		return
	if is_return(doc):
		set_return_rows(doc, company)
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
	set_tax_rows(doc, company, rates, *get_bases(doc, company), unknown)


def set_return_rows(doc, company) -> None:
	"""ERPNext copies the rows of the invoice, with the whole amount in the ones without a rate."""
	calculated = frappe.db.get_value(doc.doctype, doc.return_against, list(RATES.values()))
	if not any(calculated or ()):
		return
	doc.set_missing_values(for_validate=True)
	doc.calculate_taxes_and_totals()
	repeat_returned_invoice(doc)
	bases = doc.br_withholding_base, doc.br_inss_base
	set_tax_rows(doc, company, get_saved_rates(doc), *bases, get_typed_taxes(doc, company))


def set_tax_rows(doc, company, rates, base: float, inss_base: float, unknown: tuple[str, ...]) -> None:
	"""A rate when ERPNext gets the same amount from it, otherwise the amount."""
	amounts = get_amounts(doc, rates, base, inss_base)
	total = sum(flt(row.base_net_amount) for row in doc.items)
	sign = -1 if doc.doctype == SALES else 1
	for account_field, taxes in get_accounts(doc, company).items():
		row = get_tax_row(doc, company.get(account_field))
		# What is not known keeps what was typed.
		if not row or set(taxes) & set(unknown):
			continue
		withheld = [tax for tax in taxes if getattr(rates, tax)]
		rate = flt(sum(getattr(rates, tax) for tax in withheld), 4)
		amount = flt(sum(getattr(amounts, tax) for tax in withheld), doc.precision(AMOUNTS[taxes[0]]))
		is_whole = all(abs((inss_base if tax == "inss" else base) - total) < 0.005 for tax in withheld)
		# Each tax is rounded, so the rate of their sum can be a cent away from the sum of the amounts.
		if is_whole and flt(total * rate / 100, doc.precision(AMOUNTS[taxes[0]])) == amount:
			row.update({"charge_type": "On Net Total", "rate": sign * rate})
			continue
		amount = flt(sign * amount / (flt(doc.conversion_rate) or 1), row.precision("tax_amount"))
		row.update({"charge_type": "Actual", "rate": 0, "tax_amount": amount})


def clear_previous_rates(doc, company, taxes: tuple[str, ...]) -> None:
	"""Remove the rates calculated before the invoice changed. A typed rate is kept."""
	before = doc.get_doc_before_save()
	if not before:
		return
	for account_field, row_taxes in get_accounts(doc, company).items():
		account = company.get(account_field)
		row, previous = get_tax_row(doc, account), get_tax_row(before, account)
		calculated = any(before.get(RATES[tax]) for tax in row_taxes)
		if row and previous and calculated and set(row_taxes) <= set(taxes):
			field = "tax_amount" if row.charge_type == "Actual" else "rate"
			if (
				row.charge_type == previous.charge_type
				and flt(flt(row.get(field)) - flt(previous.get(field)), 6) == 0
			):
				row.update({"charge_type": "On Net Total", "rate": 0})


def validate_withholdings(doc, method=None):
	"""`validate` hook for Sales and Purchase Invoice of companies in Brazil."""
	if is_return(doc):
		validate_return(doc)
		return
	company = get_company(doc)
	if not company:
		for field in FIELDS:
			doc.set(field, None)
		return

	set_inss_deductions(doc, company)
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
				"The IRRF, the PIS, the COFINS and the CSLL were not calculated: public bodies withhold by their own table. Type the rates in the taxes of the invoice, with a minus sign."
			)
		)
	set_values(doc, rates, *get_bases(doc, company))
	if rates != Withholdings():
		warn_missing_option(doc, warnings)
	compare_with_taxes(doc, company, unknown, warnings)
	show_warnings(warnings, _("Check the Federal Withholdings"))


def validate_return(doc) -> None:
	"""The accounts of the Company can have changed after the invoice, whose rows the return copies."""
	repeat_returned_invoice(doc)
	if not any(doc.get(field) for field in RATES.values()):
		return
	company = frappe.get_cached_doc("Company", doc.company)
	warnings = []
	compare_with_taxes(doc, company, get_typed_taxes(doc, company), warnings)
	show_warnings(warnings, _("Check the Federal Withholdings"))


def get_company(doc):
	"""The Company, when it is in Brazil and the invoice has a service with withholdings."""
	if doc.get("is_opening") == "Yes" or not any(
		row.get(field) for row in doc.items for field in SERVICE_FIELDS
	):
		return None
	company = frappe.get_cached_doc("Company", doc.company)
	return company if company.country == "Brazil" and situation_from_crt(company.get("br_crt")) else None


def is_return(doc) -> bool:
	return bool(doc.get("is_return") and doc.get("return_against"))


def get_accounts(doc, company) -> dict[str, tuple[str, ...]]:
	"""Filled account fields of the Company and the taxes of their row: the ones that share an account share
	the row, under the first field."""
	fields = {}
	accounts = {}
	for field, taxes in (SALES_ACCOUNTS if doc.doctype == SALES else PURCHASE_ACCOUNTS).items():
		if account := company.get(field):
			first = fields.setdefault(account, field)
			accounts[first] = (*accounts.get(first, ()), *taxes)
	return accounts


def get_saved_rates(doc) -> Withholdings:
	return Withholdings(**{tax: flt(doc.get(field)) for tax, field in RATES.items()})


def get_typed_taxes(doc, company) -> tuple[str, ...]:
	"""Taxes of the rows without a rate in the returned invoice: what they have was typed there."""
	rows = get_accounts(doc, company).values()
	return tuple(tax for taxes in rows if not any(doc.get(RATES[tax]) for tax in taxes) for tax in taxes)


def get_types(doc) -> list[str]:
	return list(dict.fromkeys(row.br_withholding_type for row in doc.items if row.get("br_withholding_type")))


def calculate_rates(doc, company, day) -> tuple[Withholdings, tuple[str, ...]]:
	"""Rates to withhold, already without the waived ones and the ones below the minimum, and the taxes
	that are not known."""
	types = get_types(doc)
	service_type = types[0] if len(types) == 1 else None
	provider = get_provider(doc, company)
	payer = get_customer(doc) if doc.doctype == SALES else get_own_party(company)
	has_inss = bool(get_inss_rows(doc, provider.simples_option == ME_EPP))
	rates = get_rates(
		service_type,
		provider,
		payer,
		invoice_date=day,
		payment_date=get_payment_date(doc, day),
		has_inss=has_inss,
		# In Simples Nacional the rows of the other annexes are already out.
		annex=ANNEX_IV if has_inss else None,
	)
	waived = {tax: 0 for field, taxes in WAIVERS.items() if doc.get(field) for tax in taxes}
	rates = Withholdings(**{**asdict(rates), **waived})
	unknown = ()
	problem = get_problem(service_type, provider, payer)
	if problem == Problem.PUBLIC_ADMINISTRATION or len(types) > 1:
		unknown = tuple(tax for tax in INCOME_TAXES if tax not in waived)
	return apply_minimum(rates, get_amounts(doc, rates, *get_bases(doc, company))), unknown


def get_own_party(company) -> Party:
	return Party(simples_option=situation_from_crt(company.br_crt).option)


def get_provider(doc, company) -> Party:
	return get_own_party(company) if doc.doctype == SALES else get_supplier(doc)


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


def get_bases(doc, company) -> tuple[float, float]:
	"""Price of the services, in the company currency: the base of the INSS does not have the deductions."""
	inss_base = max(get_inss_services(doc, company) - flt(doc.get("br_inss_deductions")), 0)
	return get_income_base(doc), flt(inss_base, doc.precision("br_inss_base"))


def get_income_base(doc) -> float:
	base = sum(flt(row.base_net_amount) for row in doc.items if row.get("br_withholding_type"))
	return flt(base, doc.precision("br_withholding_base"))


def get_inss_rows(doc, only_annex_iv: bool) -> list:
	"""In Simples Nacional only the services of the Anexo IV have the INSS withheld."""
	return [
		row
		for row in doc.items
		if row.get("br_has_inss_withholding")
		and (not only_annex_iv or row.get("br_simples_annex") == ANNEX_IV)
	]


def get_inss_services(doc, company) -> float:
	rows = get_inss_rows(doc, get_provider(doc, company).simples_option == ME_EPP)
	return sum(flt(row.base_net_amount) for row in rows)


def get_amounts(doc, rates: Withholdings, base: float, inss_base: float) -> Withholdings:
	"""Rounded as the invoice stores them."""
	amounts = asdict(calculate_amounts(rates, base, inss_base))
	return Withholdings(**{tax: flt(amount, doc.precision(AMOUNTS[tax])) for tax, amount in amounts.items()})


def set_inss_deductions(doc, company) -> None:
	services = flt(get_inss_services(doc, company), doc.precision("br_inss_deductions"))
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
	amounts = get_amounts(doc, rates, doc.br_withholding_base, doc.br_inss_base)
	for tax in TAXES:
		doc.set(RATES[tax], getattr(rates, tax))
		doc.set(AMOUNTS[tax], getattr(amounts, tax))


def repeat_returned_invoice(doc) -> None:
	"""A return reverses the withholdings of its invoice, in proportion to the returned items."""
	fields = (*WAIVERS, *RATES.values(), "br_inss_base", "br_inss_deductions")
	invoice = frappe.db.get_value(doc.doctype, doc.return_against, fields, as_dict=True) or frappe._dict()
	doc.update({field: invoice.get(field) for field in (*WAIVERS, *RATES.values())})
	item_doctype = f"{doc.doctype} Item"
	items = {
		row.name: row
		for row in frappe.get_all(
			item_doctype, {"parent": doc.return_against}, ["name", "base_net_amount", *ROW_FIELDS]
		)
	}
	link = "sales_invoice_item" if doc.doctype == SALES else "purchase_invoice_item"
	for row in doc.items:
		if returned := items.get(row.get(link)):
			row.update({field: returned[field] for field in ROW_FIELDS})

	services = flt(invoice.br_inss_base) + flt(invoice.br_inss_deductions)
	# The option for Simples Nacional can have changed: the base of the invoice tells which services it had.
	marked = sum(flt(row.base_net_amount) for row in items.values() if row.br_has_inss_withholding)
	only_annex_iv = abs(marked - services) >= 0.005
	returned_services = sum(flt(row.base_net_amount) for row in get_inss_rows(doc, only_annex_iv))
	doc.br_inss_deductions = flt(
		returned_services * flt(invoice.br_inss_deductions) / services if services else 0,
		doc.precision("br_inss_deductions"),
	)
	set_values(doc, get_saved_rates(doc), get_income_base(doc), returned_services - doc.br_inss_deductions)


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
	if len(rows) != 1 or rows[0].charge_type not in ("On Net Total", "Actual"):
		return None
	return rows[0] if doc.doctype == SALES or rows[0].add_deduct_tax == "Deduct" else None


def compare_with_taxes(doc, company, unknown: tuple[str, ...], warnings: list[str]) -> None:
	"""Warn when the taxes in the accounts of the Company differ from the withholdings."""
	sign = -1 if doc.doctype == SALES else 1
	expected = {
		account_field: sign * sum(flt(doc.get(AMOUNTS[tax])) for tax in taxes)
		for account_field, taxes in get_accounts(doc, company).items()
		if not set(taxes) & set(unknown)
	}
	message = _(
		"Account {0} has {1} in the taxes, but the withholdings of this invoice require {2}. Check the taxes template."
	)
	compare_accounts(doc, company, expected, message, warnings)
