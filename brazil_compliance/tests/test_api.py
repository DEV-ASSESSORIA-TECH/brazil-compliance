import re
from pathlib import Path

from frappe.tests import UnitTestCase

from brazil_compliance import api, lookups
from brazil_compliance.core.formats import tax_id


class TestApi(UnitTestCase):
	def test_public_names(self):
		"""Removing or renaming one breaks other apps."""
		self.assertEqual(
			api.__all__,
			[
				"find_municipality",
				"find_state_registration",
				"format_tax_id",
				"get_amount_in_words",
				"get_calculation",
				"get_customer_address",
				"get_document_rates",
				"get_effective_rate",
				"get_ibs_cbs_rates",
				"get_invoice_services",
				"get_iss_rate",
				"get_legal_name",
				"get_simples_nacional_situation",
				"get_state_registration_state",
				"get_taxpayer_indicator_code",
				"is_lookup_enabled",
				"is_valid_cnpj",
				"is_valid_cpf",
				"lookup_cep",
				"lookup_cnpj",
				"normalize_state",
				"normalize_tax_id",
			],
		)
		for name in api.__all__:
			with self.subTest(name=name):
				self.assertTrue(callable(getattr(api, name)))

	def test_names_that_differ_from_the_module(self):
		self.assertIs(api.is_lookup_enabled, lookups.is_enabled)
		self.assertIs(api.normalize_tax_id, tax_id.normalize)

	def test_is_not_used_inside_the_app(self):
		"""It imports the other modules, so importing it from them would be circular."""
		package = Path(api.__file__).parent
		for path in package.rglob("*.py"):
			if "tests" not in path.parts:
				with self.subTest(path=str(path.relative_to(package))):
					self.assertIsNone(
						re.search(r"brazil_compliance(\.| import )api\b", path.read_text(encoding="utf-8"))
					)
