"""Rules of `brazil_compliance/core`, which run without Frappe, and what that package may import."""

import ast
import dataclasses
import datetime
import json
import sys
from pathlib import Path
from unittest import TestCase

from brazil_compliance.core import activities
from brazil_compliance.core.formats.tax_id import get_search_forms, show_as_typed
from brazil_compliance.core.taxes import calculate_amount, ibs_cbs, iss, simples, withholdings
from brazil_compliance.core.taxes.ibs_cbs import Classification, IbsCbsRates, Problem, Regime
from brazil_compliance.core.taxes.iss import WithholdingProblem
from brazil_compliance.core.taxes.simples import Month, RateProblem, situation_from_crt
from brazil_compliance.core.taxes.withholdings import COMMISSION, LABOR, PROFESSIONAL, Party, Withholdings

PACKAGE = Path(__file__).resolve().parents[1] / "brazil_compliance"
CORE = "brazil_compliance.core"
# Third-party libraries of the rules. Frappe must not be here.
LIBRARIES = {"phonenumbers"}
NORMAL, SIMPLES, ABOVE_SUBLIMIT, MEI = (situation_from_crt(crt) for crt in "3124")


def find_forbidden_imports(source: str) -> list[str]:
	"""Modules that are not from Python, from `core` or in `LIBRARIES`."""
	modules = []
	for node in ast.walk(ast.parse(source)):
		if isinstance(node, ast.Import):
			modules += [alias.name for alias in node.names]
		elif isinstance(node, ast.ImportFrom):
			modules.append("." * node.level + (node.module or ""))
	return [
		module
		for module in modules
		if module.split(".")[0] not in sys.stdlib_module_names | LIBRARIES
		and not f"{module}.".startswith(f"{CORE}.")
	]


def day(year, month, number=1):
	return datetime.date(year, month, number)


def classify(**values):
	return Classification(
		**{
			"cst": "000",
			"nfse": True,
			"requires_taxation": True,
			"rate_type": ibs_cbs.STANDARD_RATE,
			"ibs_reduction": 0,
			"cbs_reduction": 0,
			"simples_revenue": ibs_cbs.DOMESTIC_REVENUE,
			"valid_from": day(2026, 1),
			**values,
		}
	)


class TestSearchForms(TestCase):
	def test_forms(self):
		for text, expected in {
			"33000167000101": ["33000167000101", "33.000.167/0001-01"],
			"33.000.167/0001-01": ["33000167000101", "33.000.167/0001-01"],
			"33000167": ["33000167", "33.000.167", "330.001.67"],
			"52998224725": ["52998224725", "52.998.224/725", "529.982.247-25"],
			"12abc34501de35": ["12ABC34501DE35", "12.ABC.345/01DE-35"],
			"abcdefgh": ["ABCDEFGH", "AB.CDE.FGH"],
			"0001": [],
			"Maria": [],
			"330001670001011": [],
			"Rua 7, 33": [],
			"": [],
		}.items():
			with self.subTest(text=text):
				self.assertEqual(get_search_forms(text), expected)

	def test_tax_id_as_typed(self):
		for tax_id, text, expected in (
			("33.000.167/0001-01", "33000167000101", "33000167000101"),
			("33.000.167/0001-01", "33000167", "33000167000101"),
			("33.000.167/0001-01", "33000167/0001", "33000167/000101"),
			("12.ABC.345/01DE-35", "12abc345", "12abc34501DE35"),
			("529.982.247-25", "33000167", "529.982.247-25"),
			("529.982.247-25", "", "529.982.247-25"),
		):
			with self.subTest(tax_id=tax_id, text=text):
				self.assertEqual(show_as_typed(tax_id, text), expected)


class TestImports(TestCase):
	def test_core_does_not_import_frappe_nor_the_rest_of_the_app(self):
		files = list((PACKAGE / "core").rglob("*.py"))
		self.assertGreater(len(files), 6)
		for path in files:
			with self.subTest(path=str(path.relative_to(PACKAGE))):
				self.assertEqual(find_forbidden_imports(path.read_text(encoding="utf-8")), [])

	def test_forbidden_imports_are_found(self):
		for source in (
			"import frappe",
			"from frappe.utils import flt",
			"def f():\n\timport erpnext.accounts",
			"from brazil_compliance.tables.simples import get_table",
			"from brazil_compliance import tables",
			"from ..tables import simples",
			"import datetime, frappe",
		):
			with self.subTest(source=source):
				self.assertEqual(len(find_forbidden_imports(source)), 1)
		self.assertEqual(
			find_forbidden_imports(f"import re\nimport phonenumbers\nfrom {CORE}.taxes import iss"), []
		)


