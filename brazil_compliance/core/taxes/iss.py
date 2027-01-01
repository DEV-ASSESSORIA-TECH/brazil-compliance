"""ISS of services: limits of the rate, withholding and the amount of each account."""

from datetime import date, timedelta
from enum import Enum, auto

from brazil_compliance.core.taxes.simples import MEI, SimplesNacionalSituation

# Art. 8, II and art. 8-A of LC 116/2003.
MAX_RATE = 5
MIN_RATE = 2
ITEMS_WITHOUT_MIN_RATE = ("07.02", "07.05", "16.01")


def is_valid_rate(national_service: str, rate: float) -> bool:
	"""Between 2% and 5%; three items of LC 116 have no minimum. `national_service` is `010101`."""
	item = f"{national_service[:2]}.{national_service[2:4]}"
	return (0 if item in ITEMS_WITHOUT_MIN_RATE else MIN_RATE) <= rate <= MAX_RATE


# Rate, first and last day. Without a last day it is still in force.
RatePeriod = tuple[float | None, date, date | None]


def merge_municipal_rates(
	national: list[RatePeriod], municipal: dict[str, list[RatePeriod]]
) -> tuple[list[RatePeriod], set[tuple[str, date]]]:
	"""Rates of a service that the municipality splits into codes of its own, given by code in `municipal`.

	Each period has a rate only while all the codes in force have the same one, and the national code has
	none, because then that is the one used. No rate (None) counts as a different one. Also returns the code
	and the first day of the rates that differ from the others.
	"""
	rows = [*national, *(row for code_rows in municipal.values() for row in code_rows)]
	starts = {start for _rate, start, _end in rows}
	starts.update(end + timedelta(days=1) for _rate, _start, end in rows if end and end < date.max)
	starts = sorted(starts)

	merged, different = [], set()
	for start, following in zip(starts, [*starts[1:], None], strict=True):
		end = following - timedelta(days=1) if following else None
		in_force = {
			code: row for code, code_rows in municipal.items() if (row := get_rate_in_force(code_rows, start))
		}
		rates = {rate for rate, _start, _end in in_force.values()}
		if general := get_rate_in_force(national, start):
			different.update((code, row[1]) for code, row in in_force.items() if row[0] != general[0])
		elif len(rates) > 1:
			different.update((code, row[1]) for code, row in in_force.items())
		elif rates and (rate := rates.pop()) is not None:
			previous = merged[-1] if merged else None
			if previous and previous[0] == rate and previous[2] == start - timedelta(days=1):
				merged[-1] = (rate, previous[1], end)
			else:
				merged.append((rate, start, end))
	return merged, different


def get_rate_in_force(rows: list[RatePeriod], on_date: date) -> RatePeriod | None:
	"""Among overlapping periods, the last to start prevails."""
	in_force = [row for row in rows if row[1] <= on_date and (row[2] is None or on_date <= row[2])]
	return max(in_force, key=lambda row: row[1], default=None)


class WithholdingProblem(Enum):
	"""Why the NFS-e refuses the withholding."""

	NOT_TAXABLE = auto()
	MEI = auto()
	SPECIAL_REGIME = auto()


def get_withholding_problem(
	taxable: bool, situation: SimplesNacionalSituation | None, has_special_regime: bool
) -> WithholdingProblem | None:
	if not taxable:
		return WithholdingProblem.NOT_TAXABLE
	if situation and situation.option == MEI:
		return WithholdingProblem.MEI
	if has_special_regime:
		return WithholdingProblem.SPECIAL_REGIME
	return None


def is_due_by_rate(taxable: bool, has_special_regime: bool) -> bool:
	"""A special regime has its own way to calculate the ISS."""
	return taxable and not has_special_regime


def has_rate_in_invoice(in_simples: bool, withheld: bool) -> bool:
	"""What is paid in the DAS has a rate in the invoice only when the customer withholds it."""
	return not in_simples or withheld


def get_account_amounts(amount: float, in_simples: bool, withheld: bool) -> tuple[float, float]:
	"""Signed amounts that the taxes of the invoice have in the expense and in the payable account."""
	return -amount, 0 if in_simples or withheld else amount
