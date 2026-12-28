import frappe
from frappe.tests import IntegrationTestCase, UnitTestCase

from brazil_compliance.tables.ibs_cbs_rates import DOCTYPE, get_ibs_cbs_rates, read_rates, sync_ibs_cbs_rates


class TestIbsCbsRates(UnitTestCase):
	def test_rates_and_phase_by_date(self):
		for day, cbs, state, municipal, charged, simples in (
			("2026-01-01", 0.9, 0.1, 0, False, False),
			("2026-12-31", 0.9, 0.1, 0, False, False),
			("2027-01-01", 10.4, 0.05, 0.05, False, False),
			("2027-02-28", 10.4, 0.05, 0.05, False, False),
			("2027-03-01", 10.4, 0.05, 0.05, True, True),
			("2027-12-31", 10.4, 0.05, 0.05, True, True),
		):
			with self.subTest(day=day):
				rates = get_ibs_cbs_rates(day)
				self.assertEqual(
					(rates.cbs_rate, rates.ibs_state_rate, rates.ibs_municipal_rate), (cbs, state, municipal)
				)
				self.assertEqual((rates.charged, rates.simples_highlight), (charged, simples))

	def test_no_rates_out_of_the_known_periods(self):
		self.assertIsNone(get_ibs_cbs_rates("2025-12-31"))
		self.assertIsNone(get_ibs_cbs_rates("2028-01-01"))


class TestIbsCbsRateTable(IntegrationTestCase):
	def test_table_is_loaded_idempotently(self):
		periods = len(read_rates()["rates"])
		frappe.db.set_value(DOCTYPE, "2027-03-01", "charged", 0)
		self.assertEqual(
			sync_ibs_cbs_rates(), {"inserted": 0, "updated": 1, "deleted": 0, "unchanged": periods - 1}
		)
		self.assertEqual(
			sync_ibs_cbs_rates(), {"inserted": 0, "updated": 0, "deleted": 0, "unchanged": periods}
		)
