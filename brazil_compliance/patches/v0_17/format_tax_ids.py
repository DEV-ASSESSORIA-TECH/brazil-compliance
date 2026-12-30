"""Format the valid CPFs and CNPJs that a Customer or Supplier received while its country was unknown."""

import frappe

from brazil_compliance.core.formats.tax_id import format_tax_id, is_valid_cnpj, is_valid_cpf
from brazil_compliance.validators.tax_id import get_country


def execute():
	for doctype in ("Customer", "Supplier"):
		for party in frappe.get_all(doctype, {"tax_id": ["is", "set"]}, ["name", "tax_id"]):
			tax_id = format_tax_id(party.tax_id)
			if tax_id == party.tax_id or not (is_valid_cpf(tax_id) or is_valid_cnpj(tax_id)):
				continue
			if get_country(frappe.get_doc(doctype, party.name)) in (None, "", "Brazil"):
				frappe.db.set_value(doctype, party.name, "tax_id", tax_id, update_modified=False)
