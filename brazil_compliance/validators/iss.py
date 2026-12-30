"""ISS of sales invoices: where it is due, its rate and amount. Taxes come from the native templates."""

import frappe
from frappe import _
from frappe.utils import flt, fmt_money, get_url_to_list

from brazil_compliance.core.taxes import calculate_amount
from brazil_compliance.core.taxes.iss import (
	MAX_RATE,
	WithholdingProblem,
	get_account_amounts,
	get_withholding_problem,
	has_rate_in_invoice,
	is_due_by_rate,
)
from brazil_compliance.core.taxes.simples import ME_EPP, situation_from_crt
from brazil_compliance.simples.months import get_withholding_rate
from brazil_compliance.tables.iss_rates import get_iss_rate
from brazil_compliance.tables.services import format_service
from brazil_compliance.validators.invoice import (
	TOLERANCE,
	compare_accounts,
	get_final_date,
	get_services,
	load_taxes_template,
	round_amount,
	show_warnings,
)
from brazil_compliance.validators.invoice_services import (
	NOT_SUBJECT,
	TABLE,
	TAXABLE,
	clear_rows,
	get_parts,
	get_returned_parts,
	is_divided,
	join_warnings,
	save_parts,
)

FIELDS = (
	"br_iss_taxation",
	"br_service_municipality",
	"br_default_service_municipality",
	"br_iss_municipality",
	"br_iss_suspension",
	"br_iss_suspension_process",
	"br_iss_withheld",
	"br_iss_rate",
	"br_iss_rate_from_table",
	"br_iss_base",
	"br_iss_amount",
)
# What a return repeats from its invoice; base and amount follow the returned items.
RETURN_FIELDS = (
	"br_iss_taxation",
	"br_service_municipality",
	"br_iss_municipality",
	"br_iss_suspension",
	"br_iss_suspension_process",
	"br_iss_withheld",
	"br_iss_rate",
)


def set_simples_withholding(doc, method=None):
	"""`before_validate` hook for Sales Invoice: the effective ISS rate that a Simples Nacional company
	informs when the customer withholds it. Runs before ERPNext calculates the taxes, whose row follows it."""
	if doc.get("is_opening") == "Yes" or (doc.get("is_return") and doc.get("return_against")):
		return
	company = frappe.get_cached_doc("Company", doc.company)
	situation = situation_from_crt(company.get("br_crt"))
	in_simples = situation and situation.option == ME_EPP and situation.iss_in_simples
	if not get_services(doc) or company.country != "Brazil" or not in_simples:
		return

	parts = get_parts(doc)
	for part in parts:
		set_withheld_rate(part)
	save_parts(doc, parts, ("br_iss_rate", "br_iss_rate_from_table"))
	# With several services, `service_taxes.set_tax_rows` puts their amount in the row.
	if not is_divided(parts):
		set_tax_rate(doc, company, doc.get_doc_before_save())


def set_withheld_rate(doc) -> None:
	doc.flags.br_iss_rate_reason = None
	before = doc.get_doc_before_save()
	if not doc.br_iss_withheld:
		doc.br_iss_rate = doc.br_iss_rate_from_table = 0
	elif not doc.br_iss_rate or (
		doc.br_iss_rate_from_table and (not before or before.br_iss_rate == doc.br_iss_rate)
	):
		annexes = {row.get("br_simples_annex") for row in doc.items if row.get("br_national_service")}
		doc.br_iss_rate, reason = get_withholding_rate(doc.company, annexes, get_final_date(doc))
		doc.flags.br_iss_rate_reason = reason
		# A calculated rate can be zero, as from 2033.
		doc.br_iss_rate_from_table = int(reason is None)
	else:
		doc.br_iss_rate_from_table = 0


def set_tax_rate(doc, company, before) -> None:
	"""Put the rate in the tax row that came from the template, or zero when the row has a previous rate
	that is no longer valid. Never creates a row; without a single row over the whole invoice,
	`compare_with_taxes` warns about the difference."""
	account = company.get("br_iss_expense_account")
	if not account:
		return
	load_taxes_template(doc)
	rows = [tax for tax in doc.taxes if tax.account_head == account]
	if len(rows) != 1 or rows[0].charge_type != "On Net Total":
		return
	if doc.br_iss_rate or doc.br_iss_rate_from_table:
		if all(row.get("br_national_service") for row in doc.items):
			rows[0].rate = -flt(doc.br_iss_rate)
	elif before and before.br_iss_withheld and before.br_iss_rate:
		if flt(rows[0].rate + before.br_iss_rate, 6) == 0:
			rows[0].rate = 0


