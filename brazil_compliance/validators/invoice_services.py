"""Services of a sales invoice by NFS-e: a document has only one national tax code, NBS and classification.

`get_parts` separates the items in the rows of `br_services` and returns, for each row, an object with the
same `br_` fields as the invoice, over which the ISS, the IBS and the CBS are calculated. An invoice with a
single group is its own part: its fields are the ones of the form, and the row only repeats them.
"""

import frappe
from frappe.utils import cint, flt

from brazil_compliance.core.taxes.simples import ME_EPP, situation_from_crt
from brazil_compliance.tables.services import format_service

TABLE = "br_services"
DOCTYPE = "BR Invoice Service"
# Item field with the number (`idx`) of its row.
NUMBER = "br_service_number"
# Values of the Select `br_iss_taxation`.
TAXABLE = "Tributável"
NOT_SUBJECT = "Não Incidência"

# Chosen in the invoice for all the services, or in the row of one of them. `default_<field>` has what the
# row would have without a choice of its own.
CHOICES = (
	"iss_taxation",
	"service_municipality",
	"iss_withheld",
	"tax_classification",
	"operation_indicator",
)
RATES = (
	"iss_rate",
	"cbs_rate",
	"ibs_state_rate",
	"ibs_municipal_rate",
	"simples_cbs_rate",
	"simples_ibs_rate",
)
AMOUNTS = (
	"iss_base",
	"iss_amount",
	"ibs_cbs_base",
	"cbs_amount",
	"ibs_state_amount",
	"ibs_municipal_amount",
	"simples_revenue",
	"simples_cbs_amount",
	"simples_ibs_amount",
)
# Fields of the row; the invoice has the same ones, with the prefix `br_`.
FIELDS = (*CHOICES, "iss_municipality", "iss_rate_from_table", "ibs_cbs_cst", *RATES, *AMOUNTS)


class ServiceInvoice:
	"""The part of an invoice that goes in one NFS-e. What it does not have comes from the invoice."""

	def __init__(self, invoice, row, items, before=None, original=None):
		self.invoice = invoice
		self.row = row
		self.items = items
		self.before = before
		# Row of the returned invoice.
		self.original = original
		# Kept between the hooks, unlike this object.
		self.flags = row.flags
		self.update({f"br_{field}": row.get(field) for field in FIELDS})
		# The row already has its default: whatever it has is a choice for the calculations.
		self.update({f"br_default_{field}": None for field in CHOICES})
		if not get_choice(invoice, "service_municipality") and not is_chosen(row, "service_municipality"):
			# This default comes from the service and the addresses: `set_municipalities` finds it again.
			self.br_default_service_municipality = row.default_service_municipality

	def __getattr__(self, name):
		if name.startswith("__") or name == "invoice":
			raise AttributeError(name)
		return self.invoice.get(name)

	def get(self, name, default=None):
		value = getattr(self, name)
		return default if value is None else value

	def set(self, name, value):
		setattr(self, name, value)

	def update(self, values):
		self.__dict__.update(values)

	def precision(self, fieldname):
		return self.invoice.precision(fieldname)

	def get_doc_before_save(self):
		return self.before


def get_service_rows(doc) -> list:
	return [row for row in doc.items if row.get("br_national_service")]


