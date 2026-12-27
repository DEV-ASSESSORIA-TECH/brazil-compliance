"""IBS and CBS of sales invoices of services: classification, base, rates and amounts.

Informative: nothing goes to the taxes or to the total. The base and the rates follow the NFS-e layout.
"""

import frappe
from frappe import _
from frappe.utils import flt, formatdate, getdate

from brazil_compliance.ibs_cbs_rates import get_ibs_cbs_rates
from brazil_compliance.simples_nacional import ME_EPP, NOT_OPTED, situation_from_crt
from brazil_compliance.validators.iss import get_services

# Before 2027 the base also excludes PIS and COFINS, which the invoice does not have.
FIRST_DATE = getdate("2027-01-01")
# Full and reduced taxation. The other taxed operations have rates or rules of their own.
CALCULATED_CST = ("000", "200")

# Field of the invoice and of its rows -> field with the default of the invoice.
DEFAULTS = {
	"br_tax_classification": "br_default_tax_classification",
	"br_operation_indicator": "br_default_operation_indicator",
}
# Rate -> amount.
AMOUNTS = {
	"br_cbs_rate": "br_cbs_amount",
	"br_ibs_state_rate": "br_ibs_state_amount",
	"br_ibs_municipal_rate": "br_ibs_municipal_amount",
}
# What a return repeats from its invoice; base and amounts follow the returned items.
RETURN_FIELDS = (*DEFAULTS, "br_ibs_cbs_cst", "br_ibs_cbs_charged", *AMOUNTS)
FIELDS = (*RETURN_FIELDS, *DEFAULTS.values(), "br_ibs_cbs_base", *AMOUNTS.values())


def validate_ibs_cbs(doc, method=None):
	"""`validate` hook for Sales Invoice. Runs after `validate_iss`, because the ISS is not in the base."""
	if doc.get("is_return") and doc.get("return_against"):
		repeat_returned_invoice(doc)
		return
	services = get_services(doc)
	company = frappe.get_cached_doc("Company", doc.company)
	if not services or company.country != "Brazil" or doc.get("is_opening") == "Yes":
		for field in FIELDS:
			doc.set(field, None)
		return

	for field, default_field in DEFAULTS.items():
		set_default(doc, field, default_field)
	classification = None
	if doc.br_tax_classification:
		classification = frappe.get_cached_doc("BR Tax Classification", doc.br_tax_classification)
	doc.br_ibs_cbs_cst = classification.cst if classification else None

	rates, warning = get_rates(doc, company, classification, len(services) > 1)
	doc.update({field: rates.get(field, 0) for field in AMOUNTS})
	set_base_and_amounts(doc, has_base=bool(rates))
	if warning:
		frappe.msgprint(warning, title=_("Check the IBS and CBS"), indicator="orange")


def repeat_returned_invoice(doc) -> None:
	"""A return has the classification and the rates of its invoice (LC 214/2025, art. 12, § 7º)."""
	invoice = (
		frappe.db.get_value(
			"Sales Invoice", doc.return_against, (*RETURN_FIELDS, "br_ibs_cbs_base"), as_dict=True
		)
		or frappe._dict()
	)
	doc.update({field: invoice.get(field) for field in RETURN_FIELDS})
	set_base_and_amounts(doc, has_base=bool(invoice.get("br_ibs_cbs_base")))


def set_default(doc, field: str, default_field: str) -> None:
	"""The value of the services, when they have only one. A chosen value is kept."""
	values = {row.get(field) for row in doc.items if row.get("br_national_service")}
	default = values.pop() if len(values) == 1 else None
	if doc.get(field) in (None, "", doc.get(default_field)):
		doc.set(field, default)
	doc.set(default_field, default)


def get_rates(doc, company, classification, many_services: bool) -> tuple[dict[str, float], str | None]:
	"""Effective rates by field, empty when they are not calculated, and the warning about the reason."""
	day = getdate(doc.posting_date)
	standard = get_ibs_cbs_rates(day)
	doc.br_ibs_cbs_charged = int(bool(standard and standard.charged))
	situation = situation_from_crt(company.get("br_crt"))
	if day < FIRST_DATE or not situation:
		return {}, None
	has_cbs, has_ibs = get_regular_taxes(company, situation, standard)
	# `validate_iss` warns about services that need separate invoices.
	if not has_ibs or many_services:
		return {}, None

	reason = None
	if not standard:
		reason = _("there are no rates for {0}").format(formatdate(day))
	elif not classification or not doc.br_operation_indicator:
		return {}, _(
			"Choose the tax classification and the operation indicator, in the Item or in this invoice: the NFS-e requires both."
		)
	elif not classification.nfse:
		reason = _("the classification {0} is not accepted in the NFS-e").format(classification.name)
	elif not frappe.get_cached_doc("BR Operation Indicator", doc.br_operation_indicator).nfse:
		reason = _("the operation indicator {0} is not accepted in the NFS-e").format(
			doc.br_operation_indicator
		)
	elif not is_valid_on(classification, day):
		reason = _("the classification {0} is not valid on {1}").format(classification.name, formatdate(day))
	elif not classification.requires_taxation:
		return {}, None
	elif classification.cst not in CALCULATED_CST or classification.rate_type != "Standard Rate":
		reason = _("the classification {0} has its own rates or rules").format(classification.name)
	elif doc.customer and frappe.db.get_value("Customer", doc.customer, "br_public_administration"):
		reason = _("sales to the public administration have reduced rates")
	elif doc.flags.br_iss_is_unknown:
		reason = _("the ISS, which is not part of the base, is unknown")
	if reason:
		return {}, _("The IBS and the CBS were not calculated: {0}.").format(reason)

	ibs_factor, cbs_factor = (
		1 - flt(classification.get(field)) / 100 for field in ("ibs_reduction", "cbs_reduction")
	)
	return {
		"br_cbs_rate": flt(standard.cbs_rate * cbs_factor, 6) if has_cbs else 0,
		"br_ibs_state_rate": flt(standard.ibs_state_rate * ibs_factor, 6),
		"br_ibs_municipal_rate": flt(standard.ibs_municipal_rate * ibs_factor, 6),
	}, None


def get_regular_taxes(company, situation, standard) -> tuple[bool, bool]:
	"""Whether the CBS and the IBS follow the regular regime, and not the Simples Nacional."""
	if situation.option == NOT_OPTED:
		return True, True
	if situation.option != ME_EPP:
		return False, False
	if company.get("br_ibs_cbs_regular_regime"):
		return True, True
	# Above the sublimit only the IBS leaves the Simples Nacional, once its highlight is required.
	# Without rates for the date it is not known, and the caller warns.
	return False, not situation.iss_in_simples and (not standard or standard.simples_highlight)


def is_valid_on(classification, day) -> bool:
	return getdate(classification.valid_from) <= day and (
		not classification.valid_to or day <= getdate(classification.valid_to)
	)


def set_base_and_amounts(doc, has_base: bool) -> None:
	"""Net total of the services without the ISS, in the company currency."""
	services = sum(flt(row.base_net_amount) for row in doc.items if row.get("br_national_service"))
	base = services - flt(doc.get("br_iss_amount"))
	doc.br_ibs_cbs_base = flt(base, doc.precision("br_ibs_cbs_base")) if has_base else 0
	for rate_field, amount_field in AMOUNTS.items():
		amount = doc.br_ibs_cbs_base * flt(doc.get(rate_field)) / 100
		doc.set(amount_field, flt(amount, doc.precision(amount_field)))
