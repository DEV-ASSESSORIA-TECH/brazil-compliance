"""Simples Nacional month by month: gross revenue and payroll of a company, and the rates they give.

The revenue comes from the submitted sales invoices of every establishment with the same CNPJ root, or
from `BR Simples Nacional Month`, which also has the payroll. The rules are in `core/taxes/simples.py`.
"""

import datetime
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import replace

import frappe
from frappe import _
from frappe.query_builder import Case
from frappe.query_builder.functions import Coalesce, Min, Sum
from frappe.utils import cint, flt, getdate

from brazil_compliance.core.formats.tax_id import get_cnpj_root
from brazil_compliance.core.taxes import simples
from brazil_compliance.core.taxes.simples import (
	ANNEX_BY_FACTOR,
	DOMESTIC,
	EXPORT,
	MARKETS,
	ME_EPP,
	RETURNS_TO_ORIGINAL_MONTH,
	START_RATE,
	WITHHOLDING_LAG,
	Calculation,
	EffectiveRate,
	Month,
	RateProblem,
	add_months,
	count_months,
	get_months,
	situation_from_crt,
	uses_start_rate,
)
from brazil_compliance.tables.simples import get_tables

DOCTYPE = "BR Simples Nacional Month"

# Values of the Select `month`.
MONTHS = (
	"January",
	"February",
	"March",
	"April",
	"May",
	"June",
	"July",
	"August",
	"September",
	"October",
	"November",
	"December",
)

EXPORT_OF_SERVICE = "Exportação de Serviço"


def to_month(value) -> datetime.date:
	return getdate(value).replace(day=1)


def get_period(month: str | None, year: int | str | None) -> datetime.date:
	"""First day of a month chosen by its name and year."""
	if month not in MONTHS or not 2000 <= cint(year) <= 2100:
		frappe.throw(_("Enter the month and the year with 4 digits"), title=_("Invalid Month"))
	return datetime.date(cint(year), MONTHS.index(month) + 1, 1)


def format_month(month: datetime.date) -> str:
	return f"{month.month:02d}/{month.year}"


class SimplesHistory:
	"""Months of the companies that share a CNPJ root, from `first` to `last`."""

	def __init__(self, company: str, first: datetime.date, last: datetime.date):
		self.companies = get_establishments(company)
		if message := get_currency_message(self.companies):
			frappe.throw(message, title=_("Invalid Currency"))
		self.start = get_start_of_activity(self.companies)
		# A month needs up to 14 before it. Returns can reduce every month after them, so the history
		# starts at the first one: the revenue of a month must not depend on the months asked for.
		first = add_months(first, -14)
		first = min(first, get_first_invoice_month(self.companies, is_return=1) or first)
		self.months = {month: Month(month) for month in get_months(first, last)}
		self.load_invoices()
		self.load_records()

	def load_invoices(self) -> None:
		totals = defaultdict(float)
		for row in get_invoiced_revenue(self.companies, min(self.months), max(self.months)):
			totals[row.month, row.market] += row.amount
		self.first_invoice = get_first_invoice_month(self.companies)
		for market in MARKETS:
			for month, data in self.months.items():
				setattr(data, market, flt(totals[month, market], 2))

	def load_records(self) -> None:
		records = {
			record.period: record
			for record in frappe.get_all(
				DOCTYPE,
				{
					"company": ["in", self.companies],
					"period": ["between", (min(self.months), max(self.months))],
				},
				["period", "payroll", "no_payroll", "revenue_informed", "domestic_revenue", "export_revenue"],
			)
		}
		first_known = self.first_invoice or to_month(None)
		for month, data in self.months.items():
			record = records.get(month)
			data.recorded = bool(record)
			if record and (record.payroll or record.no_payroll):
				data.payroll = flt(record.payroll)
			data.informed = bool(record and record.revenue_informed)
			data.missing = (
				not data.informed and month < first_known and not (self.start and month < self.start)
			)
			if data.informed:
				for market in MARKETS:
					setattr(data, market, flt(record.get(f"{market}_revenue")))
		simples.carry_returns(self.months.values())

	def calculate(self, month: datetime.date, lag: int | None = None) -> Calculation | None:
		"""None before the start of activity."""
		calculation = simples.calculate_month(self.months, month, self.start, get_tables(month), lag)
		if not calculation:
			return None
		return replace(
			calculation, rbt12={market: flt(value, 2) for market, value in calculation.rbt12.items()}
		)

	def get_year(self, month: datetime.date, market: str) -> float:
		"""Revenue from January to `month`."""
		months = get_months(month.replace(month=1), month)
		return flt(sum(getattr(self.months[item], market) for item in months), 2)

	def get_limits(self, year: int) -> tuple[float, float]:
		"""Sublimit and limit of a year, in proportion to the months of activity in the first one."""
		return simples.get_limits(self.start, year)


