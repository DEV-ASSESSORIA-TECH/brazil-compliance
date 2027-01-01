"""Simples Nacional: situation, RBT12, factor R, effective rates and limits. CGSN Resolution 140/2018.

The rules for months until February 2027 and from March 2027 are different, see `get_window`.
"""

import datetime
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from enum import Enum, auto

# Values of the Select `br_simples_nacional_option` of Customer and Supplier.
NOT_OPTED = "Não optante"
ME_EPP = "ME/EPP"
MEI = "MEI"

# First day of the rules of CGSN Resolutions 190 and 196/2026, which Resolution 200/2026 suspended in
# January and February of 2027.
NEW_RULES = datetime.date(2027, 3, 1)
# Art. 144-C, § 2º, which was not suspended: what was sold before it and returned since then.
RETURNS_TO_ORIGINAL_MONTH = datetime.date(2027, 1, 1)

ANNEXES = ("I", "II", "III", "IV", "V")
BRACKETS = 6
# Paid out of the Simples Nacional above the sublimit, which is the end of the 5th bracket.
SUBLIMIT_TAXES = ("ICMS", "ISS", "IBS")

# Values of the Select `br_simples_annex` of Item. Goods are always Anexo I.
ANNEX_III, ANNEX_IV, ANNEX_BY_FACTOR = "Anexo III", "Anexo IV", "Anexo III ou V (Fator R)"
ANNEX_OPTIONS = (ANNEX_III, ANNEX_IV, ANNEX_BY_FACTOR)
FACTOR_LIMIT = 0.28

DOMESTIC, EXPORT = "domestic", "export"
MARKETS = (DOMESTIC, EXPORT)

SUBLIMIT, LIMIT = 3_600_000, 4_800_000
NEAR, EXCESS = 0.8, 1.2

START_RATE = 2
"""ISS withheld in the first months of activity, in percent."""
WITHHOLDING_LAG = 2
"""The withheld ISS always uses the 12 months before the previous month."""


@dataclass(frozen=True)
class SimplesNacionalSituation:
	option: str
	"""`Não optante`, `ME/EPP` or `MEI`."""
	federal_taxes_in_simples: bool
	"""Federal taxes are paid in the DAS."""
	iss_in_simples: bool
	"""ISS is paid in the DAS; otherwise it follows the municipality's general rules."""


# First character of the CRT -> situation
SITUATIONS = {
	"1": SimplesNacionalSituation(ME_EPP, federal_taxes_in_simples=True, iss_in_simples=True),
	"2": SimplesNacionalSituation(ME_EPP, federal_taxes_in_simples=True, iss_in_simples=False),
	"3": SimplesNacionalSituation(NOT_OPTED, federal_taxes_in_simples=False, iss_in_simples=False),
	"4": SimplesNacionalSituation(MEI, federal_taxes_in_simples=True, iss_in_simples=True),
}


def situation_from_crt(crt: str | None) -> SimplesNacionalSituation | None:
	"""Situation for a CRT such as `1 - Simples Nacional`; None when it is empty or unknown."""
	return SITUATIONS.get((crt or "").strip()[:1])


@dataclass(frozen=True)
class EffectiveRate:
	"""Rates in percent, without rounding."""

	annex: str
	bracket: int
	nominal_rate: float
	taxes: dict[str, float]
	"""Effective rate of each tax."""

	@property
	def rate(self) -> float:
		"""(RBT12 x nominal rate - deduction) / RBT12, plus the taxes that follow the 5th bracket."""
		return sum(self.taxes.values())

	@property
	def iss(self) -> float:
		return self.taxes.get("ISS", 0)


