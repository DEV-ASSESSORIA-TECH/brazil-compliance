"""Brazilian addresses: UF, CEP and IBGE municipality code."""

import frappe
from frappe import _

from brazil_compliance.core.formats.address import (
	fold,
	format_cep,
	normalize_ibge_municipality_code,
	normalize_state,
)


def validate_ibge_municipality_code(doc, uf: str | None = None, city: str | None = None) -> None:
	"""Normalize the IBGE code and check its municipality and optional state and city."""
	if not doc.get("br_ibge_municipality_code"):
		return
	code = normalize_ibge_municipality_code(doc.br_ibge_municipality_code)
	if not code:
		frappe.throw(
			_("{0} is not a valid IBGE municipality code").format(frappe.bold(doc.br_ibge_municipality_code)),
			title=_("Invalid IBGE Municipality Code"),
		)
	municipality = frappe.db.get_value("BR Municipality", code, ["municipality_name", "state"], as_dict=True)
	if not municipality:
		frappe.throw(
			_("IBGE municipality code {0} does not exist in the municipality catalog").format(
				frappe.bold(code)
			),
			title=_("Invalid IBGE Municipality Code"),
		)
	if uf and municipality.state != uf:
		frappe.throw(
			_("IBGE municipality code {0} belongs to {1}, not to {2}").format(
				frappe.bold(code), municipality.state, uf
			),
			title=_("Invalid IBGE Municipality Code"),
		)
	normalized_city = fold(city or "")
	if normalized_city and normalized_city != fold(municipality.municipality_name):
		frappe.throw(
			_("City {0} does not match IBGE municipality {1}").format(
				frappe.bold(city), frappe.bold(municipality.municipality_name)
			),
			title=_("Invalid IBGE Municipality Code"),
		)
	doc.br_ibge_municipality_code = code


def find_ibge_municipality_code(uf: str | None, city: str | None) -> str | None:
	"""Code of the municipality with this name in the state, whatever its case and accents."""
	if not uf or not city:
		return None
	name = fold(city)
	for municipality in frappe.get_all(
		"BR Municipality", filters={"state": uf}, fields=["name", "municipality_name"], limit=0
	):
		if fold(municipality.municipality_name) == name:
			return municipality.name
	return None


def validate_address(doc, method=None):
	"""`validate` hook for Address. Applies only to addresses in Brazil; empty fields are not checked,
	but the IBGE code is filled in from the state and city."""
	if doc.get("country") != "Brazil":
		return

	if doc.get("state"):
		uf = normalize_state(doc.state)
		if not uf:
			frappe.throw(
				_("{0} is not a Brazilian state").format(frappe.bold(doc.state)), title=_("Invalid State")
			)
		doc.state = uf

	if doc.get("pincode"):
		cep = format_cep(doc.pincode)
		if not cep:
			frappe.throw(
				_("{0} is not a valid CEP: it must have 8 digits").format(frappe.bold(doc.pincode)),
				title=_("Invalid CEP"),
			)
		doc.pincode = cep

	if not doc.get("br_ibge_municipality_code"):
		doc.br_ibge_municipality_code = find_ibge_municipality_code(doc.get("state"), doc.get("city"))
	validate_ibge_municipality_code(doc, doc.get("state"), doc.get("city"))
	warn_unknown_municipality(doc)


def warn_unknown_municipality(doc) -> None:
	"""The municipality decides the ISS. Other apps and imports save addresses without it, so it is a warning."""
	if doc.br_ibge_municipality_code or not (doc.get("city") or doc.get("state")):
		return
	if not doc.get("state"):
		message = _("Fill in the state of the address: without it, the municipality is not identified")
	else:
		message = _("Municipality {0} was not found in {1}. Check its name: it decides the ISS").format(
			frappe.bold(frappe.utils.escape_html(doc.get("city") or "")), doc.state
		)
	frappe.msgprint(message, title=_("Municipality Not Identified"), indicator="orange", alert=True)