class TestSimples(TestCase):
	@classmethod
	def setUpClass(cls):
		snapshot = json.loads((PACKAGE / "data" / "simples_nacional_tables.json").read_text(encoding="utf-8"))
		cls.tables = {
			table["annex"]: table
			for table in snapshot["tables"]
			if table["valid_from"] <= "2026-06-01" <= (table["valid_to"] or "9999")
		}

	def history(self, start=(2025, 1), end=(2026, 12), **values):
		months = simples.get_months(day(*start), day(*end))
		return {month: Month(month, **{"domestic": 50000, "payroll": 14000, **values}) for month in months}

	def test_month(self):
		calculation = simples.calculate_month(self.history(), day(2026, 6), None, self.tables)
		self.assertEqual(calculation.rbt12, {"domestic": 600000, "export": 0})
		self.assertAlmostEqual(calculation.factor_r, 0.28)
		rate, problem = simples.find_rate(calculation, {simples.ANNEX_BY_FACTOR})
		self.assertIsNone(problem)
		self.assertEqual((rate.annex, rate.bracket), ("III", 3))
		# (600,000 x 13.5% - 17,640) / 600,000
		self.assertAlmostEqual(rate.rate, 10.56)
		self.assertAlmostEqual(rate.iss, 3.432)

	def test_the_rbt12_is_not_rounded(self):
		start = day(2026, 1)
		history = self.history((2026, 1), domestic=100.01)
		calculation = simples.calculate_month(history, day(2026, 8), start, self.tables)
		self.assertAlmostEqual(calculation.rbt12["domestic"], 100.01 * 7 * 12 / 7)
		history[day(2026, 7)].domestic = 0
		calculation = simples.calculate_month(history, day(2026, 8), start, self.tables)
		self.assertAlmostEqual(calculation.rbt12["domestic"], 1028.674285714, places=8)

	def test_why_the_rate_is_not_known(self):
		month = day(2026, 6)
		for expected, options, start, values, tables in (
			(RateProblem.BEFORE_START, {simples.ANNEX_III}, day(2026, 7), {}, self.tables),
			(RateProblem.NO_ANNEX, {simples.ANNEX_III, None}, None, {}, self.tables),
			(RateProblem.MISSING_REVENUE, {simples.ANNEX_III}, None, {"missing": True}, self.tables),
			(RateProblem.MISSING_PAYROLL, {simples.ANNEX_BY_FACTOR}, None, {"payroll": None}, self.tables),
			(RateProblem.DIFFERENT_ANNEXES, {simples.ANNEX_III, simples.ANNEX_IV}, None, {}, self.tables),
			(RateProblem.NO_TABLE, {simples.ANNEX_III}, None, {}, {}),
		):
			with self.subTest(expected=expected):
				calculation = simples.calculate_month(self.history(**values), month, start, tables)
				self.assertEqual(simples.find_rate(calculation, options), (None, expected))

	def test_returns_reduce_the_next_months(self):
		months = [
			Month(day(2026, number), domestic=value) for number, value in ((1, -150), (2, 100), (3, 80))
		]
		simples.carry_returns(months)
		self.assertEqual([month.domestic for month in months], [0, 0, 30])

	def test_a_typed_revenue_stops_the_returns(self):
		months = [Month(day(2026, 1), domestic=-150), Month(day(2026, 2), 100, informed=True)]
		months.append(Month(day(2026, 3), domestic=80))
		simples.carry_returns(months)
		self.assertEqual([month.domestic for month in months], [0, 100, 80])

	def test_start_of_activity(self):
		for start, month, expected in (
			(None, day(2026, 5), False),
			(day(2026, 5), day(2026, 5), True),
			(day(2026, 5), day(2026, 6), False),
			(day(2026, 12), day(2027, 1), False),
			(day(2027, 2), day(2027, 3), True),
			(day(2027, 1), day(2027, 3), False),
		):
			with self.subTest(start=start, month=month):
				self.assertIs(simples.uses_start_rate(start, month), expected)

	def test_limits_of_the_first_year(self):
		self.assertEqual(simples.get_limits(None, 2026), (3_600_000, 4_800_000))
		self.assertEqual(simples.get_limits(day(2026, 7), 2026), (1_800_000, 2_400_000))
		self.assertEqual(simples.get_limits(day(2026, 7), 2027), (3_600_000, 4_800_000))