def calculate_effective_rate(table: Mapping, rbt12: float) -> EffectiveRate:
	"""Effective rate of an annex for the gross revenue of 12 months. `table` has the format of
	`data/simples_nacional_tables.json`.

	Art. 21. Above the sublimit, ICMS, ISS and IBS follow the 5th bracket.
	"""
	rbt12 = max(rbt12, 1)
	brackets = table["brackets"]
	number = next((i for i, bracket in enumerate(brackets) if rbt12 <= bracket["up_to"]), BRACKETS - 1)
	bracket = brackets[number]
	rate = calculate_rate(bracket, rbt12)
	taxes = {tax: rate * share / 100 for tax, share in bracket["shares"].items()}
	if number == BRACKETS - 1:
		fifth = brackets[number - 1]
		fifth_rate = calculate_rate(fifth, rbt12)
		taxes |= {
			tax: fifth_rate * share / 100 for tax, share in fifth["shares"].items() if tax in SUBLIMIT_TAXES
		}
		if "ISS" in taxes:
			taxes["ISS"] = min(taxes["ISS"], table["max_iss_rate"])
	else:
		limit_iss(taxes, table["max_iss_rate"])
	return EffectiveRate(table["annex"], number + 1, bracket["rate"], taxes)


def calculate_rate(bracket: Mapping, rbt12: float) -> float:
	return (rbt12 * bracket["rate"] / 100 - bracket["deduction"]) / rbt12 * 100


def limit_iss(taxes: dict[str, float], maximum: float) -> None:
	"""What passes the maximum of the ISS goes to the other taxes, in proportion."""
	excess = taxes.get("ISS", 0) - maximum
	if excess <= 0:
		return
	others = sum(rate for tax, rate in taxes.items() if tax != "ISS")
	for tax in taxes:
		taxes[tax] = maximum if tax == "ISS" else taxes[tax] * (1 + excess / others)


