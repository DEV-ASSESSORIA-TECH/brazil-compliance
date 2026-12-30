"""CPF or CNPJ in `tax_id`: validation and stored format."""

import frappe
from frappe import _

from brazil_compliance.core.formats.tax_id import format_tax_id, is_valid_cnpj, is_valid_cpf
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
		if not country:
			return
		frappe.throw(
			_("{0} is not a valid CPF or CNPJ").format(frappe.bold(doc.tax_id)), title=_("Invalid Tax ID")
		)

	doc.tax_id = format_tax_id(doc.tax_id)