def validate_iss(doc, method=None):
	"""`validate` hook for Sales Invoice. Applies to companies in Brazil that invoice classified services."""
	if repeat_returned_invoice(doc):
		return
	company = frappe.get_cached_doc("Company", doc.company)
	if not get_services(doc) or company.country != "Brazil" or doc.get("is_opening") == "Yes":
		for field in FIELDS:
			doc.set(field, None)
		clear_rows(doc)
		warn_taxes_without_service(doc, company)
		return

	parts = get_parts(doc)
	warnings = calculate_iss(doc, company, parts)
	if doc.docstatus == 1:
		validate_withheld_rate(parts, warnings)
	expected = get_expected_taxes(company, parts)
	if expected is not None:
		compare_with_taxes(doc, company, expected, warnings)
	elif any(part.flags.br_iss_is_unknown for part in parts) and (
		charged := get_charged(doc, company, "br_iss_expense_account")
	):
		warnings.append(
			_(
				"The taxes have {0} of ISS, which does not come from the rate of the municipality. Check it before submitting."
			).format(fmt_money(abs(charged), currency=company.default_currency))
		)
	show_warnings(warnings, _("Check the Taxes"))


def get_charged(doc, company, field: str) -> float:
	"""Amount in the taxes in an account of the Company; zero when it is only a rounding difference."""
	account = company.get(field)
	charged = sum(
		flt(tax.base_tax_amount_after_discount_amount)
		for tax in doc.taxes
		if account and tax.account_head == account
	)
	return charged if abs(charged) > TOLERANCE else 0


def warn_taxes_without_service(doc, company) -> None:
	"""The ISS of a template is over every item, even when none has a national code."""
	if company.country != "Brazil" or doc.get("is_opening") == "Yes" or doc.get("is_return"):
		return
	if charged := get_charged(doc, company, "br_iss_expense_account"):
		message = _(
			"The taxes have {0} of ISS, but no item has a National Taxation Code. Choose the code in the service or, if the invoice has only goods, remove the ISS from the taxes."
		).format(fmt_money(abs(charged), currency=company.default_currency))
		show_warnings([message], _("Check the Taxes"))


def validate_withheld_rate(parts: list, warnings: list[str]) -> None:
	"""The customer takes the withheld ISS out of the payment: a submitted invoice needs its rate."""
	if any(part.br_iss_withheld and part.flags.br_iss_is_unknown for part in parts):
		message = _("The customer withholds the ISS, and its rate is unknown. Fix it before submitting:")
		frappe.throw("<br><br>".join([message, *warnings]), title=_("Missing ISS Rate"))


def calculate_iss(doc, company, parts: list) -> list[str]:
	"""Fill the ISS of each service and of the invoice. Returns the warnings about what is missing."""
	situation = situation_from_crt(company.get("br_crt"))
	warnings = []
	for part in parts:
		part_warnings = []
		calculate_part(part, company, situation, part_warnings)
		warnings.append(part_warnings)
	save_parts(doc, parts, FIELDS)
	return join_warnings(parts, warnings)


def calculate_part(doc, company, situation, warnings: list[str]) -> None:
	service = get_services(doc)[0]
	location = frappe.get_cached_value("BR National Service", service, "iss_location")
	if location == "No ISS":
		doc.br_iss_taxation = NOT_SUBJECT
	doc.br_iss_taxation = doc.br_iss_taxation or TAXABLE
	taxable = doc.br_iss_taxation == TAXABLE
	if not taxable:
		doc.br_iss_suspension = None
	if not doc.br_iss_suspension:
		doc.br_iss_suspension_process = None
	elif not doc.br_iss_suspension_process:
		frappe.throw(_("Enter the number of the process that suspended the ISS"), title=_("Missing Process"))

	validate_withholding(doc, company, situation, taxable)
	set_municipalities(doc, location, taxable)
	set_amounts(doc, company, situation, service, taxable, warnings)


def repeat_returned_invoice(doc) -> bool:
	"""A return reverses the ISS of its invoice, whatever has changed since then in the rates, the
	addresses, the items or the Company. False when the invoice has no ISS to repeat."""
	if not (doc.get("is_return") and doc.get("return_against")):
		return False
	if parts := get_returned_parts(doc):
		repeat_returned_services(doc, parts)
		return True
	invoice = frappe.db.get_value(
		"Sales Invoice", doc.return_against, (*RETURN_FIELDS, "br_iss_base"), as_dict=True
	)
	# An invoice from before these fields has nothing to repeat.
	if not invoice or not invoice.br_iss_taxation:
		return False
	services = dict(
		frappe.get_all(
			"Sales Invoice Item",
			{"parent": doc.return_against, "parenttype": "Sales Invoice"},
			["name", "br_national_service"],
			as_list=True,
		)
	)
	for row in doc.items:
		if row.get("sales_invoice_item") in services:
			row.br_national_service = services[row.sales_invoice_item]
	doc.update({field: invoice[field] for field in RETURN_FIELDS})
	set_base_and_amount(doc, has_base=bool(invoice.br_iss_base))
	# The return has the values of the invoice, and not the ones of a group of its own.
	doc.set(TABLE, [])
	return True


