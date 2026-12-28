"""IBS and CBS of services: who highlights them, rates and base, as in the NFS-e layout."""

import datetime
from dataclasses import dataclass
from enum import Enum, auto

from brazil_compliance.core.taxes.simples import ME_EPP, NOT_OPTED, SimplesNacionalSituation

# Before 2027 the base also excludes PIS and COFINS, which the invoice does not have.
FIRST_DATE = datetime.date(2027, 1, 1)
# Full and reduced taxation. The other taxed operations have rates or rules of their own.
CALCULATED_CST = ("000", "200")
STANDARD_RATE = "Standard Rate"

# Values of the Select `simples_revenue`, as the official indicator (tpRBSN) defines them.
DOMESTIC_REVENUE = "Domestic Gross Revenue"
NOT_REVENUE = "Not Gross Revenue"
NOT_IN_SIMPLES = "Not Allowed in Simples Nacional"


class Regime(Enum):
	"""How a company pays each tax."""

	REGULAR = auto()
	IN_SIMPLES = auto()


@dataclass(frozen=True)
class IbsCbsRates:
	"""Standard rates in percent, before the reduction of the tax classification."""

	cbs_rate: float
	ibs_state_rate: float
	ibs_municipal_rate: float
	charged: bool
	"""False while the highlight in the documents is only a test."""
	simples_highlight: bool
	"""Whether Simples Nacional companies out of the regular regime must highlight the taxes."""


@dataclass(frozen=True)
class Classification:
	"""What the calculation needs from a tax classification (cClassTrib)."""

	cst: str
	nfse: bool
	"""Accepted in the NFS-e."""
	requires_taxation: bool
	rate_type: str
	ibs_reduction: float
	cbs_reduction: float
	simples_revenue: str
	valid_from: datetime.date
	valid_to: datetime.date | None = None

	def is_valid_on(self, day: datetime.date) -> bool:
		return self.valid_from <= day and (not self.valid_to or day <= self.valid_to)

	@property
	def allowed_in_simples(self) -> bool:
		return self.simples_revenue != NOT_IN_SIMPLES

	@property
	def is_simples_revenue(self) -> bool:
		return self.simples_revenue not in (NOT_IN_SIMPLES, NOT_REVENUE)

	@property
	def has_simples_rates(self) -> bool:
		"""The DAS has IBS and CBS over this revenue; over the others, their rates are zero."""
		return self.simples_revenue == DOMESTIC_REVENUE


@dataclass(frozen=True)
class RegularRates:
	"""Rates in percent of the regular regime, without rounding."""

	cbs: float
	ibs_state: float
	ibs_municipal: float


class Problem(Enum):
	"""Why a tax is not calculated."""

	NO_RATES = auto()
	CLASSIFICATION_NOT_IN_NFSE = auto()
	INDICATOR_NOT_IN_NFSE = auto()
	CLASSIFICATION_NOT_VALID = auto()
	OWN_RULES = auto()
	PUBLIC_ADMINISTRATION = auto()
	UNKNOWN_ISS = auto()
	NOT_IN_SIMPLES = auto()


def get_regimes(
	situation: SimplesNacionalSituation, opted_for_regular: bool, standard: IbsCbsRates | None
) -> tuple[Regime | None, Regime | None]:
	"""How the company pays the CBS and the IBS; None when it does not have to highlight them.
	`standard` is None when there are no rates for the date."""
	if situation.option == NOT_OPTED:
		return Regime.REGULAR, Regime.REGULAR
	if situation.option != ME_EPP:
		return None, None
	if opted_for_regular:
		return Regime.REGULAR, Regime.REGULAR
	# Without rates for the date it is not known, and `get_problem` tells it.
	if standard and not standard.simples_highlight:
		return None, None
	# Above the sublimit only the IBS leaves the Simples Nacional.
	return Regime.IN_SIMPLES, Regime.IN_SIMPLES if situation.iss_in_simples else Regime.REGULAR


def get_problem(
	standard: IbsCbsRates | None,
	classification: Classification | None,
	indicator_in_nfse: bool,
	day: datetime.date,
) -> Problem | None:
	"""Why nothing can be calculated, in any regime. Only without rates the classification can be None."""
	if not standard:
		return Problem.NO_RATES
	if not classification.nfse:
		return Problem.CLASSIFICATION_NOT_IN_NFSE
	if not indicator_in_nfse:
		return Problem.INDICATOR_NOT_IN_NFSE
	if not classification.is_valid_on(day):
		return Problem.CLASSIFICATION_NOT_VALID
	return None


def get_regular_rates(
	classification: Classification,
	standard: IbsCbsRates,
	has_cbs: bool,
	to_public_administration: bool,
	iss_is_known: bool,
) -> tuple[RegularRates | None, Problem | None]:
	"""Standard rates with the reduction of the classification, or why they do not apply. Both are None
	when the operation is not taxed."""
	if not classification.requires_taxation:
		return None, None
	if classification.cst not in CALCULATED_CST or classification.rate_type != STANDARD_RATE:
		return None, Problem.OWN_RULES
	if to_public_administration:
		return None, Problem.PUBLIC_ADMINISTRATION
	if not iss_is_known:
		return None, Problem.UNKNOWN_ISS
	ibs_factor = 1 - classification.ibs_reduction / 100
	cbs_factor = 1 - classification.cbs_reduction / 100
	return RegularRates(
		cbs=standard.cbs_rate * cbs_factor if has_cbs else 0,
		ibs_state=standard.ibs_state_rate * ibs_factor,
		ibs_municipal=standard.ibs_municipal_rate * ibs_factor,
	), None


def get_regular_base(services: float, iss: float) -> float:
	"""The base excludes the ISS. In the Simples Nacional, the gross revenue includes it."""
	return services - iss
