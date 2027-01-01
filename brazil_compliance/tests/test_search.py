import frappe
from frappe.tests import IntegrationTestCase

from brazil_compliance.tests.test_customer import new_customer
from brazil_compliance.tests.test_validation import ensure_default_address_template

SEARCH_LINK = "frappe.desk.search.search_link"
CNPJ, CPF = "33.000.167/0001-01", "529.982.247-25"


class TestSearch(IntegrationTestCase):
	def setUp(self):
		ensure_default_address_template()
		frappe.db.delete("Customer", {"tax_id": ["in", [CNPJ, CPF]]})
		self.company = new_customer(customer_name="Brazil Search Company", tax_id=CNPJ).insert().name
		self.person = (
			new_customer(customer_name="Brazil Search Person", customer_type="Individual", tax_id=CPF)
			.insert()
			.name
		)

	def search(self, txt, **values):
		"""As the link fields do, through the request."""
		method = frappe.get_attr(frappe.override_whitelisted_method(SEARCH_LINK))
		args = {"cmd": SEARCH_LINK, "doctype": "Customer", "page_length": "10", **values}
		return [row["value"] for row in frappe.call(method, txt=txt, **args)]

	def test_link_fields(self):
		for text in (CNPJ, "33000167000101", "33000167", "33.000.167", "Brazil Search Comp"):
			with self.subTest(text=text):
				self.assertIn(self.company, self.search(text))
		for text in (CPF, "52998224725", "529982"):
			with self.subTest(text=text):
				self.assertIn(self.person, self.search(text))
		self.assertNotIn(self.person, self.search("33000167000101"))
		self.assertEqual(self.search("33000167000101", filters={"name": self.person}), [])
		self.assertIn("Brazil", self.search("Brazil", doctype="Country"))

	def test_results_have_the_text_typed(self):
		"""Without it, the link fields of Frappe ignore `Enter` and `Tab`."""
		method = frappe.get_attr(frappe.override_whitelisted_method(SEARCH_LINK))
		for name, text in (
			(self.company, "33000167000101"),
			(self.company, "33000167"),
			(self.company, "33000167/0001"),
			(self.company, CNPJ),
			(self.person, "52998224725"),
		):
			with self.subTest(text=text):
				row = next(row for row in method("Customer", text) if row["value"] == name)
				self.assertIn(text, row["description"])

	def test_search_bar(self):
		from frappe.desk.search import awesomebar_search

		for text in (CNPJ, "33000167000101", "33000167"):
			with self.subTest(text=text):
				rows = [row for row in awesomebar_search(text) if "Customer" in row["route"]]
				self.assertEqual([row["route"] for row in rows], [["Form", "Customer", self.company]])
				self.assertIn(CNPJ, rows[0]["description"])
				self.assertGreater(rows[0]["index"], 100)
		for text in ("0001", "33000", "Brazil Search Company"):
			with self.subTest(text=text):
				self.assertFalse([row for row in awesomebar_search(text) if "Customer" in row["route"]])
		with self.set_user("Guest"):
			self.assertEqual(awesomebar_search(CNPJ), [])

	def test_pages_of_the_joined_results(self):
		"""`98765` is found as `98.765` and as `987.65`."""
		names = {
			new_customer(customer_name=f"Brazil Search {tax_id}", tax_id=tax_id).insert().name
			for tax_id in [f"98.765.{n}" for n in range(6)] + [f"987.65{n}" for n in range(6)]
		}
		pages = [self.search("98765", start=str(start)) for start in (0, 10)]
		self.assertEqual([len(page) for page in pages], [10, 2])
		self.assertEqual(set(pages[0] + pages[1]), names)
		self.assertEqual(len(self.search("98765", page_length="0")), 12)
		method = frappe.get_attr(frappe.override_whitelisted_method(SEARCH_LINK))
		self.assertEqual(len(method("Customer", "98765")), 10)
