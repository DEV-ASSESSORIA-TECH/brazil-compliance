"""Simples Nacional situation of a Company, derived from its CRT."""

import frappe

from brazil_compliance.core.taxes.simples import SimplesNacionalSituation, situation_from_crt


def get_simples_nacional_situation(company: str) -> SimplesNacionalSituation | None:
	"""Situation of `company`; None when it has no CRT. The caller checks permissions."""
	return situation_from_crt(frappe.db.get_value("Company", company, "br_crt"))