class TestIss(TestCase):
	def test_withholding(self):
		for expected, taxable, situation, special in (
			(None, True, NORMAL, False),
			(None, True, None, False),
			(WithholdingProblem.NOT_TAXABLE, False, MEI, True),
			(WithholdingProblem.MEI, True, MEI, True),
			(WithholdingProblem.SPECIAL_REGIME, True, NORMAL, True),
		):
			with self.subTest(expected=expected):
				self.assertEqual(iss.get_withholding_problem(taxable, situation, special), expected)

	def test_rates_of_municipal_codes(self):
		"""Each case: rates of the national code, of the municipal ones, the rates found and the ones that differ."""
		jan, mar, apr, jun = day(2026, 1), day(2026, 3, 31), day(2026, 4), day(2026, 6)
		for name, national, municipal, merged, different in (
			("same", [], {"001": [(5, jan, None)], "002": [(5, jan, None)]}, [(5, jan, None)], set()),
			(
				"different",
				[],
				{"001": [(5, jan, None)], "002": [(2, jan, None)]},
				[],
				{("001", jan), ("002", jan)},
			),
			(
				"different since April",
				[],
				{"001": [(5, jan, None)], "002": [(2, apr, None)]},
				[(5, jan, mar)],
				{("001", jan), ("002", apr)},
			),
			(
				"one without a rate",
				[],
				{"001": [(5, jan, None)], "002": [(None, jan, None)]},
				[],
				{("001", jan), ("002", jan)},
			),
			("only without a rate", [], {"001": [(None, jan, None)]}, [], set()),
			("after the national code", [(4, jan, mar)], {"001": [(5, apr, None)]}, [(5, apr, None)], set()),
			("with the national code", [(4, jan, None)], {"001": [(5, apr, None)]}, [], {("001", apr)}),
			("equal to the national code", [(4, jan, None)], {"001": [(4, apr, None)]}, [], set()),
			("joined", [], {"001": [(5, jan, mar)], "002": [(5, apr, None)]}, [(5, jan, None)], set()),
			("gap", [], {"001": [(5, jan, mar), (5, jun, None)]}, [(5, jan, mar), (5, jun, None)], set()),
			(
				"last to start",
				[],
				{"001": [(5, jan, None), (3, apr, None)]},
				[(5, jan, mar), (3, apr, None)],
				set(),
			),
			("last day", [], {"001": [(5, jan, datetime.date.max)]}, [(5, jan, None)], set()),
		):
			with self.subTest(name=name):
				self.assertEqual(iss.merge_municipal_rates(national, municipal), (merged, different))

	def test_accounts(self):
		for in_simples, withheld, payable in (
			(False, False, 50),
			(False, True, 0),
			(True, False, 0),
			(True, True, 0),
		):
			with self.subTest(in_simples=in_simples, withheld=withheld):
				self.assertEqual(iss.get_account_amounts(50, in_simples, withheld), (-50, payable))

	def test_rate_in_the_invoice(self):
		self.assertFalse(iss.has_rate_in_invoice(in_simples=True, withheld=False))
		self.assertTrue(iss.has_rate_in_invoice(in_simples=True, withheld=True))
		self.assertTrue(iss.has_rate_in_invoice(in_simples=False, withheld=False))
		self.assertFalse(iss.is_due_by_rate(taxable=True, has_special_regime=True))

	def test_the_amount_is_not_rounded(self):
		self.assertAlmostEqual(calculate_amount(33.33, 2.5), 0.83325, places=10)


