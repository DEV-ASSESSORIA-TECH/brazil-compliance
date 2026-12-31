import frappe
from frappe.tests import IntegrationTestCase, UnitTestCase

from brazil_compliance.tables.catalog import search_titles
from brazil_compliance.tables.tax_classification import (
	get_indicator_title,
	read_classifications,
	read_indicators,
	sync_tax_classification,
)

FULL, PROFESSIONS, PROUNI = "000001", "200052", "200025"
CLASSIFICATIONS, INDICATORS = 173, 40


class TestTaxClassificationSnapshots(UnitTestCase):
	def test_classifications(self):
		records = {record["code"]: record for record in read_classifications()["classifications"]}
		self.assertEqual(len(records), CLASSIFICATIONS)
		self.assertEqual(len({record["cst"] for record in records.values()}), 18)
		self.assertEqual(sum(record["nfse"] for record in records.values()), 73)
		for code, ibs, cbs in ((FULL, 0, 0), (PROFESSIONS, 30, 30), (PROUNI, 60, 100)):
			with self.subTest(code=code):
				self.assertEqual((records[code]["ibs_reduction"], records[code]["cbs_reduction"]), (ibs, cbs))
		self.assertEqual(records["220001"]["valid_to"], "2026-01-01")
		self.assertEqual(
			[records[code]["simples_revenue"] for code in (FULL, "410004", "410999", "010001")],
			[
				"Domestic Gross Revenue",
				"Direct Export Gross Revenue",
				"Not Gross Revenue",
				"Not Allowed in Simples Nacional",
			],
		)

	def test_indicators(self):
		records = {record["code"]: record for record in read_indicators()["indicators"]}
		self.assertEqual(len(records), INDICATORS)
		self.assertEqual(sum(record["nfse"] for record in records.values()), 28)
		self.assertEqual(
			get_indicator_title(records["100301"]),
			"100301 - Demais serviços, em operações onerosas (Endereço do Tomador/Adquirente)",
		)


class TestTaxClassification(IntegrationTestCase):
	def test_tables_are_loaded_idempotently(self):
		frappe.db.delete("BR Tax Classification", {"name": FULL})
		frappe.db.set_value("BR Tax Classification", PROFESSIONS, "ibs_reduction", 0)
		frappe.db.set_value("BR Operation Indicator", "100301", "nfse", 0)
		result = sync_tax_classification()
		self.assertEqual(
			result["BR Tax Classification"],
			{"inserted": 1, "updated": 1, "deleted": 0, "unchanged": CLASSIFICATIONS - 2},
		)
		self.assertEqual(
			result["BR Operation Indicator"],
			{"inserted": 0, "updated": 1, "deleted": 0, "unchanged": INDICATORS - 1},
		)
		for counts in sync_tax_classification().values():
			self.assertEqual((counts["inserted"], counts["updated"], counts["deleted"]), (0, 0, 0))
		self.assertEqual(
			frappe.db.get_value("BR Tax Classification", FULL, "title"),
			"000001 - Situações tributadas integralmente pelo IBS e CBS.",
		)

	def test_search(self):
		def search(txt):
			return [row[0] for row in search_titles("BR Tax Classification", txt, "name", 0, 50)]

		self.assertIn("000001", search("000.001"))
		title = frappe.db.get_value("BR Tax Classification", "000001", "title")
		words = [word for word in title.split(" - ", 1)[1].split() if word.isalpha()]
		self.assertIn("000001", search(" ".join(reversed(words[:2]))))
		self.assertEqual(search("no such classification"), [])
