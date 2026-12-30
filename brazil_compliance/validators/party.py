"""Customer and Supplier: billing currency of a new record in Brazil."""

import frappe

from brazil_compliance.setup.company import CURRENCY
from brazil_compliance.validators.tax_id import get_country


def set_default_currency(doc, method=None):
	"""`before_validate` hook for Customer and Supplier. A Customer without an address, and a Supplier without a
	country, are in the country of the site. The price list stays empty, to follow the default one."""
	if not doc.is_new() or doc.get("default_currency") or doc.flags.ignore_validate:
		return
	if (get_country(doc) or frappe.db.get_default("country")) == "Brazil":
		doc.default_currency = CURRENCY
