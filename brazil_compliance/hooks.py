app_name = "brazil_compliance"
app_title = "Brazil Compliance"
app_publisher = "ASSESSORIA TECNOLOGIA E GESTÃO"
app_description = "Brazilian localization for ERPNext"
app_email = "contato@assessoriatech.com"
app_license = "gpl-3.0"

required_apps = ["frappe/erpnext"]

# frappe_provisioning is a Python dependency (pyproject.toml), not a required app.
after_install = [
	"brazil_compliance.setup.provisioning.apply",
	"brazil_compliance.documents.printing.set_default_print_format",
	"brazil_compliance.setup.site_defaults.set_site_defaults",
	"brazil_compliance.setup.site_defaults.unset_default_tax_templates",
]
after_migrate = ["brazil_compliance.setup.provisioning.apply", "brazil_compliance.setup.menu.sync_menu"]

# Other apps add items to the BR menu with the `brazil_menu_items` hook. These also run for this app.
after_app_install = "brazil_compliance.setup.menu.sync_menu"
after_app_uninstall = "brazil_compliance.setup.menu.sync_menu_after_uninstall"

# Search in every link field: the municipality with the exact name first, and codes with their separators.
standard_queries = {
	"BR Municipality": "brazil_compliance.tables.municipalities.search_municipalities",
	"BR Tax Classification": "brazil_compliance.tables.catalog.search_titles",
	"BR Operation Indicator": "brazil_compliance.tables.catalog.search_titles",
}

# Ctrl+K.
awesomebar_search = ["brazil_compliance.documents.search.search_tax_id"]

# Steps of the setup wizard for a first company in Brazil, and what they fill in after ERPNext creates it.
setup_wizard_requires = "/assets/brazil_compliance/js/setup_wizard.js"
setup_wizard_complete = "brazil_compliance.setup.wizard.complete_company"

# ERPNext only lists and shows the charts of accounts of its own folder, and Frappe finds a CPF or CNPJ only with
# its separators.
override_whitelisted_methods = {
	"frappe.desk.search.search_link": "brazil_compliance.documents.search.search_link",
	"erpnext.accounts.doctype.account.chart_of_accounts.chart_of_accounts.get_charts_for_country": "brazil_compliance.setup.chart_of_accounts.get_charts_for_country",
	"erpnext.accounts.doctype.chart_of_accounts_importer.chart_of_accounts_importer.import_coa": "brazil_compliance.setup.chart_of_accounts.import_coa",
	"erpnext.accounts.utils.get_coa": "brazil_compliance.setup.chart_of_accounts.get_coa",
}

provisioning_manifests = ["manifests"]

# DocTypes the manifests may create with the `document` resource type.
# Property Setter: only for `field_order`, which the `property_setter` type does not accept.
provisioning_document_doctypes = ["Address Template", "Property Setter"]

# Icon of the app in the ERPNext rail, where `dock/` mounts it.
app_include_icons = ["/assets/brazil_compliance/icons/icons.svg"]

# Available in print formats and other Jinja templates.
jinja = {
	"methods": [
		"brazil_compliance.documents.legal_name.get_legal_name",
		"brazil_compliance.documents.printing.get_amount_in_words",
	]
}

# Lookups and the creation dialogs of Address, Customer, Supplier and BR ISS Rate Import.
app_include_js = "brazil_compliance.bundle.js"
app_include_css = "brazil_compliance.bundle.css"

# The lookup buttons are shown when lookups are enabled in BR Lookup Settings.
extend_bootinfo = "brazil_compliance.lookups.set_bootinfo"
doctype_js = {
	"Address": "public/js/address.js",
	"Company": ["public/js/cnpj_form.js", "public/js/company.js"],
	"Customer": ["public/js/cnpj_form.js", "public/js/customer.js"],
	"Item": "public/js/item.js",
	"Sales Invoice": "public/js/sales_invoice.js",
	"Supplier": "public/js/cnpj_form.js",
}
doctype_list_js = {"Customer": "public/js/party_list.js", "Supplier": "public/js/party_list.js"}