class TestIbsCbs(TestCase):
	standard = IbsCbsRates(10.4, 0.05, 0.05, charged=True, simples_highlight=True)
	test_phase = IbsCbsRates(10.4, 0.05, 0.05, charged=False, simples_highlight=False)

	def test_regimes(self):
		regular, das = Regime.REGULAR, Regime.IN_SIMPLES
		for situation, opted, standard, expected in (
			(NORMAL, False, self.standard, (regular, regular)),
			(SIMPLES, False, self.standard, (das, das)),
			(SIMPLES, True, self.standard, (regular, regular)),
			(SIMPLES, True, self.test_phase, (regular, regular)),
			(SIMPLES, False, self.test_phase, (None, None)),
			(SIMPLES, False, None, (das, das)),
			(ABOVE_SUBLIMIT, False, self.standard, (das, regular)),
			(MEI, True, self.standard, (None, None)),
		):
			with self.subTest(situation=situation.option, opted=opted):
				self.assertEqual(ibs_cbs.get_regimes(situation, opted, standard), expected)

	def test_why_nothing_is_calculated(self):
		for expected, standard, classification, indicator in (
			(None, self.standard, classify(), True),
			(Problem.NO_RATES, None, None, False),
			(Problem.CLASSIFICATION_NOT_IN_NFSE, self.standard, classify(nfse=False), True),
			(Problem.INDICATOR_NOT_IN_NFSE, self.standard, classify(), False),
			(Problem.CLASSIFICATION_NOT_VALID, self.standard, classify(valid_from=day(2027, 4)), True),
			(Problem.CLASSIFICATION_NOT_VALID, self.standard, classify(valid_to=day(2027, 2, 28)), True),
		):
			with self.subTest(expected=expected):
				self.assertEqual(
					ibs_cbs.get_problem(standard, classification, indicator, day(2027, 3)), expected
				)

	def rates(self, public=False, iss_is_known=True, has_cbs=True, **values):
		return ibs_cbs.get_regular_rates(classify(**values), self.standard, has_cbs, public, iss_is_known)

	def test_regular_rates(self):
		rates, problem = self.rates(cst="200", ibs_reduction=30, cbs_reduction=60)
		self.assertIsNone(problem)
		self.assertAlmostEqual(rates.cbs, 4.16)
		self.assertAlmostEqual(rates.ibs_state, 0.035)
		self.assertAlmostEqual(rates.ibs_municipal, 0.035)
		self.assertEqual(self.rates(has_cbs=False)[0].cbs, 0)

	def test_why_there_are_no_regular_rates(self):
		self.assertEqual(self.rates(requires_taxation=False, public=True), (None, None))
		for expected, values in (
			(Problem.OWN_RULES, {"cst": "515"}),
			(Problem.OWN_RULES, {"rate_type": "Fixed Rate", "public": True}),
			(Problem.PUBLIC_ADMINISTRATION, {"public": True, "iss_is_known": False}),
			(Problem.UNKNOWN_ISS, {"iss_is_known": False}),
		):
			with self.subTest(expected=expected):
				self.assertEqual(self.rates(**values), (None, expected))

	def test_revenue_of_the_simples_nacional(self):
		for revenue, expected in (
			(ibs_cbs.DOMESTIC_REVENUE, (True, True, True)),
			("Direct Export Gross Revenue", (True, True, False)),
			(ibs_cbs.NOT_REVENUE, (True, False, False)),
			(ibs_cbs.NOT_IN_SIMPLES, (False, False, False)),
		):
			with self.subTest(revenue=revenue):
				item = classify(simples_revenue=revenue)
				self.assertEqual(
					(item.allowed_in_simples, item.is_simples_revenue, item.has_simples_rates), expected
				)

	def test_the_base_excludes_the_iss(self):
		self.assertEqual(ibs_cbs.get_regular_base(1000, 50), 950)


