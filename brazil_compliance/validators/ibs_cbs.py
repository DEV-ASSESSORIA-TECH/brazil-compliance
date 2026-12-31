"""IBS and CBS of sales invoices of services: classification, base, rates and amounts.

The rules are in `core/taxes/ibs_cbs.py`. While the taxes are charged, the ones of the regular regime
are added to the total by the rows of the native template, whose rates are set here.
"""

import frappe
from frappe import _
from frappe.utils import flt, formatdate, getdate

from brazil_compliance.core.taxes import calculate_amount
from brazil_compliance.core.taxes.ibs_cbs import (
	FIRST_DATE,
	Classification,
	Problem,
	Regime,
	get_problem,
	get_regimes,
	get_regular_base,
)
from brazil_compliance.core.taxes.ibs_cbs import get_regular_rates as calculate_regular_rates
from brazil_compliance.core.taxes.simples import situation_from_crt
from brazil_compliance.simples.months import get_document_rates
from brazil_compliance.tables.ibs_cbs_rates import get_ibs_cbs_rates
from brazil_compliance.validators.invoice import (
	compare_accounts,
	get_final_date,
	get_services,
	load_taxes_template,
	round_amount,
	show_warnings,
)
from brazil_compliance.validators.invoice_services import (
	get_parts,
	get_returned_parts,
	is_divided,
	join_warnings,
	save_parts,
)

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
# The same, for what is paid in the DAS. The IBS is not divided.
SIMPLES_AMOUNTS = {
	"br_simples_cbs_rate": "br_simples_cbs_amount",
	"br_simples_ibs_rate": "br_simples_ibs_amount",
}
# Company field with the account of the tax row -> rates that the row adds.
TAX_ACCOUNTS = {
	"br_cbs_payable_account": ("br_cbs_rate",),
	"br_ibs_payable_account": ("br_ibs_state_rate", "br_ibs_municipal_rate"),
}
# What a return repeats from its invoice; base and amounts follow the returned items.
RETURN_FIELDS = (*DEFAULTS, "br_ibs_cbs_cst", "br_ibs_cbs_charged", *AMOUNTS, *SIMPLES_AMOUNTS)
# Only tell if the return has a base and a gross revenue.
BASE_FIELDS = ("br_ibs_cbs_base", "br_simples_revenue")
FIELDS = (*RETURN_FIELDS, *DEFAULTS.values(), *BASE_FIELDS, *AMOUNTS.values(), *SIMPLES_AMOUNTS.values())
# The ones that each NFS-e has.
PART_FIELDS = tuple(
	field for field in FIELDS if field != "br_ibs_cbs_charged" and field not in DEFAULTS.values()
)


def set_tax_rates(doc, method=None):
	"""`before_validate` hook for Sales Invoice: put the rates in the tax rows that came from the template,
	before ERPNext calculates the total. Zero while the taxes are not charged and for what is paid in the DAS.
	Never creates a row; `compare_with_taxes` warns when one is missing."""
	if doc.get("is_opening") == "Yes" or (doc.get("is_return") and doc.get("return_against")):
		return
	company = frappe.get_cached_doc("Company", doc.company)
	if (
		not get_services(doc)
		or company.country != "Brazil"
		or not any(company.get(field) for field in TAX_ACCOUNTS)
	):
		return
	# With several services, `service_taxes.set_tax_rows` puts their amounts in the rows.
	if is_divided(get_parts(doc)):
		return
	load_taxes_template(doc)
	# Only `validate_iss` knows it, and it does not change the rates.
	doc.flags.br_iss_is_unknown = False
	rates = get_charged_rates(doc, company, set_classification(doc))
	before = doc.get_doc_before_save()
	for account_field, rate_fields in TAX_ACCOUNTS.items():
		account = company.get(account_field)
		rows = [tax for tax in doc.taxes if account and tax.account_head == account]
		if len(rows) != 1 or rows[0].charge_type not in ("On Net Total", "On Previous Row Total"):
			continue
		if rates is not None:
			# The rate of the row applies to all the items.
			if all(row.get("br_national_service") for row in doc.items):
				rows[0].rate = flt(sum(flt(rates.get(field)) for field in rate_fields), 6)
		elif before and before.br_ibs_cbs_charged:
			# A typed rate is kept; one calculated before the invoice changed is not.
			previous = sum(flt(before.get(field)) for field in rate_fields)
			if previous and flt(rows[0].rate - previous, 6) == 0:
				rows[0].rate = 0