def repeat_returned_services(doc, parts: list) -> None:
	"""The same, when the invoice had more than one NFS-e."""
	invoice = frappe.db.get_value(
		"Sales Invoice", doc.return_against, ["br_iss_suspension", "br_iss_suspension_process"], as_dict=True
	)
	doc.update(invoice or {})
	for part in parts:
		set_base_and_amount(part, has_base=bool(part.original.iss_base))
	save_parts(doc, parts, FIELDS)


def validate_withholding(doc, company, situation, taxable: bool) -> None:
	"""The cases in which the NFS-e refuses withholding."""
	if not doc.br_iss_withheld:
		return
	match get_withholding_problem(taxable, situation, bool(company.get("br_special_tax_regime"))):
		case None:
			return
		case WithholdingProblem.NOT_TAXABLE:
			reason = _("the taxation of the ISS is {0}").format(frappe.bold(_(doc.br_iss_taxation)))
		case WithholdingProblem.MEI:
			reason = _("{0} is a MEI").format(frappe.bold(doc.company))
		case WithholdingProblem.SPECIAL_REGIME:
			reason = _("{0} has the special tax regime {1}").format(
				frappe.bold(doc.company), frappe.bold(_(company.br_special_tax_regime))
			)
	frappe.throw(_("The ISS cannot be withheld: {0}").format(reason), title=_("Invalid ISS Withholding"))


def set_municipalities(doc, location: str, taxable: bool) -> None:
	"""Default municipality of service and, by art. 3 of LC 116, the one where the ISS is due."""
	default = get_default_municipality(doc)
	# A default follows the address and the service it came from; a chosen value is kept.
	if doc.br_service_municipality in (None, "", doc.br_default_service_municipality):
		doc.br_service_municipality = default
	doc.br_default_service_municipality = default

	if not taxable:
		doc.br_iss_municipality = None
	elif location == "Place of Service":
		doc.br_iss_municipality = doc.br_service_municipality
	elif location == "Customer Establishment":
		doc.br_iss_municipality = get_address_municipality(doc.customer_address)
	else:
		doc.br_iss_municipality = get_company_municipality(doc)


def get_default_municipality(doc) -> str | None:
	"""The customer's for a service taxed where it is provided, otherwise the company's."""
	services = get_services(doc)
	if not services:
		return None
	if frappe.get_cached_value("BR National Service", services[0], "iss_location") == "Place of Service":
		return get_address_municipality(doc.shipping_address_name or doc.customer_address)
	return get_company_municipality(doc)


def get_company_municipality(doc) -> str | None:
	"""Of the company address in the invoice, which can be a branch, or of the Company."""
	return (
		get_address_municipality(doc.company_address)
		or frappe.get_cached_value("Company", doc.company, "br_ibge_municipality_code")
		or None
	)


def get_address_municipality(address: str | None) -> str | None:
	if not address:
		return None
	country, code = frappe.db.get_value("Address", address, ["country", "br_ibge_municipality_code"]) or (
		None,
		None,
	)
	return code or None if country == "Brazil" else None


def set_amounts(doc, company, situation, service: str, taxable: bool, warnings: list[str]) -> None:
	"""Rate, base and amount of the ISS, and warnings about what is missing."""
	in_simples = bool(situation and situation.iss_in_simples)
	has_special_regime = bool(company.get("br_special_tax_regime"))
	due_by_rate = is_due_by_rate(taxable, has_special_regime)
	rate_is_known = True
	if due_by_rate and has_rate_in_invoice(in_simples, bool(doc.br_iss_withheld)):
		rate_is_known = set_rate(doc, service, in_simples, warnings)
	else:
		doc.br_iss_rate = doc.br_iss_rate_from_table = 0
	set_base_and_amount(doc, has_base=due_by_rate)
	# Read by the IBS and the CBS, whose base excludes the ISS.
	doc.flags.br_iss_is_unknown = not rate_is_known


def set_base_and_amount(doc, has_base: bool) -> None:
	base = sum(flt(row.base_net_amount) for row in doc.items if row.get("br_national_service"))
	doc.br_iss_base = flt(base, doc.precision("br_iss_base")) if has_base else 0
	amount = calculate_amount(doc.br_iss_base, flt(doc.br_iss_rate))
	doc.br_iss_amount = round_amount(amount, doc.precision("br_iss_amount"))


