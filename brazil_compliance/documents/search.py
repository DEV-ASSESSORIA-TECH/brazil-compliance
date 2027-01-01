"""Search of Customer and Supplier by CPF or CNPJ, typed with or without separators."""

import frappe
from frappe import _
from frappe.desk import search as native_search

from brazil_compliance.core.formats.tax_id import get_search_forms, normalize, show_as_typed

PARTIES = ("Customer", "Supplier")
# The root of a CNPJ. With less, any number typed in the search bar would list customers.
MIN_LENGTH_IN_SEARCH_BAR = 8
MAX_RESULTS = 5
# Default of the Frappe method.
PAGE_LENGTH = 10
# "Search for ..." of the framework has 100.
RESULT_INDEX = 110


@frappe.whitelist()
def search_link(doctype: str, txt: str, **kwargs) -> list[dict]:
	"""Replaces the Frappe method, which compares the text typed with the tax ID stored, with separators. It still
	makes every search, once for each form of the tax ID."""
	# `frappe.call` drops the arguments of the request that the method does not have.
	forms = get_search_forms(txt) if doctype in PARTIES else []
	if not forms:
		return frappe.call(native_search.search_link, doctype=doctype, txt=txt, **kwargs)

	start = frappe.cint(kwargs.get("start"))
	# Zero is no limit, as in the Frappe method.
	length = frappe.cint(kwargs.get("page_length", PAGE_LENGTH))
	end = start + length if length > 0 else None
	# The page is of the joined results, so each search starts from the first one and keeps its order.
	kwargs.update(start=0, page_length=end or 0, keep_order=True)
	results = {}
	for text in dict.fromkeys([txt, *forms]):
		for row in frappe.call(native_search.search_link, doctype=doctype, txt=text, **kwargs):
			results.setdefault(row["value"], row)
	return show_typed_tax_id(doctype, txt, list(results.values())[start:end])


def show_typed_tax_id(doctype: str, txt: str, rows: list[dict]) -> list[dict]:
	"""The link fields only accept `Enter` and `Tab` when the result has the text typed."""
	tax_ids = dict(
		frappe.get_all(
			doctype, {"name": ["in", [row["value"] for row in rows]]}, ["name", "tax_id"], as_list=True
		)
	)
	for row in rows:
		tax_id, description = tax_ids.get(row["value"]), row.get("description") or ""
		if tax_id and not any(
			txt.strip().lower() in str(text).lower() for text in (row["value"], row.get("label"), description)
		):
			row["description"] = description.replace(tax_id, show_as_typed(tax_id, txt))
	return rows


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