def get_establishments(company: str) -> list[str]:
	"""Companies with the CNPJ root of `company`, which are one taxpayer; only itself without a CNPJ."""
	root = get_cnpj_root(frappe.db.get_value("Company", company, "tax_id"))
	if not root:
		return [company]
	companies = frappe.get_all("Company", {"country": "Brazil"}, ["name", "tax_id"], order_by="creation")
	names = [row.name for row in companies if get_cnpj_root(row.tax_id) == root]
	return names if company in names else [company, *names]


def get_currency_message(companies: list[str]) -> str | None:
	"""The revenue is in the currency of the company, and the tables and limits are in BRL."""
	others = frappe.get_all(
		"Company", {"name": ["in", companies], "default_currency": ["!=", "BRL"]}, pluck="name"
	)
	return _("the currency of {0} is not BRL").format(", ".join(others)) if others else None


def validate_cnpj_root(doc, method=None) -> None:
	"""`validate` hook for Company: a new CNPJ root or country cannot join two records of a month."""
	before = doc.get_doc_before_save()
	root = get_cnpj_root(doc.tax_id)
	if not before or not root or doc.country != "Brazil":
		return
	if get_cnpj_root(before.tax_id) == root and before.country == doc.country:
		return
	periods = frappe.get_all(DOCTYPE, {"company": doc.name}, pluck="period")
	companies = frappe.get_all("Company", {"country": "Brazil", "name": ["!=", doc.name]}, ["name", "tax_id"])
	others = [row.name for row in companies if get_cnpj_root(row.tax_id) == root]
	if not periods or not others:
		return
	repeated = frappe.get_all(
		DOCTYPE,
		{"company": ["in", others], "period": ["in", periods]},
		pluck="period",
		order_by="period",
	)
	if repeated:
		frappe.throw(
			_(
				"Companies with the same CNPJ root have one record for each month in {0}. Delete the repeated ones before you change the CNPJ: {1}"
			).format(frappe.bold(_(DOCTYPE)), join_months(repeated)),
			title=_("Duplicate Month"),
		)


def get_start_of_activity(companies: list[str]) -> datetime.date | None:
	"""Month of the oldest Date of Establishment."""
	dates = frappe.get_all(
		"Company",
		{"name": ["in", companies], "date_of_establishment": ["is", "set"]},
		pluck="date_of_establishment",
	)
	return to_month(min(dates)) if dates else None


def get_first_invoice_month(companies: list[str], is_return: int | None = None) -> datetime.date | None:
	invoice = frappe.qb.DocType("Sales Invoice")
	query = (
		frappe.qb.from_(invoice)
		.select(Min(invoice.posting_date))
		.where((invoice.docstatus == 1) & invoice.company.isin(companies) & (invoice.is_opening != "Yes"))
	)
	if is_return is not None:
		query = query.where(invoice.is_return == is_return)
	day = query.run()[0][0]
	return to_month(day) if day else None