def add_months(month: datetime.date, count: int) -> datetime.date:
	"""First day of the month `count` months after `month`."""
	index = month.year * 12 + month.month - 1 + count
	return datetime.date(index // 12, index % 12 + 1, 1)


def get_months(first: datetime.date, last: datetime.date) -> list[datetime.date]:
	return [add_months(first, i) for i in range(count_months(first, last))]


def count_months(first: datetime.date, last: datetime.date) -> int:
	"""Months from `first` to `last`, both included; zero or less when `last` comes first."""
	return (last.year - first.year) * 12 + last.month - first.month + 1


def get_window(month: datetime.date, start: datetime.date | None, lag: int | None = None):
	"""Months whose revenue decides the rate of `month`, and the factor that makes them 12 months.

	Before `NEW_RULES`, the 12 months before it; then, the 12 months before the previous month. In the
	first year of activity (`start`), the average of the months since then. Arts. 21 and 22.
	"""
	lag = lag or (2 if month >= NEW_RULES else 1)
	last = add_months(month, -lag)
	if start and count_months(start, month) < 12 + lag:
		if lag == 1 and month == start:
			last = month
		months = get_months(start, last)
		return months, 12 / len(months) if months else 0
	return get_months(add_months(last, -11), last), 1


@dataclass
class Month:
	month: datetime.date
	domestic: float = 0
	export: float = 0
	payroll: float | None = None
	"""None when it was not informed."""
	informed: bool = False
	"""The revenue was typed, and replaces the one of the invoices."""
	recorded: bool = False
	"""Has a `BR Simples Nacional Month`, even without the payroll."""
	missing: bool = False
	"""Before the first invoice, and the revenue was not informed."""

	@property
	def revenue(self) -> float:
		return self.domestic + self.export


def carry_returns(months: Iterable[Month]) -> None:
	"""Returns above the revenue of a month reduce the next ones (art. 17), until a typed revenue.
	`months` are consecutive, with the invoiced revenue in cents."""
	carried = dict.fromkeys(MARKETS, 0)
	for data in months:
		for market in MARKETS:
			if data.informed:
				carried[market] = 0
				continue
			# A sum of cents: this only removes the noise of the binary fractions.
			value = round(getattr(data, market) + carried[market], 2)
			setattr(data, market, max(value, 0))
			carried[market] = min(value, 0)


@dataclass
class Calculation:
	month: datetime.date
	rbt12: dict[str, float]
	factor_r: float | None
	"""None while there is payroll or revenue to inform."""
	missing_revenue: list[datetime.date] = field(default_factory=list)
	missing_payroll: list[datetime.date] = field(default_factory=list)
	tables: Mapping[str, Mapping] = field(default_factory=dict, repr=False)
	"""Table of each annex in force in the month."""

	def get_rate(self, annex: str, market: str = DOMESTIC) -> EffectiveRate | None:
		table = self.tables.get(annex)
		return calculate_effective_rate(table, self.rbt12[market]) if table else None

	def resolve_annex(self, option: str | None) -> str | None:
		"""`III`, `IV` or `V` for a value of `br_simples_annex`; None when it is not known."""
		if option == ANNEX_BY_FACTOR:
			if self.factor_r is None:
				return None
			return "III" if self.factor_r >= FACTOR_LIMIT - 1e-9 else "V"
		return {ANNEX_III: "III", ANNEX_IV: "IV"}.get(option)


def calculate_month(
	history: Mapping[datetime.date, Month],
	month: datetime.date,
	start: datetime.date | None,
	tables: Mapping[str, Mapping],
	lag: int | None = None,
) -> Calculation | None:
	"""RBT12, without rounding, and factor R. None before the start of activity."""
	if start and month < start:
		return None
	window, factor = get_window(month, start, lag)
	months = [history[item] for item in window]
	missing_payroll = [data.month for data in months if data.payroll is None]
	missing_revenue = [data.month for data in months if data.missing]
	factor_r = None
	if not missing_payroll and not missing_revenue:
		payroll = sum(data.payroll for data in months)
		revenue = sum(data.revenue for data in months)
		factor_r = get_factor_r(payroll, revenue, has_months=bool(months))
	return Calculation(
		month=month,
		rbt12={market: sum(getattr(data, market) for data in months) * factor for market in MARKETS},
		factor_r=factor_r,
		missing_revenue=missing_revenue,
		missing_payroll=missing_payroll,
		tables=tables,
	)


def get_factor_r(payroll: float, revenue: float, has_months: bool = True) -> float:
	"""Payroll divided by revenue, with the values that art. 26 gives when one of them is zero."""
	if not has_months:
		return FACTOR_LIMIT
	if payroll > 0 and revenue > 0:
		return payroll / revenue
	return FACTOR_LIMIT if payroll > 0 else 0.01


class RateProblem(Enum):
	"""Why the effective rate of an invoice is not known."""

	BEFORE_START = auto()
	NO_ANNEX = auto()
	MISSING_REVENUE = auto()
	MISSING_PAYROLL = auto()
	DIFFERENT_ANNEXES = auto()
	NO_TABLE = auto()


def find_rate(
	calculation: Calculation | None, options: Collection[str | None]
) -> tuple[EffectiveRate | None, RateProblem | None]:
	"""Effective rate of services with these values of `br_simples_annex`, or why it is not known."""
	if not calculation:
		return None, RateProblem.BEFORE_START
	if None in options or "" in options:
		return None, RateProblem.NO_ANNEX
	if calculation.missing_revenue:
		return None, RateProblem.MISSING_REVENUE
	if ANNEX_BY_FACTOR in options and calculation.missing_payroll:
		return None, RateProblem.MISSING_PAYROLL
	resolved = {calculation.resolve_annex(option) for option in options}
	if len(resolved) != 1:
		return None, RateProblem.DIFFERENT_ANNEXES
	rate = calculation.get_rate(resolved.pop())
	return rate, None if rate else RateProblem.NO_TABLE


def uses_start_rate(start: datetime.date | None, month: datetime.date) -> bool:
	"""Art. 27: the withheld ISS is `START_RATE` in the month of start of activity and, from `NEW_RULES`, also
	in the next one."""
	if not start:
		return False
	age = count_months(start, month)
	return age == 1 or (age == 2 and month >= NEW_RULES)


def get_limits(start: datetime.date | None, year: int) -> tuple[float, float]:
	"""Sublimit and limit of a year, in proportion to the months of activity in the first one."""
	months = 13 - start.month if start and start.year == year else 12
	return SUBLIMIT / 12 * months, LIMIT / 12 * months


def get_level(revenue: float, sublimit: float, limit: float) -> int:
	"""0 below 80% of the sublimit; then 1 near it, 2 above it, 3 more than 20% above it, 4 above the
	limit and 5 more than 20% above the limit."""
	return sum(
		revenue > value for value in (sublimit * NEAR, sublimit, sublimit * EXCESS, limit, limit * EXCESS)
	)