def get_charged_rates(doc, company, classification) -> dict[str, float] | None:
	"""Rates to add to the total, empty when there is nothing to add. None when they are not known."""
	day = getdate(get_final_date(doc))
	standard = get_ibs_cbs_rates(day)
	if day < FIRST_DATE or (standard and not standard.charged):
		return {}
	if not situation_from_crt(company.get("br_crt")):
		return None
	regular, _simples, warnings = get_rates(doc, company, classification, day, with_simples=False)
	return None if warnings else regular or {}


def validate_ibs_cbs(doc, method=None):
	"""`validate` hook for Sales Invoice. Runs after `validate_iss`, because the ISS is not in the base."""
	if doc.get("is_return") and doc.get("return_against"):
		repeat_returned_invoice(doc)
		return
	company = frappe.get_cached_doc("Company", doc.company)
	if not get_services(doc) or company.country != "Brazil" or doc.get("is_opening") == "Yes":
		for field in FIELDS:
			doc.set(field, None)
		return

	parts = get_parts(doc)
	warnings = calculate_ibs_cbs(doc, company, parts)
	if not warnings and situation_from_crt(company.get("br_crt")):
		compare_with_taxes(doc, company, get_expected_taxes(parts), warnings)
	show_warnings(warnings, _("Check the Taxes"))


def calculate_ibs_cbs(doc, company, parts: list) -> list[str]:
	"""Fill the IBS and the CBS of each service and of the invoice. Returns the warnings about what was not
	calculated."""
	warnings = []
	for part in parts:
		classification = set_classification(part)
		regular, simples, part_warnings = get_rates(part, company, classification, getdate(part.posting_date))
		part.update({field: (regular or {}).get(field, 0) for field in AMOUNTS})
		part.update({field: (simples or {}).get(field, 0) for field in SIMPLES_AMOUNTS})
		set_amounts(part, has_base=regular is not None, has_revenue=simples is not None)
		warnings.append(part_warnings)
	if is_divided(parts):
		set_classification(doc)
		doc.br_ibs_cbs_charged = parts[0].br_ibs_cbs_charged
	save_parts(doc, parts, PART_FIELDS)
	return join_warnings(parts, warnings)


def get_expected_taxes(parts: list) -> dict[str, float]:
	"""Amount of the taxes in the accounts of the Company, by its field."""
	return {
		account_field: sum(
			flt(part.get(AMOUNTS[field]))
			for part in parts
			if part.br_ibs_cbs_charged
			for field in rate_fields
		)
		for account_field, rate_fields in TAX_ACCOUNTS.items()
	}


def compare_with_taxes(doc, company, expected: dict[str, float], warnings: list[str]) -> None:
	"""Warn when the taxes in the accounts of the Company differ from the IBS and the CBS charged."""
	message = _(
		"Account {0} has {1} in the taxes, but the IBS and the CBS of this invoice require {2}. Check the taxes template."
	)
	compare_accounts(doc, company, expected, message, warnings)


