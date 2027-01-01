"""ISS rates by municipality and service: lookup and import of the official NFS-e files."""

import csv
import re
from collections import Counter
from datetime import date

import frappe
from frappe import _
from frappe.utils import cstr, getdate, now

from brazil_compliance.core.formats.address import UF_BY_IBGE_CODE
from brazil_compliance.core.taxes.iss import RatePeriod, is_valid_rate, merge_municipal_rates
from brazil_compliance.tables.services import SERVICE_DOCTYPE

DOCTYPE = "BR ISS Rate"
MANUAL = "Manual"
IMPORTED = "Imported"

# Columns used. The portal adds others, so they are found by name.
HEADER = [
	"codigo_ibge",
	"uf",
	"nome_municipio",
	"codigo_servico",
	"incidencia",
	"aliquota",
	"dt_ini",
	"dt_fim",
]
# National code and the municipality's own suffix, `000` when there is none: `01.01.01.000`.
FILE_SERVICE = re.compile(r"(\d{2})\.(\d{2})\.(\d{2})\.(\d{3})")
NO_SUFFIX = "000"
FILE_DATE = re.compile(r"(\d{4}-\d{2}-\d{2})(T\d{2}:\d{2}:\d{2})?")
FILE_RATE = re.compile(r"\d{1,3}([.,]\d+)?")
# Rejected rows kept to be shown; all of them are counted.
MAX_REJECTIONS_SHOWN = 1000


def get_iss_rate(municipality: str, national_service: str, on_date) -> float | None:
	"""ISS rate in force on `on_date`, None when there is none. Does not check permissions.

	A manual rate prevails over an imported one. Among overlapping periods, the last to start prevails.
	"""
	rate = frappe.qb.DocType(DOCTYPE)
	on_date = getdate(on_date)
	found = (
		frappe.qb.from_(rate)
		.select(rate.rate)
		.where(rate.municipality == municipality)
		.where(rate.national_service == national_service)
		.where(rate.from_date <= on_date)
		.where(rate.to_date.isnull() | (rate.to_date >= on_date))
		.orderby(rate.source == MANUAL, order=frappe.qb.desc)
		.orderby(rate.from_date, order=frappe.qb.desc)
		.limit(1)
	).run()
	return found[0][0] if found else None


def read_rows(content: str | bytes) -> list[list[str]]:
	"""Data rows of a state CSV, with the columns of `HEADER`; throws when it is not one."""
	try:
		text = content.decode("utf-8") if isinstance(content, bytes) else content
	except UnicodeDecodeError:
		text = ""
	lines = text.removeprefix("\ufeff").splitlines()
	columns = lines[0].split(";") if lines else []
	if not set(HEADER).issubset(columns):
		frappe.throw(
			_(
				"This is not a rates file of the NFS-e portal. Extract the ZIP file and upload the CSV of a state."
			),
			title=_("Invalid File"),
		)
	positions = [columns.index(column) for column in HEADER]
	rows = []
	for row in csv.reader(lines[1:], delimiter=";", quoting=csv.QUOTE_NONE):
		if len(row) == len(columns):
			rows.append([row[position] for position in positions])
		elif row:
			# Too short or too long: only what identifies the row, which `parse_service` refuses.
			rows.append([row[position] if position < len(row) else "" for position in positions[:4]])
	return rows


def get_state(rows: list[list[str]]) -> str:
	"""UF of the file; throws when it does not have exactly one."""
	states = {UF_BY_IBGE_CODE.get(row[0][:2]) for row in rows}
	if len(states) != 1 or None in states:
		frappe.throw(
			_(
				"The file must have the rates of a single state. Upload the CSV of a state, not the file with all of them."
			),
			title=_("Invalid File"),
		)
	return states.pop()


def suggest_municipalities(state: str, in_file: set[str]) -> list[dict]:
	"""Code and title of the municipalities, in `state`, of the companies and of the addresses of
	companies and customers, when the file has them."""
	codes = set(frappe.get_all("Company", {"country": "Brazil"}, pluck="br_ibge_municipality_code"))
	address, link = frappe.qb.DocType("Address"), frappe.qb.DocType("Dynamic Link")
	codes.update(
		code
		for (code,) in frappe.qb.from_(address)
		.join(link)
		.on((link.parent == address.name) & (link.parenttype == "Address"))
		.select(address.br_ibge_municipality_code)
		.distinct()
		.where(
			link.link_doctype.isin(("Company", "Customer"))
			& (address.country == "Brazil")
			& (address.disabled == 0)
		)
		.run()
	)
	return frappe.get_all(
		"BR Municipality",
		{"name": ["in", [code for code in codes if code in in_file]], "state": state},
		["name", "title"],
		order_by="municipality_name",
	)


def parse_service(row: list[str], services: set[str]) -> tuple[str, str]:
	"""National service and suffix of a row. Raises ValueError with the reason when it is invalid."""
	if len(row) != len(HEADER):
		raise ValueError(_("Wrong number of columns"))
	service_match = FILE_SERVICE.fullmatch(row[3])
	service = "".join(service_match.groups()[:3]) if service_match else ""
	if service not in services:
		raise ValueError(_("Service code is not in the national list"))
	return service, service_match[4]