def set_rate(doc, service: str, in_simples: bool, warnings: list[str]) -> bool:
	"""Set the rate; False when it is not known, which is not the same as a rate of 0% in the table."""
	rate = None
	if in_simples:
		# Set by `set_simples_withholding`, or typed.
		if doc.br_iss_rate_from_table:
			rate = doc.br_iss_rate
		elif not doc.br_iss_rate:
			warnings.append(get_missing_rate_warning(doc.flags.br_iss_rate_reason))
	elif not doc.br_iss_municipality:
		doc.br_iss_rate = 0
		warnings.append(
			_(
				"The municipality where the ISS is due is unknown. Fill in the IBGE code in the address or the municipality of service."
			)
		)
	else:
		rate = get_iss_rate(doc.br_iss_municipality, service, doc.posting_date)
		if rate is None:
			clear_previous_rate(doc)
			# A typed rate is the answer to the warning.
			if not doc.br_iss_rate:
				warnings.append(get_unregistered_rate_warning(doc, service))
		else:
			doc.br_iss_rate = rate
	if not in_simples:
		doc.br_iss_rate_from_table = int(rate is not None)
	if not 0 <= flt(doc.br_iss_rate) <= MAX_RATE:
		frappe.throw(
			_("The ISS rate must be between 0% and {0}%").format(MAX_RATE), title=_("Invalid ISS Rate")
		)
	return rate is not None or bool(doc.br_iss_rate)


def get_unregistered_rate_warning(doc, service: str) -> str:
	return _(
		"There is no ISS rate for service {0} in {1} on this date. Type the rate in the invoice, or add it in {2}, which requires permission."
	).format(
		frappe.bold(format_service(service)),
		frappe.bold(frappe.get_cached_value("BR Municipality", doc.br_iss_municipality, "title")),
		frappe.bold(_("BR ISS Rate")),
	)


def get_missing_rate_warning(reason: str | None) -> str:
	"""For a company in Simples Nacional, whose rate is not the one of the municipality."""
	months = get_link_to_list("BR Simples Nacional Month", _("Simples Nacional Months"))
	message = _(
		"In Simples Nacional, the rate of the withheld ISS comes from the revenue in BR > Simples Nacional > {0}, and not from the rates of the municipality. Type the rate if you already know it: without it in the NFS-e, the customer withholds {1}%."
	).format(months, MAX_RATE)
	return _("The ISS rate was not calculated: {0}.").format(reason) + " " + message if reason else message


def get_link_to_list(doctype: str, label: str) -> str:
	return f'<a href="{get_url_to_list(doctype)}">{label}</a>'


def clear_previous_rate(doc) -> None:
	"""Without a rate in the table, only a typed one is kept, while municipality and service do not change."""
	before = doc.get_doc_before_save()
	if before and before.br_iss_rate == doc.br_iss_rate:
		same_place = before.br_iss_municipality == doc.br_iss_municipality
		if before.br_iss_rate_from_table or not same_place or get_services(before) != get_services(doc):
			doc.br_iss_rate = 0


def get_expected_taxes(company, parts: list) -> dict[str, float] | None:
	"""Amount of the taxes in the ISS accounts of the Company, by its field. None when it is not known."""
	situation = situation_from_crt(company.get("br_crt"))
	if not situation or company.get("br_special_tax_regime"):
		return None
	if any(part.flags.br_iss_is_unknown or part.br_iss_suspension for part in parts):
		return None
	return get_account_totals(parts, situation.iss_in_simples)


def get_account_totals(parts: list, in_simples: bool) -> dict[str, float]:
	amounts = [
		get_account_amounts(flt(part.br_iss_amount), in_simples, bool(part.br_iss_withheld)) for part in parts
	]
	expense, payable = (sum(values) for values in zip(*amounts, strict=True))
	return {"br_iss_expense_account": expense, "br_iss_payable_account": payable}


def compare_with_taxes(doc, company, expected: dict[str, float], warnings: list[str]) -> None:
	"""Warn when the taxes in the ISS accounts of the Company differ from the ISS calculated."""
	is_discounted = (
		get_charged(doc, company, "br_iss_expense_account") < 0
		and company.get("br_iss_payable_account")
		and not get_charged(doc, company, "br_iss_payable_account")
	)
	if is_discounted and not any(part.br_iss_withheld for part in get_parts(doc)):
		warnings.append(
			_(
				"The taxes take the ISS out of the total, but {0} is not checked. Check it if the customer withholds the ISS; otherwise, change the taxes template."
			).format(frappe.bold(_("ISS Withheld by the Customer")))
		)
		return
	message = _(
		"Account {0} has {1} in the taxes, but the ISS of this invoice requires {2}. Check the taxes template."
	)
	compare_accounts(doc, company, expected, message, warnings)