def repeat_returned_invoice(doc) -> None:
	"""A return has the classification and the rates of its invoice (LC 214/2025, art. 12, § 7º)."""
	if parts := get_returned_parts(doc):
		doc.br_ibs_cbs_charged = frappe.db.get_value(
			"Sales Invoice", doc.return_against, "br_ibs_cbs_charged"
		)
		for part in parts:
			set_amounts(part, bool(part.original.ibs_cbs_base), bool(part.original.simples_revenue))
		save_parts(doc, parts, PART_FIELDS)
		return
	invoice = (
		frappe.db.get_value("Sales Invoice", doc.return_against, (*RETURN_FIELDS, *BASE_FIELDS), as_dict=True)
		or frappe._dict()
	)
	doc.update({field: invoice.get(field) for field in RETURN_FIELDS})
	has_base, has_revenue = (bool(invoice.get(field)) for field in BASE_FIELDS)
	set_amounts(doc, has_base, has_revenue)


def set_classification(doc):
	"""Fill the classification and the operation indicator from the services, and return the former."""
	for field, default_field in DEFAULTS.items():
		set_default(doc, field, default_field)
	classification = None
	if doc.br_tax_classification:
		classification = frappe.get_cached_doc("BR Tax Classification", doc.br_tax_classification)
	doc.br_ibs_cbs_cst = classification.cst if classification else None
	return classification


def set_default(doc, field: str, default_field: str) -> None:
	"""The value of the services, when they have only one. A chosen value is kept."""
	values = {row.get(field) for row in doc.items if row.get("br_national_service")}
	default = values.pop() if len(values) == 1 else None
	if doc.get(field) in (None, "", doc.get(default_field)):
		doc.set(field, default)
	doc.set(default_field, default)


def get_rates(
	doc, company, classification, day, with_simples: bool = True
) -> tuple[dict[str, float] | None, dict[str, float] | None, list[str]]:
	"""Rates by field in the regular regime and in the Simples Nacional, and warnings about what was not
	calculated. None when there is nothing to calculate over."""
	standard = get_ibs_cbs_rates(day)
	doc.br_ibs_cbs_charged = int(bool(standard and standard.charged))
	situation = situation_from_crt(company.get("br_crt"))
	if day < FIRST_DATE or not situation:
		return None, None, []
	opted_for_regular = bool(company.get("br_ibs_cbs_regular_regime"))
	cbs_regime, ibs_regime = get_regimes(situation, opted_for_regular, standard)
	if not ibs_regime:
		return None, None, []

	both = _("The IBS and the CBS were not calculated: {0}.")
	if standard and not (classification and doc.br_operation_indicator):
		return (
			None,
			None,
			[
				_(
					"Choose the tax classification and the operation indicator, in the Item or in this invoice: the NFS-e requires both. Until then, the IBS and the CBS are not calculated."
				)
			],
		)
	values = get_classification_values(classification)
	indicator_in_nfse = bool(
		standard and frappe.get_cached_doc("BR Operation Indicator", doc.br_operation_indicator).nfse
	)
	if problem := get_problem(standard, values, indicator_in_nfse, day):
		return None, None, [both.format(get_reason(problem, doc, day))]

	regular = simples = None
	warnings = []
	mixed = cbs_regime != ibs_regime
	if ibs_regime == Regime.REGULAR:
		regular, reason = get_regular_rates(doc, values, standard, day, has_cbs=cbs_regime == Regime.REGULAR)
		if reason:
			warnings.append((_("The IBS was not calculated: {0}.") if mixed else both).format(reason))
	if with_simples and cbs_regime == Regime.IN_SIMPLES:
		simples, reason = get_simples_rates(doc, values, day, has_ibs=ibs_regime == Regime.IN_SIMPLES)
		if reason:
			warnings.append((_("The CBS was not calculated: {0}.") if mixed else both).format(reason))
	return regular, simples, warnings


def get_classification_values(classification) -> Classification | None:
	"""What the calculation needs from a `BR Tax Classification`."""
	if not classification:
		return None
	return Classification(
		cst=classification.cst,
		nfse=bool(classification.nfse),
		requires_taxation=bool(classification.requires_taxation),
		rate_type=classification.rate_type,
		ibs_reduction=flt(classification.ibs_reduction),
		cbs_reduction=flt(classification.cbs_reduction),
		simples_revenue=classification.simples_revenue,
		valid_from=getdate(classification.valid_from),
		valid_to=getdate(classification.valid_to) if classification.valid_to else None,
	)