def get_parts(doc) -> list:
	"""The invoice itself when all its services go in one NFS-e, otherwise one part for each. Updates the
	table, and can be called again at any time."""
	groups = {}
	for item in get_service_rows(doc):
		groups.setdefault(get_key(doc, item), []).append(item)
	if not groups:
		clear_rows(doc)
		return []

	previous = list(doc.get(TABLE) or [])
	before = doc.get_doc_before_save()
	was_single = len(previous) == 1
	if len(groups) > 1 and was_single and has_no_iss(previous[0].national_service):
		# It came from the only service that the invoice had.
		if doc.br_iss_taxation == NOT_SUBJECT:
			doc.br_iss_taxation = TAXABLE
	rows = match_rows(doc, groups, previous)
	if len(groups) == 1:
		if len(previous) > 1:
			keep_choices(doc, rows[0])
		set_rows(doc, rows, groups.values())
		copy_to_row(doc, rows[0])
		return [doc]
	doc.br_iss_taxation = doc.get("br_iss_taxation") or TAXABLE
	for row, key in zip(rows, groups, strict=True):
		set_defaults(doc, row, key)
	set_rows(doc, rows, groups.values())
	return [
		ServiceInvoice(doc, row, items, get_previous_part(before, row))
		for row, items in zip(rows, groups.values(), strict=True)
	]


def is_divided(parts: list) -> bool:
	return bool(parts) and isinstance(parts[0], ServiceInvoice)


def get_key(doc, item) -> tuple:
	"""What an NFS-e has only once. The annex matters only where it changes the rates."""
	situation = situation_from_crt(frappe.get_cached_doc("Company", doc.company).get("br_crt"))
	in_simples = bool(situation and situation.option == ME_EPP)
	return (
		item.br_national_service,
		item.get("br_nbs") or None,
		(item.get("br_simples_annex") or None) if in_simples else None,
		*(
			get_choice(doc, field) or item.get(f"br_{field}") or None
			for field in ("tax_classification", "operation_indicator")
		),
	)


def get_row_key(row) -> tuple:
	return (
		row.national_service,
		row.nbs or None,
		row.simples_annex or None,
		row.default_tax_classification or None,
		row.default_operation_indicator or None,
	)


def get_choice(doc, field: str):
	"""What the user chose in the invoice, for all the services. None when it has only a default."""
	value = doc.get(f"br_{field}")
	return value if value and value != doc.get(f"br_default_{field}") else None


def match_rows(doc, groups: dict, previous: list) -> list:
	"""The row that each group had, or a new one. When the whole key is not found, because the classification
	or the item changed, a row follows its service only if there is no doubt about which one it was."""
	previous = list(previous)
	found = {}
	# The whole key; the code, the NBS and the annex; and only the code.
	for size in (5, 3, 1):
		for part in dict.fromkeys(key[:size] for key in groups):
			keys = [key for key in groups if key not in found and key[:size] == part]
			rows = [row for row in previous if get_row_key(row)[:size] == part]
			if len(keys) == 1 and rows and all(has_same_choices(rows[0], row) for row in rows):
				found[keys[0]] = rows[0]
				previous.remove(rows[0])
	rows = []
	for key in groups:
		row = found.get(key) or frappe.new_doc(DOCTYPE, parent_doc=doc, parentfield=TABLE)
		row.national_service, row.nbs, row.simples_annex = key[:3]
		rows.append(row)
	return rows


def has_same_choices(row, other) -> bool:
	fields = [field for field in CHOICES if is_chosen(row, field)]
	return fields == [field for field in CHOICES if is_chosen(other, field)] and all(
		(row.get(field) or None) == (other.get(field) or None)
		for field in (*fields, "iss_rate", "iss_rate_from_table")
	)


def set_rows(doc, rows: list, groups) -> None:
	doc.set(TABLE, rows)
	for number, (row, items) in enumerate(zip(doc.get(TABLE), groups, strict=True), 1):
		row.idx = number
		row.net_amount = sum(flt(item.base_net_amount) for item in items)
		for item in items:
			item.set(NUMBER, number)
	for item in doc.items:
		if not item.get("br_national_service"):
			item.set(NUMBER, 0)


def clear_rows(doc) -> None:
	doc.set(TABLE, [])
	for item in doc.items:
		item.set(NUMBER, 0)


def has_no_iss(national_service: str) -> bool:
	return frappe.get_cached_value("BR National Service", national_service, "iss_location") == "No ISS"


