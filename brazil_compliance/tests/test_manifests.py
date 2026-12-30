import hashlib
import json
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from brazil_compliance.patches.v0_17.reset_company_field_order import execute as reset_company_field_order
from brazil_compliance.setup import provisioning

FIELDS = {
	"Account": ["br_chart_code"],
	"Company": [
		"br_lookup_source",
		"br_lookup_date",
		"br_main_cnae",
		"br_secondary_cnaes",
		"br_legal_name",
		"br_trade_name",
		"br_municipal_registration",
		"br_state_registration",
		"br_taxpayer_indicator",
		"br_crt",
		"br_tax_regime",
		"br_ibge_municipality_code",
		"br_special_tax_regime",
		"br_ibs_cbs_regular_regime",
		"br_iss_expense_account",
		"br_iss_payable_account",
		"br_cbs_payable_account",
		"br_ibs_payable_account",
		"br_irrf_recoverable_account",
		"br_pis_recoverable_account",
		"br_cofins_recoverable_account",
		"br_csll_recoverable_account",
		"br_inss_recoverable_account",
		"br_irrf_payable_account",
		"br_social_contributions_payable_account",
		"br_inss_payable_account",
		"br_lookup_cnpj",
	],
	"Sales Invoice": [
		"br_iss_section",
		"br_iss_taxation",
		"br_service_municipality",
		"br_default_service_municipality",
		"br_iss_municipality",
		"br_iss_suspension",
		"br_iss_suspension_process",
		"br_iss_withheld",
		"br_iss_rate",
		"br_iss_rate_from_table",
		"br_iss_base",
		"br_iss_amount",
		"br_tax_classification",
		"br_default_tax_classification",
		"br_ibs_cbs_cst",
		"br_operation_indicator",
		"br_default_operation_indicator",
		"br_ibs_cbs_charged",
		"br_ibs_cbs_base",
		"br_cbs_rate",
		"br_cbs_amount",
		"br_ibs_state_rate",
		"br_ibs_state_amount",
		"br_ibs_municipal_rate",
		"br_ibs_municipal_amount",
		"br_simples_revenue",
		"br_simples_cbs_rate",
		"br_simples_cbs_amount",
		"br_simples_ibs_rate",
		"br_simples_ibs_amount",
		"br_irrf_waived",
		"br_social_contributions_waived",
		"br_inss_waived",
		"br_inss_deductions",
		"br_withholding_base",
		"br_inss_base",
		"br_irrf_withheld_rate",
		"br_irrf_withheld_amount",
		"br_pis_withheld_rate",
		"br_pis_withheld_amount",
		"br_cofins_withheld_rate",
		"br_cofins_withheld_amount",
		"br_csll_withheld_rate",
		"br_csll_withheld_amount",
		"br_inss_withheld_rate",
		"br_inss_withheld_amount",
	],
	"Sales Invoice Item": [
		"br_national_service",
		"br_simples_annex",
		"br_tax_classification",
		"br_operation_indicator",
		"br_withholding_type",
		"br_has_inss_withholding",
	],
	"Purchase Invoice": [
		"br_irrf_waived",
		"br_social_contributions_waived",
		"br_inss_waived",
		"br_inss_deductions",
		"br_withholding_base",
		"br_inss_base",
		"br_irrf_withheld_rate",
		"br_irrf_withheld_amount",
		"br_pis_withheld_rate",
		"br_pis_withheld_amount",
		"br_cofins_withheld_rate",
		"br_cofins_withheld_amount",
		"br_csll_withheld_rate",
		"br_csll_withheld_amount",
		"br_inss_withheld_rate",
		"br_inss_withheld_amount",
	],
	"Purchase Invoice Item": [
		"br_simples_annex",
		"br_withholding_type",
		"br_has_inss_withholding",
	],
	"Address": [
		"br_address_number",
		"br_neighborhood",
		"br_ibge_municipality_code",
		"br_lookup_source",
		"br_lookup_date",
	],
	"Item": [
		"br_section",
		"br_national_service",
		"br_simples_annex",
		"br_service_code",
		"br_nbs",
		"br_municipal_tax_code",
		"br_tax_classification",
		"br_operation_indicator",
		"br_withholding_type",
		"br_has_inss_withholding",
	],
	"Customer": [
		"br_lookup_source",
		"br_lookup_date",
		"br_main_cnae",
		"br_secondary_cnaes",
		"br_establishment_type",
		"br_head_office",
		"br_opening_date",
		"br_registration_status",
		"br_registration_status_date",
		"br_simples_nacional_option",
		"br_public_administration",
		"br_lookup_cnpj",
		"br_legal_name",
		"br_trade_name",
		"br_municipal_registration",
		"br_state_registration",
		"br_taxpayer_indicator",
		"br_fiscal_email",
	],
	"Supplier": [
		"br_lookup_source",
		"br_lookup_date",
		"br_main_cnae",
		"br_secondary_cnaes",
		"br_legal_name",
		"br_trade_name",
		"br_municipal_registration",
		"br_state_registration",
		"br_taxpayer_indicator",
		"br_fiscal_email",
		"br_lookup_cnpj",
		"br_simples_nacional_option",
	],
}


