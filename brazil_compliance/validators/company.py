"""Company: tax regime consistent with the CRT and IBGE municipality code."""

import frappe
from frappe import _

from brazil_compliance.core.taxes.simples import NOT_OPTED, situation_from_crt
from brazil_compliance.validators.address import validate_ibge_municipality_code
from brazil_compliance.validators.withholdings import TAX_ACCOUNTS as WITHHOLDING_ACCOUNTS

# Value of the Select `br_tax_regime`.
SIMPLES_NACIONAL = "Simples Nacional"
TAX_ACCOUNTS = (
	"br_iss_expense_account",
	"br_iss_payable_account",
	"br_cbs_payable_account",
	"br_ibs_payable_account",
	*WITHHOLDING_ACCOUNTS,
)


def validate_tax_regime(doc) -> None:
	"""A Simples Nacional CRT sets the regime; CRT 3 requires Lucro Presumido or Lucro Real."""
	situation = situation_from_crt(doc.get("br_crt"))
	if not situation:
		return
	if situation.option != NOT_OPTED:
		doc.br_tax_regime = SIMPLES_NACIONAL
	elif doc.get("br_tax_regime") in (None, "", SIMPLES_NACIONAL):
		frappe.throw(
			_("With CRT {0}, the tax regime must be Lucro Presumido or Lucro Real").format(
				frappe.bold(doc.br_crt)
			),
			title=_("Invalid Tax Regime"),
		)


def warn_missing_crt(doc) -> None:
	"""Without it the invoices are not checked, and nothing is withheld. ERPNext creates the first company before
	the setup wizard fills it in."""
	if (
		doc.get("br_crt")
		or doc.flags.ignore_missing_crt
		or (frappe.flags.in_setup_wizard and doc.is_new() and doc.get("company_name"))
	):
		return
	frappe.msgprint(
		_("Fill in the CRT: without it, the taxes of the invoices are not calculated or checked"),
		title=_("Missing CRT"),
		indicator="orange",
		alert=True,
	)


def validate_tax_accounts(doc) -> None:
	for field in TAX_ACCOUNTS:
		account = doc.get(field)
		if account and frappe.db.get_value("Account", account, ["company", "is_group"]) != (doc.name, 0):
			frappe.throw(
				_("{0} must be an account of {1} that is not a group").format(
					frappe.bold(_(doc.meta.get_label(field))), frappe.bold(doc.name)
				),
				title=_("Invalid Account"),
			)


def validate_company(doc, method=None):
	"""`validate` hook for Company. Applies only to companies in Brazil."""
	if doc.get("country") != "Brazil":
		return
	validate_tax_regime(doc)
	warn_missing_crt(doc)
	validate_ibge_municipality_code(doc)
	validate_tax_accounts(doc)