def set_defaults(doc, row, key: tuple) -> None:
	"""What the row has without a choice of its own."""
	before = doc.get_doc_before_save()
	saved = next(
		(old for old in (before and before.get(TABLE)) or [] if row.name and old.name == row.name), None
	)
	row.chosen_fields = ",".join(field for field in CHOICES if is_chosen(row, field, saved))
	taxation = NOT_SUBJECT if has_no_iss(row.national_service) else doc.br_iss_taxation
	set_default(row, "iss_taxation", taxation)
	if municipality := get_choice(doc, "service_municipality"):
		set_default(row, "service_municipality", municipality)
	withheld = cint(bool(doc.get("br_iss_withheld")) and row.iss_taxation == TAXABLE)
	set_default(row, "iss_withheld", withheld)
	set_default(row, "tax_classification", key[3])
	set_default(row, "operation_indicator", key[4])


def is_chosen(row, field: str, saved=None) -> bool:
	"""Whether the row has a choice of its own: a value that is not its default, or that was chosen before the
	default became equal to it. It ends when the user changes the value back to the default.

	`saved` is the row of the last version, which tells the change of the user from the one of the default."""
	value = row.get(field) or None
	if value is None and field != "iss_withheld":
		return False
	if value != (row.get(f"default_{field}") or None):
		return True
	was_changed = saved and value != (saved.get(field) or None)
	return field in (row.get("chosen_fields") or "").split(",") and not was_changed


def set_default(row, field: str, default) -> None:
	if not is_chosen(row, field):
		row.set(field, default)
	row.set(f"default_{field}", default)


def keep_choices(doc, row) -> None:
	"""The invoice has only this service left: what was chosen in its row goes to the invoice."""
	for field in CHOICES:
		if is_chosen(row, field):
			doc.set(f"br_{field}", row.get(field))
	doc.br_iss_rate, doc.br_iss_rate_from_table = row.iss_rate, row.iss_rate_from_table


def copy_to_row(doc, row) -> None:
	row.update({field: doc.get(f"br_{field}") for field in FIELDS})
	row.update({f"default_{field}": doc.get(f"br_{field}") for field in CHOICES})
	row.chosen_fields = None


def get_previous_part(before, row):
	"""The part of this row in the last saved version of the invoice."""
	if not before:
		return None
	for previous in before.get(TABLE) or []:
		if row.name and previous.name == row.name:
			items = [item for item in before.items if item.get(NUMBER) == previous.idx]
			return ServiceInvoice(before, previous, items)
	return None


def get_returned_parts(doc) -> list:
	"""Parts of a return of an invoice with more than one NFS-e, with what the returned invoice had. Empty for
	the other returns, whose fields come from the fields of the invoice."""
	originals = frappe.get_all(
		DOCTYPE,
		{"parent": doc.return_against, "parenttype": "Sales Invoice"},
		["idx", "national_service", "nbs", "simples_annex", *FIELDS],
		order_by="idx",
	)
	if len(originals) < 2:
		return []
	items = {
		item.name: item
		for item in frappe.get_all(
			"Sales Invoice Item",
			{"parent": doc.return_against, "parenttype": "Sales Invoice"},
			["name", "br_national_service", NUMBER],
		)
	}
	groups = {}
	for item in doc.items:
		if returned := items.get(item.get("sales_invoice_item")):
			item.br_national_service = returned.br_national_service
			number = returned[NUMBER]
		else:
			# Added by hand: the first group with its service.
			numbers = [
				row.idx for row in originals if row.national_service == item.get("br_national_service")
			]
			number = numbers[0] if numbers else 0
			if not number:
				item.br_national_service = None
		if number:
			groups.setdefault(number, []).append(item)
	if not groups:
		return []
	originals = [row for row in originals if row.idx in groups]
	previous = list(doc.get(TABLE) or [])
	rows = []
	for position, original in enumerate(originals):
		row = previous[position] if position < len(previous) else None
		row = row or frappe.new_doc(DOCTYPE, parent_doc=doc, parentfield=TABLE)
		# The amounts are the ones of the returned items.
		row.update({field: value for field, value in original.items() if field not in ("idx", *AMOUNTS)})
		row.update({f"default_{field}": original[field] for field in CHOICES})
		rows.append(row)
	grouped = [groups[original.idx] for original in originals]
	set_rows(doc, rows, grouped)
	return [
		ServiceInvoice(doc, row, items, original=original)
		for row, items, original in zip(rows, grouped, originals, strict=True)
	]