class TestManifests(IntegrationTestCase):
	def test_fields_exist_after_install(self):
		for doctype, fieldnames in FIELDS.items():
			meta = frappe.get_meta(doctype)
			for fieldname in fieldnames:
				self.assertTrue(meta.has_field(fieldname), f"{doctype}.{fieldname}")

	def test_company_layout(self):
		fields = [field.fieldname for field in frappe.get_meta("Company").fields]
		self.assertLess(fields.index("tax_id"), fields.index("company_name"))
		self.assertEqual(fields[fields.index("tax_id") + 1], "br_lookup_cnpj")
		self.assertEqual(fields[fields.index("default_finance_book") + 1], "br_iss_accounts_section")
		# The accounts have an order of their own, with every native field; the other tabs keep the native one.
		native = [field.fieldname for field in frappe.get_doc("DocType", "Company").fields]
		tabs = [name for name in fields[fields.index("accounts_tab") :] if name in native]
		self.assertCountEqual(tabs, native[native.index("accounts_tab") :])
		others = native[native.index("buying_and_selling_tab") :]
		self.assertEqual(tabs[-len(others) :], others)

	def test_unused_account_sections_are_collapsed(self):
		meta = frappe.get_meta("Company")
		for section in (
			"exchange_gain__loss_section",
			"deferred_accounting_section",
			"advance_payments_section",
			"fixed_asset_defaults",
		):
			field = meta.get_field(section)
			self.assertTrue(field.collapsible, section)
			self.assertTrue(field.collapsible_depends_on.startswith("eval:"), section)

	def test_customer_and_supplier_layout(self):
		for doctype in ("Customer", "Supplier"):
			with self.subTest(doctype=doctype):
				meta = frappe.get_meta(doctype)
				fields = [field.fieldname for field in meta.fields]
				native = [field.fieldname for field in frappe.get_doc("DocType", doctype).fields]
				self.assertCountEqual([name for name in fields if name in native], native)
				details = fields[fields.index("details_tab") : fields.index("contact_and_address_tab")]
				self.assertEqual(details[details.index("tax_id") + 1], "br_lookup_cnpj")
				for name in ("default_currency", "br_state_registration", "br_simples_nacional_option"):
					self.assertIn(name, details)
				self.assertEqual(meta.get_field("br_activities_section").collapsible, 1)
				# Frappe hides an empty tab. A site with its own order may have fields in them.
				for tab in ("tax_tab", "portal_users_tab"):
					self.assertFalse(meta.get_field(tab).hidden)
					after = meta.fields[fields.index(tab) + 1 :]
					self.assertTrue(all(field.fieldtype == "Tab Break" for field in after), tab)

	def test_native_withholding_is_shown_only_when_filled(self):
		for doctype, fieldname in (
			("Customer", "tax_withholding_category"),
			("Supplier", "tax_withholding_group"),
			("Item", "purchase_tax_withholding_category"),
			("Sales Invoice", "apply_tds"),
			("Purchase Invoice", "apply_tds"),
			("Purchase Invoice Item", "apply_tds"),
			("Payment Entry", "apply_tds"),
			("Purchase Taxes and Charges", "is_tax_withholding_account"),
		):
			self.assertTrue(
				frappe.get_meta(doctype).get_field(fieldname).depends_on, f"{doctype}.{fieldname}"
			)

	def test_company_layout_customized_on_the_site_is_kept(self):
		name = "Company-stock_tab-depends_on"
		frappe.db.set_value("Property Setter", name, "value", "eval:false")
		self.assertEqual(provisioning.provisioner().plan().writes, [])

	def test_brazil_is_the_last_entry_of_the_erpnext_rail(self):
		from frappe.desk.doctype.dock.dock import get_app_entry_set

		entry = get_app_entry_set("erpnext")[-1]
		self.assertEqual((entry["link_type"], entry["link_to"]), ("Sidebar", "Brazil"))

	def test_brazilian_address_template_exists(self):
		template = frappe.db.get_value("Address Template", "Brazil", "template")
		self.assertIn("br_neighborhood", template)

	def test_manifests_match_the_site(self):
		plan = provisioning.provisioner().plan()
		self.assertEqual(plan.writes, [])
		self.assertEqual(plan.violations, [])

	def test_provisioner_reads_only_this_app(self):
		apps = {source.app for source in provisioning.provisioner().manifests}
		self.assertEqual(apps, {"brazil_compliance"})

	def test_hooks_apply_on_install_and_migrate(self):
		for hook in ("after_install", "after_migrate"):
			self.assertIn(
				"brazil_compliance.setup.provisioning.apply",
				frappe.get_hooks(hook, app_name="brazil_compliance"),
			)
		self.assertTrue(frappe.db.exists("DocType", "BR Municipality"))
		self.assertEqual(frappe.db.count("BR Municipality"), 5571)

	def test_apply_restores_drift(self):
		# `apply` commits, so the test leaves the site as the manifests declare it.
		name = "Company-br_municipal_registration"
		frappe.db.set_value("Custom Field", name, "label", "Changed")
		self.assertEqual(len(provisioning.provisioner().plan().writes), 1)

		provisioning.apply()

		self.assertEqual(frappe.db.get_value("Custom Field", name, "label"), "Municipal Registration")
		self.assertEqual(provisioning.provisioner().plan().writes, [])


class TestCompanyFieldOrder(IntegrationTestCase):
	FILTERS = {"doctype_or_field": "DocType", "doc_type": "Company", "property": "field_order"}  # noqa: RUF012

	def test_patch_removes_only_the_order_of_the_app(self):
		name = frappe.db.get_value("Property Setter", self.FILTERS)
		custom = '["details", "company_name"]'
		frappe.db.set_value("Property Setter", name, "value", custom)
		reset_company_field_order()
		self.assertEqual(frappe.db.get_value("Property Setter", self.FILTERS, "value"), custom)

		shipped = {hashlib.sha256(json.dumps(json.loads(custom)).encode()).hexdigest()}
		with patch("brazil_compliance.patches.v0_17.reset_company_field_order.SHIPPED", shipped):
			reset_company_field_order()
		self.assertFalse(frappe.db.exists("Property Setter", self.FILTERS))
