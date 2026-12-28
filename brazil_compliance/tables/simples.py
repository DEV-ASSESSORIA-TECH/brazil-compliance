"""Simples Nacional tables (Anexos I to V) in the packaged snapshot.

The calculations read the snapshot; `BR Simples Nacional Table` shows it in the desk.
"""

import json
from functools import cache
from pathlib import Path

import frappe
from frappe.utils import cstr, getdate

from brazil_compliance.core.taxes.simples import ANNEXES, BRACKETS, EffectiveRate, calculate_effective_rate

DOCTYPE = "BR Simples Nacional Table"
SNAPSHOT_PATH = Path(__file__).parents[1] / "data" / "simples_nacional_tables.json"

TAXES = ("ICMS", "ISS", "IBS")
TAXES = ("IRPJ", "CSLL", "COFINS", "PIS", "CBS", "CPP", "IPI", "ICMS", "ISS", "IBS")


@cache
def read_snapshot() -> dict:
	"""Read and validate the packaged tables. Cached: the callers do not change it."""
	snapshot = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
	if not snapshot.get("snapshot_version") or not snapshot.get("tables"):
		raise ValueError("Simples Nacional snapshot is incomplete")
	for table in snapshot["tables"]:
		brackets = table["brackets"]
		limits = [bracket["up_to"] for bracket in brackets]
		valid = (
			table["annex"] in ANNEXES
			and len(brackets) == BRACKETS
			and limits == sorted(set(limits))
			and all(set(bracket["shares"]) <= set(TAXES) for bracket in brackets)
			and all(abs(sum(bracket["shares"].values()) - 100) < 0.001 for bracket in brackets)
		)
		if not valid:
			raise ValueError(f"Invalid Simples Nacional table: {table['annex']} {table['valid_from']}")
	return snapshot


def get_table(annex: str, on_date) -> dict | None:
	"""Table of `annex`, such as `III`, in force on `on_date`; None out of the years of the snapshot."""
	day = str(getdate(on_date))
	for table in read_snapshot()["tables"]:
		if table["annex"] == annex and table["valid_from"] <= day <= (table["valid_to"] or day):
			return table
	return None


def get_tables(on_date) -> dict[str, dict]:
	"""Table of each annex in force on `on_date`."""
	return {annex: table for annex in ANNEXES if (table := get_table(annex, on_date))}


def get_effective_rate(annex: str, rbt12: float, on_date) -> EffectiveRate | None:
	"""Effective rate for the gross revenue of 12 months; None without a table on `on_date`."""
	table = get_table(annex, on_date)
	return calculate_effective_rate(table, rbt12) if table else None


def get_name(table: dict) -> str:
	return f"Anexo {table['annex']} - {table['valid_from'][:4]}"


def sync_simples_tables() -> dict[str, int]:
	"""Converge the DocType to the packaged tables; safe to run repeatedly."""
	snapshot = read_snapshot()
	result = {"inserted": 0, "updated": 0, "deleted": 0, "unchanged": 0}
	expected = {get_name(table): table for table in snapshot["tables"]}
	existing = set(frappe.get_all(DOCTYPE, pluck="name", limit=0))
	for name in existing - expected.keys():
		frappe.delete_doc(DOCTYPE, name, ignore_permissions=True, force=True)
		result["deleted"] += 1
	for name, table in expected.items():
		doc = frappe.get_doc(DOCTYPE, name) if name in existing else frappe.new_doc(DOCTYPE)
		before = get_content(doc)
		doc.update(
			{
				"title": name,
				"annex": f"Anexo {table['annex']}",
				"valid_from": table["valid_from"],
				"valid_to": table["valid_to"],
				"max_iss_rate": table["max_iss_rate"],
				"source": table["source"],
				"source_url": table["source_url"],
				"snapshot_version": snapshot["snapshot_version"],
			}
		)
		doc.set(
			"brackets",
			[
				{
					"up_to": bracket["up_to"],
					"nominal_rate": bracket["rate"],
					"deduction": bracket["deduction"],
					**{tax.lower(): bracket["shares"].get(tax, 0) for tax in TAXES},
				}
				for bracket in table["brackets"]
			],
		)
		if name in existing and get_content(doc) == before:
			result["unchanged"] += 1
			continue
		doc.save(ignore_permissions=True)
		result["updated" if name in existing else "inserted"] += 1
	return result


def get_content(doc) -> list:
	fields = ("title", "annex", "valid_from", "valid_to", "source", "source_url", "snapshot_version")
	numbers = ("up_to", "nominal_rate", "deduction", *(tax.lower() for tax in TAXES))
	return [
		*(cstr(doc.get(field)) for field in fields),
		float(doc.max_iss_rate or 0),
		*([float(row.get(field) or 0) for field in numbers] for row in doc.brackets),
	]
