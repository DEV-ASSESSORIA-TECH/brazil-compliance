"""Let the manifest create the current order of the Company fields, unless the site has its own.

The `default` policy keeps the order that a previous version of this app created. It is removed here only
while it is exactly that one; `after_migrate` then creates the order of the manifest.
"""

import hashlib
import json

import frappe

# SHA-256 of the orders shipped since the app has its current name.
SHIPPED = {
	"adbe48ba5f925126ad33df4bb362f41d93c4b88aefd564719256b4435b9a2733",  # 0.12.0
	"83e1917c1680562e64c1afaeba6a03bcacacc626b7459a85658b953184a85204",  # 0.14.0
	"9ec96955ac0cb37257ad403996c85de63a0015595a43dd0dbbb557742472b585",  # 0.15.0
	"6a66ec5e9f3ee16db5500dadef5d977c90995a2f1c832e1a84122a24c32dcc7d",  # 0.16.0
}


def execute():
	filters = {"doctype_or_field": "DocType", "doc_type": "Company", "property": "field_order"}
	for name, value in frappe.get_all("Property Setter", filters, ["name", "value"], as_list=True):
		if is_shipped(value):
			frappe.delete_doc("Property Setter", name, ignore_permissions=True)


def is_shipped(value: str) -> bool:
	return hashlib.sha256(json.dumps(json.loads(value)).encode()).hexdigest() in SHIPPED
