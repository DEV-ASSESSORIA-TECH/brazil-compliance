"""Check, on a disposable site, that a new version keeps the data of the last published one.

`create` runs with the published version: it makes companies, customers, services and invoices and saves their
values. `check` runs after the migration to the new version: the values are the same, and a draft of before is
submitted with the same amounts. Both run from the `sites` folder of the Bench.
"""

import argparse
import json
import sys
from pathlib import Path

import frappe
from frappe.utils import add_months, getdate
from freezegun import freeze_time

NORMAL, SIMPLES = "Upgrade Normal", "Upgrade Simples"
CUSTOMER, SERVICE = "Upgrade Customer", "Upgrade Service"
SAO_PAULO, SOFTWARE = "3550308", "010701"
# The IBS and the CBS are charged from 01/03/2027.
INVOICE_DATE = "2027-03-15"

# With their child tables. The other records of the site belong to Frappe, ERPNext or the bundled tables.
DOCTYPES = (
	"Company",
	"Account",
	"Customer",
	"Supplier",
	"Address",
	"Item",
	"Sales Taxes and Charges Template",
	"Sales Invoice",
	"GL Entry",
	"BR ISS Rate",
	"BR Simples Nacional Month",
)
# Changed by the migration or by the use of the site, and not by the user.
IGNORED = {"modified", "modified_by", "lft", "rgt", "old_parent", "_user_tags"}
AMOUNTS = ("grand_total", "br_iss_rate", "br_iss_amount", "br_cbs_amount", "br_simples_cbs_amount")


def insert(doctype, **values):
	return frappe.get_doc({"doctype": doctype, **values}).insert()


def new_company(name, **values):
	"""The setup wizard creates the first company; the other is created as a user would."""
	company = (
		frappe.get_doc("Company", name) if frappe.db.exists("Company", name) else frappe.new_doc("Company")
	)
	company.update(
		{
			"company_name": name,
			"country": "Brazil",
			"br_legal_name": f"{name} Ltda",
			"br_ibge_municipality_code": SAO_PAULO,
			"date_of_establishment": "2015-03-10",
			**values,
		}
	)
	company.save()
	insert(
		"Address",
		address_title=name,
		address_type="Billing",
		address_line1="Avenida Paulista, 1000",
		city="São Paulo",
		state="SP",
		pincode="01310-100",
		country="Brazil",
		is_your_company_address=1,
		links=[{"link_doctype": "Company", "link_name": name}],
	)
	return company


def new_invoice(company, template, **values):
	invoice = frappe.get_doc(
		{
			"doctype": "Sales Invoice",
			"company": company.name,
			"customer": CUSTOMER,
			"set_posting_time": 1,
			"posting_date": INVOICE_DATE,
			"due_date": INVOICE_DATE,
			"taxes_and_charges": f"{template} - {company.abbr}",
			"items": [{"item_code": SERVICE, "qty": 1, "rate": 1000}],
			**values,
		}
	)
	invoice.append_taxes_from_master()
	return invoice.insert()


def create():
	"""Data that a site in use would have. Only fields, and nothing imported from the app: both versions run it."""
	from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

	setup_complete(
		{
			"language": "Português (Brasil)",
			"country": "Brazil",
			"timezone": "America/Sao_Paulo",
			"currency": "BRL",
			"full_name": "Upgrade Test",
			"email": "upgrade@example.com",
			"password": frappe.generate_hash(),
			"company_name": NORMAL,
			"company_abbr": "UN",
			"chart_of_accounts": "Brasileira - Planilha de Contas",
			"fy_start_date": "2027-01-01",
			"fy_end_date": "2027-12-31",
			"setup_demo": 0,
		}
	)
	frappe.set_user("Administrator")
	normal = new_company(
		NORMAL, tax_id="11.222.333/0001-81", br_crt="3 - Regime Normal", br_tax_regime="Lucro Presumido"
	)
	simples = new_company(
		SIMPLES,
		abbr="US",
		tax_id="11.444.777/0001-61",
		br_crt="1 - Simples Nacional",
		br_tax_regime="Simples Nacional",
	)
	insert("BR ISS Rate", municipality=SAO_PAULO, national_service=SOFTWARE, rate=5, from_date="2020-01-01")
	# Since 2027, the revenue of a month counts the 12 months before the previous one.
	for offset in range(1, 14):
		period = add_months(getdate(INVOICE_DATE), -offset)
		insert(
			"BR Simples Nacional Month",
			company=simples.name,
			year=period.year,
			month=period.strftime("%B"),
			payroll=15000,
			revenue_informed=1,
			domestic_revenue=50000,
		)
	party = {"tax_id": "33.000.167/0001-01", "br_legal_name": "Upgrade Party Ltda"}
	insert("Customer", customer_name=CUSTOMER, customer_type="Company", **party)
	insert("Supplier", supplier_name="Upgrade Supplier", supplier_type="Company", **party)
	insert(
		"Item",
		item_code=SERVICE,
		item_group=frappe.db.get_value("Item Group", {"is_group": 0}),
		stock_uom=frappe.db.get_value("UOM", {}),
		is_stock_item=0,
		br_national_service=SOFTWARE,
		br_simples_annex="Anexo III",
		br_tax_classification="000001",
		br_operation_indicator="100301",
	)
	for company in (normal, simples):
		new_invoice(company, "ISS a Recolher").submit()
		new_invoice(company, "ISS Retido pelo Cliente", br_iss_withheld=1).submit()
		new_invoice(company, "ISS Retido pelo Cliente", br_iss_withheld=1)


