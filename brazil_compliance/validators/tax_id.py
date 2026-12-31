"""CPF or CNPJ in `tax_id`: validation and stored format."""

import frappe
from frappe import _

from brazil_compliance.core.formats.tax_id import format_tax_id, is_valid_cnpj, is_valid_cpf, normalize
from brazil_compliance.validators.customer import get_customer_address


def get_country(doc) -> str | None:
	"""Country that decides whether the tax ID is Brazilian.

	Company and Supplier have a `country` field. Customer has none, so its address decides.
	"""
	if doc.doctype != "Customer":
		return doc.get("country")
	address = get_customer_address(doc)
	return address.country if address else None


def validate_tax_id(doc, method=None):
	"""`validate` hook for Company, Customer and Supplier.

	A Brazilian record (see `get_country`) must have a valid CPF or CNPJ, when it has a tax ID.
	Valid values are stored formatted, also while the country is unknown.
	"""
	country = get_country(doc)
	if not doc.get("tax_id") or country not in (None, "", "Brazil"):
		return

	if not (is_valid_cpf(doc.tax_id) or is_valid_cnpj(doc.tax_id)):
		message = _("{0} is not a valid CPF or CNPJ").format(frappe.bold(get_typed_tax_id(doc.tax_id)))
		if not country:
			# A customer without an address can be of another country.
			if len(normalize(doc.tax_id)) in (11, 14):
				frappe.msgprint(message, title=_("Invalid Tax ID"), indicator="orange")
			return
		frappe.throw(message, title=_("Invalid Tax ID"))

	doc.tax_id = format_tax_id(doc.tax_id)


def get_typed_tax_id(tax_id: str) -> str:
	"""11 digits are a CPF, even when the form showed them with the separators of a CNPJ."""
	digits = normalize(tax_id)
	if len(digits) == 11 and digits.isdigit():
		return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"
	return frappe.utils.escape_html(tax_id)
