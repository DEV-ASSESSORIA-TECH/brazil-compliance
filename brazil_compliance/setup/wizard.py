"""Registration data and address of the first Company, asked by the steps of `public/js/setup_wizard.js`.

ERPNext creates the company in its own stage of the setup wizard; this app completes it afterwards.
The keys of the wizard are the fields of each DocType with a prefix: every step shares the same object,
which already has an `email`.
"""

import frappe
from frappe import _
from frappe.utils import validate_email_address

from brazil_compliance.setup import chart_of_accounts
from brazil_compliance.validators.address import validate_address
from brazil_compliance.validators.company import validate_company
from brazil_compliance.validators.phone import validate_phones
from brazil_compliance.validators.state_registration import validate_state_registration
from brazil_compliance.validators.tax_id import validate_tax_id

COMPANY_PREFIX = "br_company_"
ADDRESS_PREFIX = "br_address_"
COMPANY_FIELDS = (
	"tax_id",
	"br_legal_name",
	"br_trade_name",
	"date_of_establishment",
	"br_crt",
	"br_tax_regime",
	"br_state_registration",
	"br_taxpayer_indicator",
	"br_municipal_registration",
	"phone_no",
	"email",
	"br_main_cnae",
	"br_lookup_source",
	"br_lookup_date",
	*chart_of_accounts.ACTIVITY_FIELDS,
)
SECONDARY_CNAES = f"{COMPANY_PREFIX}br_secondary_cnaes"
ADDRESS_FIELDS = (
	"pincode",
	"address_line1",
	"br_address_number",
	"address_line2",
	"br_neighborhood",
	"city",
	"state",
	"br_ibge_municipality_code",
	"br_lookup_source",
	"br_lookup_date",
)
REQUIRED_ADDRESS_FIELDS = {"address_line1": "Street", "city": "Municipality", "state": "State"}


def complete_company(args) -> None:
	"""`setup_wizard_complete` hook: fill in the company that ERPNext has just created."""
	args = frappe._dict(args or {})
	if args.country != "Brazil" or not args.company_name:
		return
	name = frappe.db.get_value("Company", {"company_name": args.company_name})
	values, address = get_company_values(args), get_address(args)
	if not name:
		return
	company = frappe.get_doc("Company", name)
	# Created before its activities were known, only with the common accounts.
	has_activities = bool(chart_of_accounts.get_activities(company))
	company.update(values)
	chart_of_accounts.fill_activities(company)
	if not (values or address) and has_activities == bool(chart_of_accounts.get_activities(company)):
		return

	if address:
		# Saved first: its state validates the State Registration of the company.
		address.address_title = args.company_name
		address.append("links", {"link_doctype": "Company", "link_name": name})
		address.flags.ignore_permissions = True
		address.insert()
		company.br_ibge_municipality_code = address.br_ibge_municipality_code

	# The accounts chosen without the activities were not the choice of anyone.
	company.flags.replace_default_accounts = not has_activities
	company.flags.ignore_permissions = True
	company.save()


@frappe.whitelist(methods=["POST"])
def check_step(step: str, values: str | dict) -> None:
	"""Refuse invalid data while its step is still open: an error at the end undoes the whole setup."""
	frappe.only_for("System Manager")
	args = frappe._dict(frappe.parse_json(values))
	company = frappe.new_doc("Company", country="Brazil")
	company.update(get_company_values(args))
	address = get_address(args)

	if step == "address" and address:
		missing = [_(label) for field, label in REQUIRED_ADDRESS_FIELDS.items() if not address.get(field)]
		if missing:
			frappe.throw(
				_("Fill in {0}, or clear the address to add it later").format(
					frappe.bold(", ".join(missing))
				),
				title=_("Incomplete Address"),
			)
		validate_address(address)
	# The address found with the CNPJ already tells the state in the first step.
	company.br_ibge_municipality_code = address.br_ibge_municipality_code if address else None

	validate_phones(company)
	if company.email:
		validate_email_address(company.email, throw=True)
	validate_tax_id(company)
	if step == "company" and not chart_of_accounts.get_activities(company):
		frappe.throw(_("Choose at least one activity of the company"), title=_("Missing Activity"))
	# Told once, in its own step.
	company.flags.ignore_missing_crt = step != "company"
	validate_company(company)
	if company.br_ibge_municipality_code or step == "address":
		if step == "address" and company.br_state_registration and not address:
			frappe.throw(
				_("Fill in the address to validate the State Registration, or clear the registration"),
				title=_("Invalid State Registration"),
			)
		validate_state_registration(company)


def get_company_values(args) -> dict:
	values = {field: args.get(f"{COMPANY_PREFIX}{field}") for field in COMPANY_FIELDS}
	values = {field: value for field, value in values.items() if value}
	if codes := args.get(SECONDARY_CNAES):
		values["br_secondary_cnaes"] = [{"cnae": code} for code in codes.split(";")]
	return values


def get_address(args):
	"""The new Address, or None when the user left it empty."""
	values = {field: args.get(f"{ADDRESS_PREFIX}{field}") for field in ADDRESS_FIELDS}
	typed = [value for field, value in values.items() if value and not field.startswith("br_lookup")]
	if not typed:
		return None
	return frappe.new_doc(
		"Address",
		**values,
		address_type="Billing",
		country="Brazil",
		phone=args.get(f"{COMPANY_PREFIX}phone_no"),
		email_id=args.get(f"{COMPANY_PREFIX}email"),
		is_primary_address=1,
		is_shipping_address=1,
	)