def read_values():
	"""Every column of the records, by DocType and name, as text."""
	values = {}
	for doctype in DOCTYPES:
		tables = [field.options for field in frappe.get_meta(doctype).get_table_fields()]
		for table in dict.fromkeys([doctype, *tables]):
			filters = {} if table == doctype else {"parenttype": doctype}
			for row in frappe.get_all(table, filters=filters, fields=["*"], limit=0):
				values.setdefault(table, {})[row.name] = {
					field: str(value) for field, value in row.items() if field not in IGNORED
				}
	return values


def expect_month_titles(before):
	"""The titles of the months got the abbreviation of the company in 0.17.0."""
	for month in before.get("BR Simples Nacional Month", {}).values():
		suffix = f" - {before['Company'][month['company']]['abbr']}"
		if not month["title"].endswith(suffix):
			month["title"] += suffix


def get_differences(before, after):
	"""What the new version lost or changed. New records and fields are not a problem."""
	differences = []
	for doctype, records in before.items():
		for name, old in records.items():
			new = after.get(doctype, {}).get(name)
			if new is None:
				differences.append(f"{doctype} {name}: missing")
				continue
			differences += [
				f"{doctype} {name}: {field} was {value!r} and is {new.get(field)!r}"
				for field, value in old.items()
				if new.get(field) != value
			]
	return differences


def submit_drafts():
	"""Submit the drafts of the old version in the new one. Returns the amounts that changed."""
	differences = []
	for name in frappe.get_all("Sales Invoice", {"docstatus": 0}, pluck="name"):
		invoice = frappe.get_doc("Sales Invoice", name)
		before = {field: invoice.get(field) for field in AMOUNTS}
		invoice.submit()
		differences += [
			f"Draft {name}: {field} was {value} and is {invoice.get(field)}"
			for field, value in before.items()
			if invoice.get(field) != value
		]
	return differences


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("step", choices=("create", "check"))
	parser.add_argument("--site", required=True)
	parser.add_argument("--values", type=Path, required=True, help="file with the values of the old version")
	args = parser.parse_args()
	# The same date in both versions and in every run: the rates depend on it.
	with freeze_time(INVOICE_DATE):
		return run(args)


def run(args):
	frappe.init(args.site)
	frappe.connect()
	try:
		if args.step == "create":
			create()
			frappe.db.commit()
			values = read_values()
			args.values.write_text(json.dumps(values))
			for invoice in values["Sales Invoice"].values():
				print(invoice["name"], {field: invoice[field] for field in AMOUNTS})
			# A comparison of zeros would prove nothing.
			empty = [
				field
				for field in AMOUNTS
				if not any(float(invoice[field]) for invoice in values["Sales Invoice"].values())
			]
			print(f"Without any value: {empty}" if empty else "")
			return 1 if empty else 0
		before = json.loads(args.values.read_text())
		expect_month_titles(before)
		differences = get_differences(before, read_values()) + submit_drafts()
		print("\n".join(differences))
		print(f"{sum(map(len, before.values()))} records compared, {len(differences)} differences")
		return 1 if differences else 0
	finally:
		frappe.destroy()


if __name__ == "__main__":
	sys.exit(main())
