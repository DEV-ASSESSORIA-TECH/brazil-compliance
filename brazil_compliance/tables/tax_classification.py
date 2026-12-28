"""Tax classification (cClassTrib and CST) and operation indicators (cIndOp) of the IBS and CBS."""

import re

from brazil_compliance.tables.catalog import sync_records
from brazil_compliance.tables.services import read_snapshot

CLASSIFICATION_DOCTYPE = "BR Tax Classification"
INDICATOR_DOCTYPE = "BR Operation Indicator"
CODE_PATTERN = re.compile(r"[0-9]{6}")
# Values of the Select `simples_revenue`, in the order of the official indicator (tpRBSN).
DOMESTIC_REVENUE = "Domestic Gross Revenue"
NOT_REVENUE = "Not Gross Revenue"
NOT_IN_SIMPLES = "Not Allowed in Simples Nacional"
SIMPLES_REVENUES = (
	NOT_REVENUE,
	DOMESTIC_REVENUE,
	"Domestic Gross Revenue without IBS and CBS",
	"Direct Export Gross Revenue",
	"Indirect Export Gross Revenue",
	"Domestic and Export Gross Revenue",
	NOT_IN_SIMPLES,
)
RATE_TYPES = ("Fixed Rate", "Standard Rate", "No Rate", "National Uniform", "Sector Uniform")


def read_classifications() -> dict:
	snapshot = read_snapshot("tax_classifications.json", "classifications", CODE_PATTERN)
	for record in snapshot["classifications"]:
		if (
			record["cst"] != record["code"][:3]
			or record["rate_type"] not in RATE_TYPES
			or record["simples_revenue"] not in SIMPLES_REVENUES
			or not all(0 <= record[field] <= 100 for field in ("ibs_reduction", "cbs_reduction"))
			or not record["valid_from"]
			or (record["valid_to"] and record["valid_to"] < record["valid_from"])
		):
			raise ValueError(f"Invalid record in tax_classifications.json: {record!r}")
	return snapshot


def read_indicators() -> dict:
	snapshot = read_snapshot("operation_indicators.json", "indicators", CODE_PATTERN, "operation_type")
	for indicator in snapshot["indicators"]:
		if not (indicator["supply"] and indicator["place"] and indicator["legal_basis"]):
			raise ValueError(f"Invalid record in operation_indicators.json: {indicator!r}")
	return snapshot


def get_indicator_title(indicator: dict) -> str:
	"""Several indicators have the same type of operation, and only the place tells them apart."""
	place = indicator["nfse_ibs_location"] or indicator["place"]
	return f"{indicator['code']} - {indicator['operation_type']} ({place})"


def sync_tax_classification() -> dict[str, dict[str, int]]:
	"""Converge the tables to the packaged snapshots; safe to run repeatedly."""
	classifications, indicators = read_classifications(), read_indicators()
	return {
		CLASSIFICATION_DOCTYPE: sync_records(
			CLASSIFICATION_DOCTYPE,
			{
				record["code"]: {
					"classification_code": record["code"],
					"title": f"{record['code']} - {record['description']}",
					**{field: value for field, value in record.items() if field != "code"},
					"snapshot_version": classifications["snapshot_version"],
					"reference_date": classifications["reference_date"],
				}
				for record in classifications["classifications"]
			},
		),
		INDICATOR_DOCTYPE: sync_records(
			INDICATOR_DOCTYPE,
			{
				indicator["code"]: {
					"indicator_code": indicator["code"],
					"title": get_indicator_title(indicator),
					**{field: value for field, value in indicator.items() if field != "code"},
					"snapshot_version": indicators["snapshot_version"],
					"reference_date": indicators["reference_date"],
				}
				for indicator in indicators["indicators"]
			},
		),
	}