doc_events = {
	"Company": {
		"onload": "brazil_compliance.setup.site_defaults.set_address_columns",
		"before_validate": [
			"brazil_compliance.setup.company.set_defaults",
			"brazil_compliance.validators.phone.validate_phones",
		],
		"validate": [
			"brazil_compliance.validators.tax_id.validate_tax_id",
			"brazil_compliance.validators.state_registration.validate_state_registration",
			"brazil_compliance.validators.legal_name.warn_missing_legal_name",
			"brazil_compliance.validators.cnae.validate_cnaes",
			"brazil_compliance.lookups.cnpj.clear_outdated_lookup",
			"brazil_compliance.validators.company.validate_company",
			"brazil_compliance.simples.months.validate_cnpj_root",
		],
		"after_insert": "brazil_compliance.setup.chart_of_accounts.create_chart",
		"on_update": "brazil_compliance.setup.company.set_up_company",
	},
	"Address": {
		"before_validate": "brazil_compliance.validators.phone.validate_phones",
		"validate": "brazil_compliance.validators.address.validate_address",
	},
	"Contact": {"before_validate": "brazil_compliance.validators.phone.validate_contact_phones"},
	"Item": {
		"validate": [
			"brazil_compliance.tables.services.clear_service_fields",
			"brazil_compliance.tables.services.set_service_item",
		]
	},
	"Lead": {"before_validate": "brazil_compliance.validators.phone.validate_phones"},
	"Sales Taxes and Charges Template": {
		"before_insert": "brazil_compliance.setup.company.unset_default_template"
	},
	"Purchase Taxes and Charges Template": {
		"before_insert": "brazil_compliance.setup.company.unset_default_template"
	},
	"Sales Invoice": {
		"before_validate": [
			"brazil_compliance.validators.withholdings.add_tax_rows",
			"brazil_compliance.validators.service_taxes.restore_tax_rows",
			"brazil_compliance.validators.iss.set_simples_withholding",
			"brazil_compliance.validators.ibs_cbs.set_tax_rates",
			"brazil_compliance.validators.service_taxes.set_tax_rows",
			"brazil_compliance.validators.withholdings.set_added_iss_rows",
			"brazil_compliance.validators.withholdings.set_tax_rates",
		],
		"validate": [
			"brazil_compliance.validators.iss.validate_iss",
			"brazil_compliance.validators.ibs_cbs.validate_ibs_cbs",
			"brazil_compliance.validators.withholdings.validate_withholdings",
		],
	},
	"Purchase Invoice": {
		"before_validate": [
			"brazil_compliance.validators.withholdings.add_tax_rows",
			"brazil_compliance.validators.purchase_iss.set_tax_row",
			"brazil_compliance.validators.withholdings.set_tax_rates",
		],
		"validate": "brazil_compliance.validators.withholdings.validate_withholdings",
	},
	"Customer": {
		"before_validate": [
			"brazil_compliance.validators.phone.validate_party_phone",
			"brazil_compliance.validators.party.set_default_currency",
		],
		"validate": [
			"brazil_compliance.validators.customer.warn_missing_address",
			"brazil_compliance.validators.tax_id.validate_tax_id",
			"brazil_compliance.validators.party.warn_duplicate_tax_id",
			"brazil_compliance.validators.party.warn_tax_id_of_other_type",
			"brazil_compliance.validators.state_registration.validate_state_registration",
			"brazil_compliance.validators.legal_name.warn_missing_legal_name",
			"brazil_compliance.validators.cnae.validate_cnaes",
			"brazil_compliance.lookups.cnpj.clear_outdated_lookup",
			"brazil_compliance.validators.cnpj_registration.validate_registration",
		],
		"on_update": "brazil_compliance.validators.cnpj_registration.link_branches",
	},
	"Supplier": {
		"before_validate": [
			"brazil_compliance.validators.phone.validate_party_phone",
			"brazil_compliance.validators.party.set_default_currency",
		],
		"validate": [
			"brazil_compliance.validators.tax_id.validate_tax_id",
			"brazil_compliance.validators.party.warn_duplicate_tax_id",
			"brazil_compliance.validators.party.warn_tax_id_of_other_type",
			"brazil_compliance.validators.state_registration.validate_state_registration",
			"brazil_compliance.validators.legal_name.warn_missing_legal_name",
			"brazil_compliance.validators.cnae.validate_cnaes",
			"brazil_compliance.lookups.cnpj.clear_outdated_lookup",
		],
		"on_update": "brazil_compliance.documents.addresses.sync_supplier_address",
	},
}

scheduler_events = {"daily_long": ["brazil_compliance.simples.alerts.notify"]}