class TestWithholdings(TestCase):
	def rates(
		self, service_type=PROFESSIONAL, provider=None, payer=None, invoice=None, payment=None, **values
	):
		invoice = invoice or day(2027, 1)
		parties = (Party(**(provider or {})), Party(**(payer or {})))
		return withholdings.get_rates(service_type, *parties, invoice, payment or invoice, **values)

	def test_rates_by_type_of_service(self):
		for service_type, expected in (
			(LABOR, Withholdings(irrf=1, pis=0.65, cofins=3, csll=1)),
			(PROFESSIONAL, Withholdings(irrf=1.5, pis=0.65, cofins=3, csll=1)),
			(COMMISSION, Withholdings(irrf=1.5)),
			(None, Withholdings()),
		):
			with self.subTest(service_type=service_type):
				self.assertEqual(self.rates(service_type), expected)

	def test_pis_and_cofins_end_by_the_day_of_the_payment(self):
		for payment, total in ((day(2027, 2, 28), 4.65), (day(2027, 3), 1)):
			with self.subTest(payment=payment):
				rates = self.rates(invoice=day(2027, 2), payment=payment)
				self.assertAlmostEqual(rates.social_contributions, total)
				self.assertEqual(rates.irrf, 1.5)

	def test_simples_nacional(self):
		for option in (simples.ME_EPP, simples.MEI):
			with self.subTest(option=option):
				self.assertEqual(self.rates(provider={"simples_option": option}), Withholdings())
				self.assertEqual(self.rates(payer={"simples_option": option}), Withholdings())
				# Until 2026 only the PIS, the COFINS and the CSLL were waived for the payer.
				self.assertEqual(
					self.rates(payer={"simples_option": option}, invoice=day(2026, 12, 31)),
					Withholdings(irrf=1.5),
				)
		self.assertEqual(self.rates(provider={"simples_option": simples.NOT_OPTED}), self.rates())

	def test_inss(self):
		option = "simples_option"
		for expected, values in (
			(11, {}),
			(11, {"payer": {option: simples.ME_EPP}}),
			(11, {"payer": {"is_public_administration": True}}),
			(0, {"provider": {option: simples.ME_EPP}, "annex": simples.ANNEX_III}),
			(11, {"provider": {option: simples.ME_EPP}, "annex": simples.ANNEX_IV}),
			(0, {"provider": {option: simples.MEI}, "annex": simples.ANNEX_IV}),
			(0, {"payer": {"is_brazilian_company": False}}),
		):
			with self.subTest(values=values):
				self.assertEqual(self.rates(None, has_inss=True, **values).inss, expected)

	def test_who_does_not_withhold(self):
		for party in ("provider", "payer"):
			self.assertEqual(self.rates(**{party: {"is_brazilian_company": False}}), Withholdings())
		public = {"is_public_administration": True}
		self.assertEqual(self.rates(payer=public), Withholdings())
		for service_type, provider, expected in (
			(LABOR, Party(), withholdings.Problem.PUBLIC_ADMINISTRATION),
			(LABOR, Party(simples.ME_EPP), None),
			(None, Party(), None),
		):
			with self.subTest(service_type=service_type, provider=provider):
				self.assertEqual(withholdings.get_problem(service_type, provider, Party(**public)), expected)
		self.assertIsNone(withholdings.get_problem(LABOR, Party(), Party()))

	def test_minimum(self):
		rates = self.rates(LABOR, has_inss=True)
		for base, inss_base, expected in (
			# 1% of 1,000.00 is 10.00, which is not withheld; 4.65% is.
			(1000, 90.85, {"irrf": 0, "inss": 0}),
			(1000.51, 90.91, {}),
			(215.05, 1000, {"irrf": 0, "pis": 0, "cofins": 0, "csll": 0}),
			(215.20, 1000, {"irrf": 0}),
		):
			with self.subTest(base=base):
				amounts = withholdings.calculate_amounts(rates, base, inss_base)
				amounts = Withholdings(
					**{tax: round(value, 2) for tax, value in dataclasses.asdict(amounts).items()}
				)
				self.assertEqual(
					withholdings.apply_minimum(rates, amounts), dataclasses.replace(rates, **expected)
				)

	def test_amounts(self):
		amounts = withholdings.calculate_amounts(self.rates(LABOR, has_inss=True), 2000, 1000)
		self.assertEqual(amounts, Withholdings(irrf=20, pis=13, cofins=60, csll=20, inss=110))
		self.assertEqual(amounts.social_contributions, 93)


class TestActivities(TestCase):
	def test_suggestions(self):
		services, trade, manufacturing = activities.SERVICES, activities.TRADE, activities.MANUFACTURING
		for cnaes, expected in (
			(["6204000"], [services]),
			(["4781400"], [trade]),
			(["4781400", "6204000", "4751201"], [trade, services]),
			(["2511000", "3311200"], [manufacturing, services]),
			# Vehicle repair and commercial agents are services in the divisions of the trade.
			(["4520001"], [services]),
			(["4619200"], [services]),
			(["4530703"], [trade]),
			(["5611201"], [services, trade]),
			(["0111301"], []),
			(["", None], []),
		):
			with self.subTest(cnaes=cnaes):
				self.assertEqual(activities.suggest_activities(cnaes), expected)

	def test_chart(self):
		for cnae, expected in (("0111301", False), ("9430800", False), ("6204000", True), (None, True)):
			with self.subTest(cnae=cnae):
				self.assertEqual(activities.has_own_chart(cnae), expected)