def save_parts(doc, parts: list, fields) -> None:
	"""Put the calculated `fields` in the rows and their summary in the invoice: the sum of the amounts, and
	the other values when they are the same in all the services."""
	fields = [name for field in fields if (name := field.removeprefix("br_")) in FIELDS]
	if not is_divided(parts):
		for part in parts:
			copy_to_row(part, part.get(TABLE)[0])
		return
	for part in parts:
		part.row.update({field: part.get(f"br_{field}") for field in fields})
		if "service_municipality" in fields and not get_choice(doc, "service_municipality"):
			part.row.default_service_municipality = part.br_default_service_municipality
	is_return = bool(parts[0].original)
	for field in fields:
		name = f"br_{field}"
		if field in AMOUNTS:
			doc.set(name, flt(sum(flt(part.get(name)) for part in parts), doc.precision(name)))
		elif field not in CHOICES or is_return:
			value = get_common(part.get(name) for part in parts)
			doc.set(name, flt(value) if field in RATES else value)
	if "service_municipality" in fields and not is_return and not get_choice(doc, "service_municipality"):
		default = get_common(part.row.default_service_municipality for part in parts)
		doc.br_service_municipality = doc.br_default_service_municipality = default


def get_common(values):
	values = {value or None for value in values}
	return values.pop() if len(values) == 1 else None


def join_warnings(parts: list, warnings: list[list[str]]) -> list[str]:
	"""One time each, with the services that it is about when it is not about all of them. `warnings` has the
	ones of each part."""
	services = {}
	for part, messages in zip(parts, warnings, strict=True):
		for message in messages:
			services.setdefault(message, []).append(part)
	return [
		message
		if len(about) == len(parts)
		else f"{', '.join(frappe.bold(format_service(part.row.national_service)) for part in about)}: {message}"
		for message, about in services.items()
	]


def get_invoice_services(invoice) -> list[frappe._dict]:
	"""What each NFS-e of a saved Sales Invoice has: the fields of `BR Invoice Service`, its `number` and the
	names of its items in `item_rows`. `invoice` is the document or its name. The caller checks the permissions.

	An invoice from before the table has one service; empty when it has none, or more than one, which that
	version did not calculate."""
	doc = frappe.get_doc("Sales Invoice", invoice) if isinstance(invoice, str) else invoice
	rows = doc.get(TABLE) or []
	if rows:
		fields = ("national_service", "nbs", "simples_annex", "net_amount", *FIELDS)
		return [
			frappe._dict(
				{field: row.get(field) for field in fields},
				number=row.idx,
				item_rows=[item.name for item in doc.items if item.get(NUMBER) == row.idx],
			)
			for row in rows
		]
	items = get_service_rows(doc)
	if len({item.br_national_service for item in items}) != 1:
		return []
	nbs = get_common(
		item.get("br_nbs") or (item.item_code and frappe.get_cached_value("Item", item.item_code, "br_nbs"))
		for item in items
	)
	return [
		frappe._dict(
			{field: doc.get(f"br_{field}") for field in FIELDS},
			number=1,
			national_service=items[0].br_national_service,
			nbs=nbs,
			simples_annex=get_common(item.get("br_simples_annex") for item in items),
			net_amount=sum(flt(item.base_net_amount) for item in items),
			item_rows=[item.name for item in items],
		)
	]