def get_reason(problem: Problem, doc, day) -> str:
	classification = doc.br_tax_classification
	match problem:
		case Problem.NO_RATES:
			return _("there are no rates for {0}").format(formatdate(day))
		case Problem.CLASSIFICATION_NOT_IN_NFSE:
			return _("the classification {0} is not accepted in the NFS-e").format(classification)
		case Problem.INDICATOR_NOT_IN_NFSE:
			return _("the operation indicator {0} is not accepted in the NFS-e").format(
				doc.br_operation_indicator
			)
		case Problem.CLASSIFICATION_NOT_VALID:
			return _("the classification {0} is not valid on {1}").format(classification, formatdate(day))
		case Problem.OWN_RULES:
			return _("the classification {0} has its own rates or rules").format(classification)
		case Problem.PUBLIC_ADMINISTRATION:
			return _("sales to the public administration have reduced rates")
		case Problem.UNKNOWN_ISS:
			return _("the ISS, which is not part of the base, is unknown")
		case Problem.NOT_IN_SIMPLES:
			return _("the classification {0} is not allowed in Simples Nacional").format(classification)


def get_regular_rates(
	doc, classification: Classification, standard, day, has_cbs: bool
) -> tuple[dict[str, float] | None, str | None]:
	"""Rates of the regular regime by field, or why they are not known."""
	public_administration = doc.customer and frappe.db.get_value(
		"Customer", doc.customer, "br_public_administration"
	)
	rates, problem = calculate_regular_rates(
		classification,
		standard,
		has_cbs,
		to_public_administration=bool(public_administration),
		iss_is_known=not doc.flags.br_iss_is_unknown,
	)
	if not rates:
		return None, get_reason(problem, doc, day) if problem else None
	return {
		"br_cbs_rate": flt(rates.cbs, 6),
		"br_ibs_state_rate": flt(rates.ibs_state, 6),
		"br_ibs_municipal_rate": flt(rates.ibs_municipal, 6),
	}, None


def get_simples_rates(
	doc, classification: Classification, day, has_ibs: bool
) -> tuple[dict[str, float] | None, str | None]:
	"""Effective rates of the DAS. The reductions of the classification and of the sales to the public
	administration do not apply (LC 214/2025, art. 472)."""
	if not classification.allowed_in_simples:
		return None, get_reason(Problem.NOT_IN_SIMPLES, doc, day)
	if not classification.is_simples_revenue:
		return None, None
	if not classification.has_simples_rates:
		return {}, None
	annexes = {row.get("br_simples_annex") for row in doc.items if row.get("br_national_service")}
	rates, reason = get_document_rates(doc.company, annexes, day)
	if reason:
		return None, reason
	return {
		"br_simples_cbs_rate": rates["CBS"],
		"br_simples_ibs_rate": rates["IBS"] if has_ibs else 0,
	}, None


def set_amounts(doc, has_base: bool, has_revenue: bool) -> None:
	"""In the company currency. The base is the net total of the services without the ISS; the gross revenue
	of the Simples Nacional includes it."""
	services = sum(flt(row.base_net_amount) for row in doc.items if row.get("br_national_service"))
	base = get_regular_base(services, flt(doc.get("br_iss_amount")))
	doc.br_ibs_cbs_base = flt(base, doc.precision("br_ibs_cbs_base")) if has_base else 0
	doc.br_simples_revenue = flt(services, doc.precision("br_simples_revenue")) if has_revenue else 0
	for fields, value in ((AMOUNTS, doc.br_ibs_cbs_base), (SIMPLES_AMOUNTS, doc.br_simples_revenue)):
		for rate_field, amount_field in fields.items():
			amount = calculate_amount(value, flt(doc.get(rate_field)))
			doc.set(amount_field, round_amount(amount, doc.precision(amount_field)))
