"""Federal withholdings of services between companies: IRRF, PIS, COFINS, CSLL and INSS.

Lei 10.833/2003 (arts. 30 to 32), Decreto 9.580/2018 (arts. 714 to 718), Lei 8.212/1991 (art. 31) and the
Instruções Normativas RFB 2.356/2026 and 2.110/2022.
"""

import datetime
from dataclasses import dataclass, replace
from enum import Enum, auto

from brazil_compliance.core.taxes import calculate_amount
from brazil_compliance.core.taxes.simples import ANNEX_IV, ME_EPP, MEI

# Values of the Select `br_withholding_type` of Item.
LABOR = "Limpeza, manutenção, segurança ou mão de obra"
PROFESSIONAL = "Serviço profissional ou assessoria"
COMMISSION = "Comissão, corretagem ou publicidade"
SERVICE_TYPES = (LABOR, PROFESSIONAL, COMMISSION)

IRRF_RATES = {LABOR: 1, PROFESSIONAL: 1.5, COMMISSION: 1.5}
# Commissions and advertising only have IRRF.
SOCIAL_CONTRIBUTION_TYPES = (LABOR, PROFESSIONAL)
PIS_RATE, COFINS_RATE, CSLL_RATE = 0.65, 3, 1
INSS_RATE = 11

# Last day of the PIS and of the COFINS, replaced by the CBS. What counts is the day of the payment.
LAST_PIS_COFINS_DATE = datetime.date(2027, 2, 28)
# From here a payer in Simples Nacional does not withhold the IRRF (IN RFB 2.356/2026, art. 27).
SIMPLES_PAYER_WITHOUT_IRRF = datetime.date(2027, 1, 1)
MINIMUM = 10
"""The IRRF and the sum of the social contributions are withheld above it; the INSS, from it."""


@dataclass(frozen=True)
class Party:
	"""Who provides or who pays for the service."""

	simples_option: str | None = None
	"""`Não optante`, `ME/EPP` or `MEI`. Without it, the party is treated as outside Simples Nacional."""
	is_brazilian_company: bool = True
	is_public_administration: bool = False

	@property
	def in_simples(self) -> bool:
		return self.simples_option in (ME_EPP, MEI)


@dataclass(frozen=True)
class Withholdings:
	"""A value for each tax: rates in percent or amounts."""

	irrf: float = 0
	pis: float = 0
	cofins: float = 0
	csll: float = 0
	inss: float = 0

	@property
	def social_contributions(self) -> float:
		"""PIS, COFINS and CSLL, collected together in the same DARF."""
		return self.pis + self.cofins + self.csll


class Problem(Enum):
	"""Why the IRRF, the PIS, the COFINS and the CSLL are not known."""

	PUBLIC_ADMINISTRATION = auto()


def get_problem(service_type: str | None, provider: Party, payer: Party) -> Problem | None:
	"""Public bodies withhold by another table, which depends on the body and on what is supplied."""
	due = service_type and provider.is_brazilian_company and not provider.in_simples
	return Problem.PUBLIC_ADMINISTRATION if due and payer.is_public_administration else None


def get_rates(
	service_type: str | None,
	provider: Party,
	payer: Party,
	invoice_date: datetime.date,
	payment_date: datetime.date,
	has_inss: bool = False,
	annex: str | None = None,
) -> Withholdings:
	"""Rates before the minimum amount, see `apply_minimum`.

	`has_inss` tells that the service is a labor assignment or contract work, and `annex` is the one of
	the service in Simples Nacional.
	"""
	if not (provider.is_brazilian_company and payer.is_brazilian_company):
		return Withholdings()
	# In Simples Nacional only the Anexo IV pays the INSS outside the DAS (IN RFB 2.110/2022, arts. 166 and 167).
	inss_applies = not provider.in_simples or (provider.simples_option == ME_EPP and annex == ANNEX_IV)
	rates = Withholdings(inss=INSS_RATE if has_inss and inss_applies else 0)
	if provider.in_simples or payer.is_public_administration or not service_type:
		return rates

	if not payer.in_simples or invoice_date < SIMPLES_PAYER_WITHOUT_IRRF:
		rates = replace(rates, irrf=IRRF_RATES[service_type])
	if not payer.in_simples and service_type in SOCIAL_CONTRIBUTION_TYPES:
		rates = replace(rates, csll=CSLL_RATE)
		if payment_date <= LAST_PIS_COFINS_DATE:
			rates = replace(rates, pis=PIS_RATE, cofins=COFINS_RATE)
	return rates


def calculate_amounts(rates: Withholdings, base: float, inss_base: float) -> Withholdings:
	return Withholdings(
		irrf=calculate_amount(base, rates.irrf),
		pis=calculate_amount(base, rates.pis),
		cofins=calculate_amount(base, rates.cofins),
		csll=calculate_amount(base, rates.csll),
		inss=calculate_amount(inss_base, rates.inss),
	)


def apply_minimum(rates: Withholdings, amounts: Withholdings) -> Withholdings:
	"""Rates without the ones whose amount, already rounded by the caller, is too small to be withheld."""
	if amounts.irrf <= MINIMUM:
		rates = replace(rates, irrf=0)
	# A sum of cents: `round` only removes the error of the binary fractions.
	if round(amounts.social_contributions, 2) <= MINIMUM:
		rates = replace(rates, pis=0, cofins=0, csll=0)
	if amounts.inss < MINIMUM:
		rates = replace(rates, inss=0)
	return rates
