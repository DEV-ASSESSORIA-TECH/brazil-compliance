import frappe
from frappe.tests import IntegrationTestCase, UnitTestCase

from brazil_compliance.core.formats.tax_id import get_search_forms
from brazil_compliance.tests.test_customer import new_customer
from brazil_compliance.tests.test_validation import ensure_default_address_template

SEARCH_LINK = "frappe.desk.search.search_link"
CNPJ, CPF = "33.000.167/0001-01", "529.982.247-25"


class TestSearchForms(UnitTestCase):
	def test_forms(self):
		for text, expected in {
			"33000167000101": ["33000167000101", CNPJ],
			CNPJ: ["33000167000101", CNPJ],
			"33000167": ["33000167", "33.000.167", "330.001.67"],
			"52998224725": ["52998224725", "52.998.224/725", CPF],
			"12abc34501de35": ["12ABC34501DE35", "12.ABC.345/01DE-35"],
			"0001": [],
			"Petrobras": [],
			"330001670001011": [],
			"Rua 7, 33": [],
			"": [],
		}.items():
			with self.subTest(text=text):
				self.assertEqual(get_search_forms(text), expected)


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
