"""Remove the codes of a service that an Item kept, in a hidden section, after it became goods."""

import frappe

from brazil_compliance.tables.services import ITEM_FIELDS


def execute():
	for item in frappe.get_all("Item", {"is_stock_item": 1}, ["name", *ITEM_FIELDS]):
		values = {field: None for field in ITEM_FIELDS if item.get(field)}
		if "br_has_inss_withholding" in values:
			values["br_has_inss_withholding"] = 0
		if values:
			frappe.db.set_value("Item", item.name, values, update_modified=False)
