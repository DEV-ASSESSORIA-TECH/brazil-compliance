import frappe
from frappe.tests import IntegrationTestCase

from brazil_compliance.setup.wizard import check_step, complete_company
from brazil_compliance.tests.test_company_setup import ensure_warehouse_type, new_company
from brazil_compliance.tests.test_primary_address import SP_REGISTRATION

COMPANY = {
	"br_company_tax_id": "11222333000181",
	"br_company_br_legal_name": "Wizard Tecnologia Ltda",
	"br_company_date_of_establishment": "2015-03-10",
	"br_company_br_crt": "1 - Simples Nacional",
	"br_company_br_state_registration": SP_REGISTRATION,
	"br_company_br_main_cnae": "6201501",
	"br_company_br_secondary_cnaes": "6202300;6204000",
	"br_company_email": "contato@example.com",
	"br_company_br_provides_services": 1,
}
ADDRESS = {
	"br_address_pincode": "01310100",
	"br_address_address_line1": "Avenida Paulista",
	"br_address_br_address_number": "1000",
	"br_address_city": "São Paulo",
	"br_address_state": "SP",
}


class TestSetupWizard(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_warehouse_type()

	def new_args(self, abbr, country="Brazil", **values):
		name = f"Brazil Wizard {abbr}"
		new_company(name, abbr, country=country, default_currency="BRL").insert()
		return {"company_name": name, "country": country, **values}

	def get_addresses(self, company):
		return frappe.get_all(
			"Address",
			[["Dynamic Link", "link_name", "=", company], ["Dynamic Link", "link_doctype", "=", "Company"]],
			pluck="name",
		)

	def test_company_receives_the_data_and_the_address(self):
		args = self.new_args("BWA", **COMPANY, **ADDRESS)
		complete_company(args)

		company = frappe.get_doc("Company", args["company_name"])
		self.assertEqual(company.tax_id, "11.222.333/0001-81")
		self.assertEqual(company.br_legal_name, "Wizard Tecnologia Ltda")
		self.assertEqual(company.br_tax_regime, "Simples Nacional")
		self.assertEqual(company.br_state_registration, "692.015.742.119")
		self.assertEqual(company.br_ibge_municipality_code, "3550308")
		self.assertEqual(company.br_main_cnae, "6201501")
		self.assertEqual([row.cnae for row in company.br_secondary_cnaes], ["6202300", "6204000"])
		# What ERPNext and the app chose on creation is kept.
		self.assertTrue(company.default_receivable_account)

		(name,) = self.get_addresses(company.name)
		address = frappe.get_doc("Address", name)
		self.assertEqual((address.pincode, address.state), ("01310-100", "SP"))
		self.assertEqual(address.email_id, "contato@example.com")
		self.assertTrue(address.is_primary_address and address.is_shipping_address)
		self.assertTrue(address.is_your_company_address)

	def test_empty_steps_change_nothing(self):
		args = self.new_args("BWB", br_company_tax_id="", br_address_city="")
		modified = frappe.db.get_value("Company", args["company_name"], "modified")
		complete_company(args)
		self.assertEqual(frappe.db.get_value("Company", args["company_name"], "modified"), modified)
		self.assertFalse(self.get_addresses(args["company_name"]))
		# Other apps complete the setup without a company.
		complete_company(None)

	def test_activities_complete_the_chart(self):
		"""ERPNext creates the company before the app knows what it does."""
		frappe.flags.in_setup_wizard = True
		self.addCleanup(frappe.flags.pop, "in_setup_wizard", None)
		for abbr, values, main, accounts in (
			(
				"BWD",
				{
					"br_company_br_sells_goods": 1,
					"br_company_br_provides_services": 1,
					"br_company_br_main_activity": "Comércio",
				},
				"Comércio",
				{"3.1.1.01", "3.1.1.02"},
			),
			("BWE", {"br_company_br_main_cnae": "4751201"}, "Comércio", {"3.1.1.02"}),
			("BWF", {}, "Serviços", {"3.1.1.01"}),
		):
			with self.subTest(abbr=abbr):
				args = self.new_args(abbr, **values)
				name = args["company_name"]
				filters = {"company": name, "account_number": ["in", ["3.1.1.01", "3.1.1.02", "3.1.1.03"]]}
				self.assertFalse(frappe.get_all("Account", filters))
				complete_company(args)
				self.assertEqual(set(frappe.get_all("Account", filters, pluck="account_number")), accounts)
				company = frappe.get_doc("Company", name)
				self.assertEqual(company.br_main_activity, main)
				self.assertEqual(
					frappe.db.get_value("Account", company.default_income_account, "account_number"),
					"3.1.1.02" if main == "Comércio" else "3.1.1.01",
				)

	def test_other_countries_are_ignored(self):
		args = self.new_args("BWC", country="Canada", **COMPANY, **ADDRESS)
		complete_company(args)
		self.assertFalse(frappe.db.get_value("Company", args["company_name"], "tax_id"))
		self.assertFalse(self.get_addresses(args["company_name"]))

	def test_check_step(self):
		values = {**COMPANY, **ADDRESS}
		check_step("company", values)
		check_step("address", frappe.as_json(values))
		check_step("company", {"br_company_br_sells_goods": 1})
		check_step("address", {})
		# Without the state, the registration waits for the address.
		check_step("company", COMPANY)

		invalid = [
			("company", {**COMPANY, "br_company_br_provides_services": 0}),
			("company", {**COMPANY, "br_company_tax_id": "11222333000180"}),
			("company", {**COMPANY, "br_company_br_crt": "3 - Regime Normal"}),
			("company", {**COMPANY, "br_company_email": "contato"}),
			("address", COMPANY),
			("address", {**values, "br_company_br_state_registration": "123"}),
			("address", {**values, "br_address_pincode": "123"}),
			("address", {"br_address_pincode": "01310100"}),
			("address", {**ADDRESS, "br_address_br_ibge_municipality_code": "3304557"}),
		]
		for step, args in invalid:
			with self.subTest(step=step, args=args), self.assertRaises(frappe.ValidationError):
				check_step(step, args)

	def test_check_requires_a_system_manager(self):
		with self.set_user("Guest"), self.assertRaises(frappe.PermissionError):
			check_step("company", {})
