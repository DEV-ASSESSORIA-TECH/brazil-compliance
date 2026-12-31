"""Add the abbreviation of the company to the title of the months of the Simples Nacional."""

import frappe

from brazil_compliance.simples.months import DOCTYPE, format_month


def execute():
	abbreviations = dict(frappe.get_all("Company", fields=["name", "abbr"], as_list=True))
	for month in frappe.get_all(DOCTYPE, fields=["name", "company", "period", "title"]):
		title = f"{format_month(month.period)} - {abbreviations.get(month.company)}"
		if title != month.title:
			frappe.db.set_value(DOCTYPE, month.name, "title", title, update_modified=False)
