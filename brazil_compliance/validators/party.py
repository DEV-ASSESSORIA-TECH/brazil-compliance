"""Customer and Supplier: billing currency of a new record in Brazil, and warnings about its CPF or CNPJ."""

import frappe
from frappe import _
from frappe.utils import get_link_to_form

from brazil_compliance.core.formats.tax_id import is_valid_cnpj, is_valid_cpf
from brazil_compliance.setup.company import CURRENCY
from brazil_compliance.validators.tax_id import get_country


def set_default_currency(doc, method=None):
	"""`before_validate` hook for Customer and Supplier. A Customer without an address, and a Supplier without a
	country, are in the country of the site. The price list stays empty, to follow the default one."""
	if not doc.is_new() or doc.get("default_currency") or doc.flags.ignore_validate:
		return
	if (get_country(doc) or frappe.db.get_default("country")) == "Brazil":
		doc.default_currency = CURRENCY


def warn_duplicate_tax_id(doc, method=None):
	"""`validate` hook for Customer and Supplier, after `validate_tax_id` formats the number. Never blocks: the
	same company can have more than one record on purpose."""
	if not (is_valid_cpf(doc.get("tax_id")) or is_valid_cnpj(doc.get("tax_id"))):
		return
	if not doc.is_new() and not doc.has_value_changed("tax_id"):
		return
	if not frappe.has_permission(doc.doctype, "read"):
		return
	# Only what the user can read.
	others = frappe.get_list(
		doc.doctype, {"tax_id": doc.tax_id, "name": ["!=", doc.name or ""]}, pluck="name", limit=3
	)
	if others:
		frappe.msgprint(
			_("{0} is already in {1}").format(
				frappe.bold(doc.tax_id),
				", ".join(get_link_to_form(doc.doctype, other) for other in others),
			),
			title=_("Repeated CPF or CNPJ"),
			indicator="orange",
		)


def warn_tax_id_of_other_type(doc, method=None):
	"""`validate` hook for Customer and Supplier. The type decides what the form asks for and what is withheld."""
	is_individual = doc.get(f"{doc.doctype.lower()}_type") == "Individual"
	if get_country(doc) not in (None, "", "Brazil"):
		return
	if is_individual and is_valid_cnpj(doc.get("tax_id")):
		message = _("This record has a CNPJ, but its type is Individual. Change the type to Company")
	elif not is_individual and is_valid_cpf(doc.get("tax_id")):
		message = _("This record has a CPF, but its type is not Individual. Change the type to Individual")
	else:
		return
	frappe.msgprint(message, title=_("Check the Type"), indicator="orange", alert=True)