def get_invoiced_revenue(
	companies: list[str], first: datetime.date, last: datetime.date, detailed: bool = False
) -> list[frappe._dict]:
	"""Net amount of the invoiced items by `month` and `market`, without fixed assets and invoices between
	the establishments. `detailed` adds what the PGDAS-D asks for.

	Returned goods count in the month of the return. Returned services count in the month of their
	invoice, as a cancellation, and so does what was invoiced until 2026 and returned later (arts. 17, 18
	and 144-C).
	"""
	invoice, row = frappe.qb.DocType("Sales Invoice"), frappe.qb.DocType("Sales Invoice Item")
	original = invoice.as_("original")
	item, address = frappe.qb.DocType("Item"), frappe.qb.DocType("Address")
	customer = frappe.qb.DocType("Customer")
	# Services of the same invoice can have different values.
	service = frappe.qb.DocType("BR Invoice Service")

	def of_service(field):
		"""Of the group of the item, or of the invoice from before the groups."""
		return (
			Case()
			.when(service.name.isnotnull(), service[field])
			.else_(invoice[f"br_{field}"])
			# Not the name of the column, which `GROUP BY` would also find in the tables.
			.as_(f"service_{field}")
		)

	is_goods = Coalesce(item.is_stock_item, 0)
	in_original_month = original.name.isnotnull() & (
		(is_goods == 0)
		| (
			(original.posting_date < RETURNS_TO_ORIGINAL_MONTH)
			& (invoice.posting_date >= RETURNS_TO_ORIGINAL_MONTH)
		)
	)
	day = Case().when(in_original_month, original.posting_date).else_(invoice.posting_date)
	is_service = Case().when(Coalesce(row.br_national_service, "") != "", 1).else_(0)
	# Those invoiced before the field existed have only the one of the item.
	annex = Case().when(Coalesce(row.br_simples_annex, "") != "", row.br_simples_annex)
	annex = annex.else_(item.br_simples_annex)
	groups = [
		day.as_("day"),
		is_goods.as_("is_goods"),
		is_service.as_("is_service"),
		of_service("iss_taxation"),
		address.country,
	]
	if detailed:
		groups += [
			invoice.company,
			annex.as_("annex"),
			of_service("iss_withheld"),
			invoice.br_iss_suspension,
			of_service("iss_municipality"),
			customer.br_public_administration,
		]
	query = (
		frappe.qb.from_(row)
		.join(invoice)
		.on(row.parent == invoice.name)
		.left_join(original)
		.on((invoice.is_return == 1) & (original.name == invoice.return_against))
		.left_join(service)
		.on(
			(service.parent == invoice.name)
			& (service.parenttype == "Sales Invoice")
			& (service.idx == row.br_service_number)
		)
		.left_join(item)
		.on(item.name == row.item_code)
		.left_join(address)
		.on(
			address.name
			== Case()
			.when(Coalesce(invoice.shipping_address_name, "") != "", invoice.shipping_address_name)
			.else_(invoice.customer_address)
		)
		.left_join(customer)
		.on(customer.name == invoice.customer)
		.select(*groups, Sum(row.base_net_amount).as_("amount"))
		.where((invoice.docstatus == 1) & (invoice.is_opening != "Yes"))
		.where(invoice.company.isin(companies))
		.where(invoice.posting_date >= first)
		.where((day >= first) & (day < add_months(last, 1)))
		.where(Coalesce(item.is_fixed_asset, 0) == 0)
		.where(
			(Coalesce(invoice.is_internal_customer, 0) == 0)
			| Coalesce(invoice.represents_company, "").notin(companies)
		)
	)
	for group in groups:
		query = query.groupby(group)
	rows = query.run(as_dict=True)
	for data in rows:
		data.month = to_month(data.day)
		if data.is_service:
			is_export = data.service_iss_taxation == EXPORT_OF_SERVICE
		else:
			is_export = bool(data.country and data.country != "Brazil")
		data.market = EXPORT if is_export else DOMESTIC
	return rows


def get_calculation(company: str, on_date) -> Calculation | None:
	"""RBT12 and factor R of the month of `on_date`. The caller checks permissions."""
	month = to_month(on_date)
	return SimplesHistory(company, month, month).calculate(month)


