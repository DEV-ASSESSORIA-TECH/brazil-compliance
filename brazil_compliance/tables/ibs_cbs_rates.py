"""IBS and CBS rates by date, and whether the taxes are charged or only highlighted as a test.

The rates are read from the packaged snapshot; `BR IBS CBS Rate` shows it in the desk.
"""

import re
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cache

from frappe.utils import getdate

from brazil_compliance.tables.catalog import sync_records
from brazil_compliance.tables.services import read_snapshot

DOCTYPE = "BR IBS CBS Rate"
RATE_FIELDS = ("cbs_rate", "ibs_state_rate", "ibs_municipal_rate")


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


@cache
def read_rates() -> dict:
	"""Read and validate the packaged periods. Cached: the callers do not change it."""
	snapshot = read_snapshot("ibs_cbs_rates.json", "rates", re.compile(r"\d{4}-\d{2}-\d{2}"), "legal_basis")
	next_start = None
	for period in snapshot["rates"]:
		start, end = date.fromisoformat(period["code"]), date.fromisoformat(period["valid_to"])
		if (
			end < start
			or (next_start and start != next_start)
			or not all(0 <= period[field] <= 100 for field in RATE_FIELDS)
		):
			raise ValueError(f"Invalid record in ibs_cbs_rates.json: {period!r}")
		next_start = end + timedelta(days=1)
	return snapshot


def get_ibs_cbs_rates(on_date) -> IbsCbsRates | None:
	"""Rates in force on `on_date`; None out of the periods whose rates are already set."""
	day = str(getdate(on_date))
	for period in read_rates()["rates"]:
		if period["code"] <= day <= period["valid_to"]:
			return IbsCbsRates(
				**{field: period[field] for field in RATE_FIELDS},
				charged=bool(period["charged"]),
				simples_highlight=bool(period["simples_highlight"]),
			)
	return None


def sync_ibs_cbs_rates() -> dict[str, int]:
	"""Converge the DocType to the packaged periods; safe to run repeatedly."""
	snapshot = read_rates()
	return sync_records(
		DOCTYPE,
		{
			period["code"]: {
				"title": period["code"],
				"valid_from": period["code"],
				**{field: value for field, value in period.items() if field != "code"},
				"snapshot_version": snapshot["snapshot_version"],
				"reference_date": snapshot["reference_date"],
			}
			for period in snapshot["rates"]
		},
	)
