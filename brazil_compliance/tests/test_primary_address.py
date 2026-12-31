import frappe
from frappe.tests import IntegrationTestCase

from brazil_compliance.documents.addresses import set_primary_address
from brazil_compliance.tests.test_validation import ensure_default_address_template
from brazil_compliance.validators.address import find_ibge_municipality_code

SP_REGISTRATION = "692015742119"


def add_address(party, **values):
	return frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": party.name,
			"address_line1": "Rua Teste",
			"city": "sao paulo",
			"state": "SP",
			"country": "Brazil",
			"links": [{"link_doctype": party.doctype, "link_name": party.name}],
			**values,
		}
	).insert()


class TestCreationInTwoSteps(IntegrationTestCase):
	"""The dialogs save a Customer or Supplier first and its address after it."""

	def setUp(self):
		ensure_default_address_template()
		frappe.clear_messages()

	def new_party(self, doctype, **values):
		field = doctype.lower()
		return frappe.get_doc(
			{
				"doctype": doctype,
				f"{field}_name": f"Brazil Test {frappe.generate_hash(length=8)}",
				f"{field}_type": "Company",
				"country": "Brazil",
				**values,
			}
		)

	def test_registration_is_validated_when_the_address_arrives(self):
		for doctype in ("Customer", "Supplier"):
			with self.subTest(doctype=doctype):
				party = self.new_party(doctype, br_state_registration=SP_REGISTRATION).insert()
				self.assertEqual(party.br_state_registration, SP_REGISTRATION)
				self.assertIn("Add an address with the state", str(frappe.get_message_log()))

				address = add_address(party)
				set_primary_address(doctype, party.name, address.name)
				self.assertTrue(frappe.db.get_value("Address", address.name, "is_primary_address"))
				party.reload()
				self.assertEqual(party.get(f"{doctype.lower()}_primary_address"), address.name)
				self.assertIn("Rua Teste", party.primary_address)
				self.assertEqual(party.br_state_registration, "692.015.742.119")

				other = add_address(party, city="Rio de Janeiro", state="RJ")
				with self.assertRaisesRegex(frappe.ValidationError, "not a valid State Registration"):
					set_primary_address(doctype, party.name, other.name)
				self.assertTrue(frappe.db.get_value("Address", address.name, "is_primary_address"))
				self.assertFalse(frappe.db.get_value("Address", other.name, "is_primary_address"))

	def test_customer_tax_id_is_validated_by_the_country_chosen(self):
		with self.assertRaisesRegex(frappe.ValidationError, "not a valid CPF or CNPJ"):
			self.new_party("Customer", tax_id="11222333000180").insert()
		self.new_party("Customer", tax_id="11222333000180", country="Italy").insert()

	def test_company_has_a_single_primary_address(self):
		# Without the chart of accounts, which takes seconds to create.
		company = frappe.get_doc(
			{"doctype": "Company", "name": "Brazil Test Company", "company_name": "Brazil Test Company"}
		)
		company.db_insert()
		first, second = add_address(company, is_primary_address=1), add_address(company)
		set_primary_address("Company", company.name, second.name)
		self.assertFalse(frappe.db.get_value("Address", first.name, "is_primary_address"))
		self.assertTrue(frappe.db.get_value("Address", second.name, "is_primary_address"))

	def test_address_of_another_record_is_refused(self):
		customer = self.new_party("Customer").insert()
		supplier = self.new_party("Supplier").insert()
		address = add_address(supplier)
		with self.assertRaisesRegex(frappe.ValidationError, "is not linked to"):
			set_primary_address("Customer", customer.name, address.name)
		with self.assertRaises(frappe.ValidationError):
			set_primary_address("Lead", customer.name, address.name)

	def test_ibge_code_is_filled_in_from_the_city(self):
		customer = self.new_party("Customer").insert()
		self.assertEqual(add_address(customer).br_ibge_municipality_code, "3550308")
		self.assertIsNone(find_ibge_municipality_code("SP", "Cidade Inexistente"))
		self.assertIsNone(find_ibge_municipality_code(None, "São Paulo"))

	def test_primary_address_chosen_in_the_supplier(self):
		"""The menu of the address list only saves the field of the Supplier."""
		supplier = self.new_party("Supplier").insert()
		first, second = add_address(supplier, is_primary_address=1), add_address(supplier)
		for address, other in ((second, first), (first, second)):
			supplier.reload()
			supplier.supplier_primary_address = address.name
			supplier.save()
			marks = [
				frappe.db.get_value("Address", row.name, "is_primary_address") for row in (address, other)
			]
			self.assertEqual(marks, [1, 0])

	def test_primary_address_of_the_supplier_needs_permission_on_the_address(self):
		supplier = self.new_party("Supplier").insert()
		add_address(supplier, is_primary_address=1)
		second = add_address(supplier)
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": f"{frappe.generate_hash(length=8)}@example.com",
				"first_name": "Supplier Only",
				"send_welcome_email": 0,
				"roles": [{"role": "Purchase Master Manager"}],
			}
		).insert()
		with self.set_user(user.name):
			self.assertTrue(frappe.has_permission("Supplier", "write", supplier.name))
			self.assertFalse(frappe.has_permission("Address", "write", second.name))
			supplier.reload()
			supplier.supplier_primary_address = second.name
			self.assertRaises(frappe.PermissionError, supplier.save)
		self.assertFalse(frappe.db.get_value("Address", second.name, "is_primary_address"))
