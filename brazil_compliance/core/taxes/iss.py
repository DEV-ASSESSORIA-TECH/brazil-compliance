"""ISS of services: limits of the rate, withholding and the amount of each account."""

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