def get_withholding_rate(company: str, annexes: Iterable[str | None], on_date) -> tuple[float, str | None]:
	"""ISS rate that the invoice informs when the customer withholds it, and why it is not known.

	Art. 27: 2% in the month of start of activity and, from `NEW_RULES`, also in the next one. Then the
	effective ISS of the annex, always over the 12 months before the previous month.
	"""
	month = to_month(on_date)
	if message := get_currency_message(get_establishments(company)):
		return 0, message
	history = SimplesHistory(company, month, month)
	if uses_start_rate(history.start, month):
		return START_RATE, None
	rate, reason = find_rate(history, annexes, month, WITHHOLDING_LAG)
	return flt(rate.iss, 2) if rate else 0, reason


def get_document_rates(
	company: str, annexes: Iterable[str | None], on_date
) -> tuple[dict[str, float], str | None]:
	"""`CBS` and `IBS` that the document informs when they are paid in the Simples Nacional, and why they
	are not known.

	LC 123/2006, art. 23, § 2º: the effective rates of the annex in the month of the operation. The NFS-e
	has them with 2 decimals, and calculates the amounts over the rounded rates.
	"""
	month = to_month(on_date)
	if message := get_currency_message(get_establishments(company)):
		return {}, message
	rate, reason = find_rate(SimplesHistory(company, month, month), annexes, month)
	return {tax: flt(rate.taxes.get(tax), 2) for tax in ("CBS", "IBS")} if rate else {}, reason


def find_rate(
	history: SimplesHistory, annexes: Iterable[str | None], month: datetime.date, lag: int | None = None
) -> tuple[EffectiveRate | None, str | None]:
	"""Effective rate of the services of an invoice, or why it is not known."""
	calculation = history.calculate(month, lag)
	rate, problem = simples.find_rate(calculation, set(annexes))
	return rate, get_reason(problem, calculation) if problem else None


def get_reason(problem: RateProblem, calculation: Calculation | None) -> str:
	match problem:
		case RateProblem.BEFORE_START:
			return _("the invoice is before the Date of Establishment of the company")
		case RateProblem.NO_ANNEX:
			return _("a service has no Simples Nacional annex in its item")
		case RateProblem.MISSING_REVENUE:
			return _("the revenue of {0} is not informed").format(join_months(calculation.missing_revenue))
		case RateProblem.MISSING_PAYROLL:
			return _("the payroll of {0} is not informed").format(join_months(calculation.missing_payroll))
		case RateProblem.DIFFERENT_ANNEXES:
			return _("the services have different Simples Nacional annexes")
		case RateProblem.NO_TABLE:
			return _("there is no Simples Nacional table for this date")


def uses_factor_r() -> bool:
	"""The payroll matters only with services subject to factor R."""
	return bool(frappe.db.exists("Item", {"br_simples_annex": ANNEX_BY_FACTOR, "disabled": 0}))


def get_missing_messages(calculation: Calculation, with_payroll: bool = True) -> list[str]:
	messages = []
	if calculation.missing_revenue:
		messages.append(
			_("The RBT12 is incomplete: enter the revenue of {0}.").format(
				join_months(calculation.missing_revenue)
			)
		)
	if with_payroll and calculation.missing_payroll:
		messages.append(
			_("Factor R was not calculated: enter the payroll of {0}.").format(
				join_months(calculation.missing_payroll)
			)
		)
	return messages


def join_months(months: list[datetime.date]) -> str:
	"""`01/2026 to 11/2026` when there is no gap, otherwise each of them."""
	if len(months) > 2 and count_months(months[0], months[-1]) == len(months):
		return _("{0} to {1}").format(format_month(months[0]), format_month(months[-1]))
	return ", ".join(format_month(month) for month in months)


def is_in_simples(company: str) -> bool:
	"""ME or EPP: the MEI pays fixed amounts and has its own limit."""
	situation = situation_from_crt(frappe.db.get_value("Company", company, "br_crt"))
	return bool(situation and situation.option == ME_EPP)


def check_permission(company: str) -> None:
	"""The figures are of every establishment, so the user must read all of them."""
	frappe.has_permission(DOCTYPE, "read", throw=True)
	for name in get_establishments(company):
		frappe.has_permission("Company", "read", name, throw=True)


def can_read_payroll() -> bool:
	return 1 in frappe.get_meta(DOCTYPE).get_permlevel_access("read")
