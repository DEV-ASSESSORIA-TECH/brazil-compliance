import frappe
from frappe.tests import IntegrationTestCase

from brazil_compliance.patches.v0_17.format_tax_ids import execute as format_tax_ids
from brazil_compliance.tests.test_tax_id import VALID_CNPJ
from brazil_compliance.tests.test_validation import ensure_default_address_template
from brazil_compliance.validators.customer import ADDRESS_IS_NEXT, get_customer_address

WARNING = "Add an address to validate"


def new_customer(**values):
	return frappe.get_doc(
		{"doctype": "Customer", "customer_name": "Brazil Test Customer", "customer_type": "Company", **values}
	)


def add_address(customer, country="Brazil", **values):
	return frappe.get_doc(
		{
			"doctype": "Address",
			"address_title": "Brazil Test Address",
			"address_line1": "Rua Teste",
			"city": "Test City",
			"country": country,
			"links": [{"link_doctype": "Customer", "link_name": customer.name}],
			**values,
		}
	).insert()


def warned():
	return any(WARNING in message.get("message", "") for message in frappe.get_message_log())


def messages(text):
	return " ".join(row["message"] for row in frappe.get_message_log() if text in row.get("message", ""))


class TestCustomer(IntegrationTestCase):
	def setUp(self):
		ensure_default_address_template()
		frappe.clear_messages()

	def test_linked_brazilian_address_validates_without_primary_address(self):
		customer = new_customer().insert()
		add_address(customer, state="SP")
		self.assertFalse(customer.customer_primary_address)

		customer.tax_id = "11222333000181"
		customer.br_state_registration = "692015742119"
		customer.run_method("validate")
		self.assertEqual(customer.tax_id, VALID_CNPJ)
		self.assertEqual(customer.br_state_registration, "692.015.742.119")

		customer.tax_id = "11222333000180"
		with self.assertRaises(frappe.ValidationError):
			customer.run_method("validate")

		customer.tax_id = None
		customer.br_state_registration = "692015742118"
		with self.assertRaises(frappe.ValidationError):
			customer.run_method("validate")

	def test_brazilian_address_wins_over_an_older_foreign_one(self):
		customer = new_customer().insert()
		add_address(customer, "Italy")
		self.assertEqual(get_customer_address(customer).country, "Italy")
		add_address(customer, state="SP")
		self.assertEqual(get_customer_address(customer).state, "SP")

	def test_address_marked_as_primary_wins(self):
		customer = new_customer().insert()
		add_address(customer)
		add_address(customer, "Italy", is_primary_address=1)
		self.assertEqual(get_customer_address(customer).country, "Italy")

	def test_disabled_address_is_ignored(self):
		customer = new_customer().insert()
		add_address(customer, disabled=1)
		self.assertIsNone(get_customer_address(customer))

	def test_tax_id_is_formatted_without_address(self):
		self.assertEqual(new_customer(tax_id="11222333000181").insert().tax_id, VALID_CNPJ)

	def test_patch_formats_stored_tax_ids(self):
		customer = new_customer().insert()
		foreign = new_customer().insert()
		add_address(foreign, "Italy")
		for name in (customer.name, foreign.name):
			frappe.db.set_value("Customer", name, "tax_id", "11222333000181")
		format_tax_ids()
		self.assertEqual(frappe.db.get_value("Customer", customer.name, "tax_id"), VALID_CNPJ)
		self.assertEqual(frappe.db.get_value("Customer", foreign.name, "tax_id"), "11222333000181")

	def test_currency_of_a_new_brazilian_record(self):
		self.assertEqual(new_customer(country="Brazil").insert().default_currency, "BRL")
		self.assertFalse(new_customer(country="Italy").insert().default_currency)
		self.assertEqual(
			new_customer(country="Brazil", default_currency="USD").insert().default_currency, "USD"
		)
		for country, currency in (("Brazil", "BRL"), ("Italy", None)):
			values = {"doctype": "Supplier", "supplier_name": f"{country} Test Supplier", "country": country}
			self.assertEqual(frappe.get_doc(values).insert().default_currency, currency)

	def test_without_address_warns_and_saves(self):
		for values in ({"tax_id": "123"}, {"br_state_registration": "123"}):
			with self.subTest(values=values):
				frappe.clear_messages()
				customer = new_customer(**values).insert()
				self.assertTrue(customer.name)
				self.assertTrue(warned())

	def test_dialog_that_opens_the_address_warns_later(self):
		values = {"tax_id": "123", "br_state_registration": "123", "country": "Brazil"}
		new_customer(**{**values, "country": None}, **{ADDRESS_IS_NEXT: 1}).insert()
		new_customer(**{**values, "tax_id": None}, **{ADDRESS_IS_NEXT: 1}).insert()
		messages = [message.get("message", "") for message in frappe.get_message_log()]
		self.assertFalse([message for message in messages if message.startswith("Add an address")])

	def test_does_not_warn_without_values_or_with_address(self):
		customer = new_customer().insert()
		self.assertFalse(warned())
		add_address(customer, "Italy")
		customer.tax_id = "123"
		customer.run_method("validate")
		self.assertFalse(warned())

	def test_trade_name_can_repeat(self):
		for number in (1, 2):
			customer = new_customer(
				customer_name=f"Brazil Test Customer {number}", br_trade_name="Loja Teste"
			).insert()
			self.assertEqual(frappe.db.get_value("Customer", customer.name, "br_trade_name"), "Loja Teste")

	def test_repeated_tax_id_warns(self):
		first = new_customer(tax_id=VALID_CNPJ).insert()
		frappe.clear_messages()
		second = new_customer(tax_id="11222333000181").insert()
		self.assertIn(first.name, messages("is already in"))
		frappe.clear_messages()
		second.save()
		self.assertFalse(messages("is already in"))

	def test_type_different_from_the_tax_id_warns(self):
		for customer_type, tax_id, warns in (
			("Company", "529.982.247-25", True),
			("Individual", VALID_CNPJ, True),
			("Individual", "529.982.247-25", False),
			("Company", VALID_CNPJ, False),
		):
			with self.subTest(customer_type=customer_type, tax_id=tax_id):
				frappe.clear_messages()
				new_customer(customer_type=customer_type, tax_id=tax_id).run_method("validate")
				self.assertEqual(bool(messages("Change the type")), warns)

	def test_invalid_tax_id_without_address_warns(self):
		for tax_id, shown in (("52998224724", "529.982.247-24"), ("11222333000180", "11222333000180")):
			with self.subTest(tax_id=tax_id):
				frappe.clear_messages()
				new_customer(tax_id=tax_id).run_method("validate")
				self.assertIn(shown, messages("is not a valid CPF or CNPJ"))
		frappe.clear_messages()
		new_customer(tax_id="DE123").run_method("validate")
		self.assertFalse(messages("is not a valid"))

	def test_repeated_tax_id_of_a_user_who_cannot_read_customers(self):
		new_customer(tax_id=VALID_CNPJ).insert()
		frappe.clear_messages()
		with self.set_user("Guest"):
			new_customer(tax_id=VALID_CNPJ).insert(ignore_permissions=True)
		self.assertFalse(messages("is already in"))
