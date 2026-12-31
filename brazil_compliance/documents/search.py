"""Search of Customer and Supplier by CPF or CNPJ, typed with or without separators."""

import frappe
from frappe import _
from frappe.desk import search as native_search

from brazil_compliance.core.formats.tax_id import get_search_forms, normalize

PARTIES = ("Customer", "Supplier")
# The root of a CNPJ. With less, any number typed in the search bar would list customers.
MIN_LENGTH_IN_SEARCH_BAR = 8
MAX_RESULTS = 5
# "Search for ..." of the framework has 100.
RESULT_INDEX = 110


@frappe.whitelist()
def search_link(doctype: str, txt: str, **kwargs) -> list[dict]:
	"""Replaces the Frappe method, which compares the text typed with the tax ID stored, with separators. It still
	makes every search, once for each form of the tax ID."""
	forms = get_search_forms(txt) if doctype in PARTIES else []
	results = {}
	for text in dict.fromkeys([txt, *forms]):
		# `frappe.call` drops the arguments of the request that the method does not have.
		for row in frappe.call(native_search.search_link, doctype=doctype, txt=text, **kwargs):
			results.setdefault(row["value"], row)
	rows = list(results.values())
	return rows[: frappe.cint(kwargs.get("page_length")) or None] if forms else rows


def search_tax_id(txt: str) -> list[dict]:
	"""`awesomebar_search` hook: the full text search of Frappe splits a CNPJ, and `0001` is in almost all of them."""
	forms = get_search_forms(txt)
	if not forms or len(normalize(txt)) < MIN_LENGTH_IN_SEARCH_BAR:
		return []
	results = []
	for doctype in PARTIES:
		if not frappe.has_permission(doctype, "read"):
			continue
		title = f"{doctype.lower()}_name"
		for row in frappe.get_list(
			doctype,
			or_filters=[["tax_id", "like", f"{form}%"] for form in forms],
			fields=["name", "tax_id", title],
			order_by="tax_id, name",
			limit=MAX_RESULTS,
		):
			results.append(
				{
					"label": row[title] or row.name,
					# The search bar removes results with the same value.
					"value": f"{_(doctype)} {row.name}",
					"description": f"{_(doctype)} - {row.tax_id}",
					"route": ["Form", doctype, row.name],
					"index": RESULT_INDEX,
				}
			)
	return results