def parse_rate(row: list[str], service: str) -> float:
	if not row[5]:
		raise ValueError(_("No rate"))
	if not FILE_RATE.fullmatch(row[5]):
		raise ValueError(_("Invalid rate"))
	rate = float(row[5].replace(",", "."))
	if not is_valid_rate(service, rate):
		raise ValueError(_("Rate outside the limits of LC 116"))
	return rate


def parse_period(row: list[str]) -> tuple[date, date | None]:
	start, end = parse_date(row[6]), parse_date(row[7]) if row[7] else None
	if end and end < start:
		raise ValueError(_("The period ends before it starts"))
	return start, end


def parse_date(value: str) -> date:
	match = FILE_DATE.fullmatch(value)
	try:
		return date.fromisoformat(match[1] if match else "")
	except ValueError:
		raise ValueError(_("Invalid date")) from None


def import_rates(rows: list[list[str]], municipalities: list[str] | None) -> dict:
	"""Replace the imported rates of `municipalities` (None: all in the file) with those of `rows`.

	Municipalities without any accepted row keep the rates they have. Returns the counts, the
	municipalities not found, those with every row rejected and the rejected rows with their reasons.
	"""
	in_file = {row[0] for row in rows}
	state = get_state(rows)
	known = set(frappe.get_all("BR Municipality", {"state": state}, pluck="name"))
	chosen = known if municipalities is None else known.intersection(municipalities)
	services = set(frappe.get_all(SERVICE_DOCTYPE, pluck="name"))

	# By municipality and service, and then by suffix.
	national: dict[tuple, list[RatePeriod]] = {}
	municipal: dict[tuple, dict[str, list[RatePeriod]]] = {}
	lines, rejected = {}, {}
	for line, row in enumerate(rows, start=2):
		municipality = row[0]
		if municipality not in chosen and (municipalities is not None or municipality in known):
			continue
		try:
			if municipality not in known:
				raise ValueError(_("Municipality is not in the IBGE table"))
			service, suffix = parse_service(row, services)
			start, end = parse_period(row)
			rate, problem = None, None
			try:
				rate = parse_rate(row, service)
			except ValueError as error:
				problem = error
			key = (municipality, service, suffix, start)
			if key in lines:
				raise problem or ValueError(_("Repeated start date for the same service"))
			if suffix != NO_SUFFIX:
				# Even without a valid rate, which then differs from the ones of the other codes.
				municipal.setdefault(key[:2], {}).setdefault(suffix, []).append((rate, start, end))
				lines[key] = line
			if problem:
				raise problem
			if suffix == NO_SUFFIX:
				national.setdefault(key[:2], []).append((rate, start, end))
				lines[key] = line
		except ValueError as error:
			rejected[line] = cstr(error)

	periods = {key: list(key_periods) for key, key_periods in national.items()}
	for key, codes in municipal.items():
		merged, different = merge_municipal_rates(national.get(key, []), codes)
		if merged:
			periods.setdefault(key, []).extend(merged)
		for suffix, start in different:
			rejected.setdefault(
				lines[(*key, suffix, start)],
				_("Municipal code with a rate different from the others of the same service"),
			)

	timestamp, user = now(), frappe.session.user
	values = [
		(
			frappe.generate_hash(length=16),
			timestamp,
			timestamp,
			user,
			user,
			municipality,
			service,
			rate,
			start,
			end,
			IMPORTED,
		)
		for (municipality, service), key_periods in periods.items()
		for rate, start, end in key_periods
	]
	rejections = []
	for line in sorted(rejected)[:MAX_REJECTIONS_SHOWN]:
		row = rows[line - 2]
		name, code = (row[2], row[3]) if len(row) > 3 else (row[0], "")
		rejections.append({"line": line, "municipality": name, "service": code, "reason": rejected[line]})

	replaced = sorted({municipality for municipality, _service in periods})
	if replaced:
		# Two imports of the same municipality run one after the other.
		municipality_table = frappe.qb.DocType("BR Municipality")
		frappe.qb.from_(municipality_table).select(municipality_table.name).where(
			municipality_table.name.isin(replaced)
		).orderby(municipality_table.name).for_update().run()
		frappe.db.delete(DOCTYPE, {"municipality": ["in", replaced], "source": IMPORTED})
	if values:
		frappe.db.bulk_insert(
			DOCTYPE,
			[
				"name",
				"creation",
				"modified",
				"owner",
				"modified_by",
				"municipality",
				"national_service",
				"rate",
				"from_date",
				"to_date",
				"source",
			],
			values,
			chunk_size=5000,
		)
	return {
		"imported": len(values),
		"rejected": len(rejected),
		"reasons": dict(Counter(rejected.values())),
		"rejections": rejections,
		"missing": get_names(chosen - in_file),
		"all_rejected": get_names((chosen & in_file).difference(replaced)),
	}


def get_names(municipalities: set[str]) -> list[str]:
	if not municipalities:
		return []
	return frappe.get_all(
		"BR Municipality",
		{"name": ["in", list(municipalities)]},
		pluck="municipality_name",
		order_by="municipality_name",
	)
