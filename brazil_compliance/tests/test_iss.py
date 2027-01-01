import json
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase, UnitTestCase
from frappe.utils import formatdate

from brazil_compliance.brazil.doctype.br_iss_rate.br_iss_rate import get_label
from brazil_compliance.brazil.doctype.br_iss_rate_import import br_iss_rate_import
from brazil_compliance.core.taxes.iss import is_valid_rate
from brazil_compliance.tables.iss_rates import HEADER, get_iss_rate, get_state, read_rows
from brazil_compliance.tables.services import format_service
from brazil_compliance.validators import iss

SAO_PAULO, CAMPINAS, SANTOS, RIO = "3550308", "3509502", "3548500", "3304557"
SOFTWARE, WORKS, LABOUR, NO_ISS = "010101", "070201", "170501", "990101"
NORMAL = "3 - Regime Normal"
SIMPLES = "1 - Simples Nacional"
MEI = "4 - Simples Nacional - Microempreendedor Individual (MEI)"
EXPENSE, PAYABLE = "ISS Test Expense", "ISS Test Payable"


def csv(*rows):
	"""File in the format of the portal, with its BOM and line endings."""
	lines = [
		";".join(
			[
				city,
				"SP",
				"Cidade",
				service,
				service,
				rate,
				f"{start}T00:00:00",
				f"{end}T00:00:00" if end else "",
			]
		)
		for city, service, rate, start, end in rows
	]
	return "\ufeff" + "\r\n".join([";".join(HEADER), *lines]) + "\r\n"


def with_portal_columns(content):
	"""The same file with the columns that the portal added in December 2026."""
	_header, *lines = content.removeprefix("\ufeff").splitlines()
	rows = [line.split(";") for line in lines]
	return "\ufeff" + "\r\n".join(
		[
			"codigo_ibge;uf;nome_municipio;codigo_servico;tipo_codigo;incidencia;aliquota;dt_ini;dt_fim;data_consulta",
			*(";".join([*row[:4], "nacional", *row[4:], "2026-12-30"]) for row in rows),
		]
	)


class TestISSRatesFile(UnitTestCase):
	def test_rate_limits(self):
		for service, rate, valid in (
			(SOFTWARE, 2, True),
			(SOFTWARE, 5, True),
			(SOFTWARE, 1.99, False),
			(SOFTWARE, 5.01, False),
			(WORKS, 0, True),
			(WORKS, 5.01, False),
		):
			with self.subTest(service=service, rate=rate):
				self.assertEqual(is_valid_rate(service, rate), valid)

	def test_file_format(self):
		content = csv((SANTOS, "01.01.01.000", "2", "2026-01-01", ""))
		for value in (content, content.encode()):
			self.assertEqual(get_state(read_rows(value)), "SP")
		self.assertEqual(read_rows(with_portal_columns(content)), read_rows(content))
		for invalid in ("", "a;b\n1;2", b"PK\x03\x04\xff\xfe", "\n".join(content.splitlines()[1:])):
			with self.subTest(invalid=invalid), self.assertRaises(frappe.ValidationError):
				read_rows(invalid)
		reordered = "\n".join(";".join(line.split(";")[::-1]) for line in content[1:].splitlines())
		self.assertEqual(read_rows(reordered), read_rows(content))
		with self.assertRaises(frappe.ValidationError):
			get_state(read_rows(reordered + "\nx"))
		for cities in ((), (SANTOS, RIO), ("9999999",)):
			rows = [(city, "01.01.01.000", "2", "2026-01-01", "") for city in cities]
			with self.subTest(cities=cities), self.assertRaises(frappe.ValidationError):
				get_state(read_rows(csv(*rows)))


class TestISSRates(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def rate(self, value, start="2026-01-01", end=None, city=SANTOS, service=SOFTWARE):
		return frappe.get_doc(
			{
				"doctype": "BR ISS Rate",
				"municipality": city,
				"national_service": service,
				"rate": value,
				"from_date": start,
				"to_date": end,
			}
		).insert()

	def import_file(self, content, *cities, **values):
		file = frappe.get_doc(
			{"doctype": "File", "file_name": "SP.csv", "content": content, "is_private": 1}
		).insert()
		doc = frappe.get_doc(
			{
				"doctype": "BR ISS Rate Import",
				"file": file.file_url,
				"municipalities": [{"municipality": city} for city in cities],
				**values,
			}
		).insert()
		doc.start()
		return doc.reload()

	def test_manual_rate_rules(self):
		first = self.rate(3, end="2026-06-30")
		self.rate(4, start="2026-07-01")
		self.assertEqual(get_iss_rate(SANTOS, SOFTWARE, "2026-06-30"), 3)
		self.assertEqual(get_iss_rate(SANTOS, SOFTWARE, "2026-07-01"), 4)
		self.assertIsNone(get_iss_rate(SANTOS, SOFTWARE, "2025-12-31"))
		first.save()
		for values in (
			{"value": 1},
			{"value": 6},
			{"value": 3, "start": "2026-06-30", "end": "2026-06-30"},
			{"value": 3, "start": "2027-01-01"},
			{"value": 3, "start": "2025-02-01", "end": "2025-01-01"},
		):
			with self.subTest(values=values), self.assertRaises(frappe.ValidationError):
				self.rate(**values)

	def test_overlap_shows_the_period_instead_of_the_name(self):
		first = self.rate(3, end="2026-06-30")
		with self.assertRaises(frappe.ValidationError) as error:
			self.rate(4, start="2026-06-01")
		self.assertIn(f">{get_label(first)}</a>", str(error.exception))
		self.assertIn(formatdate("2026-06-30"), get_label(first))

	def test_import(self):
		content = csv(
			(SANTOS, "01.01.01.000", "2,5", "2026-01-01", "2026-05-20"),
			(SANTOS, "01.01.01.000", "5", "2026-05-20", "2026-05-20"),
			(SANTOS, "01.01.01.000", "3", "2026-05-21", ""),
			(SANTOS, "01.02.01.000", "", "2026-01-01", ""),
			(SANTOS, "01.03.01.000", "7", "2026-01-01", ""),
			(SANTOS, "01.03.01.000", "abc", "2026-01-01", ""),
			(SANTOS, "01.03.01.000", "5", "2026-01-02", "2026-01-01"),
			(SANTOS, "01.03.01.000", "5", "2026-13-01", ""),
			(SANTOS, "01.99.01.000", "5", "2026-01-01", ""),
			(SANTOS, "01.01.01.000", "4", "2026-05-21", ""),
			(CAMPINAS, "01.01.01.000", "4", "2026-01-01", ""),
		)
		doc = self.import_file(content, SANTOS, SAO_PAULO)
		self.assertEqual(
			(doc.status, doc.state, doc.imported_rows, doc.rejected_rows), ("Completed", "SP", 3, 7)
		)
		result = json.loads(doc.result)
		self.assertEqual(result["missing"], ["São Paulo"])
		self.assertEqual(sum(result["reasons"].values()), 7)
		self.assertEqual([row["line"] for row in result["rejections"]], [5, 6, 7, 8, 9, 10, 11])
		for on_date, rate in (("2026-01-01", 2.5), ("2026-05-20", 5), ("2026-12-01", 3)):
			self.assertEqual(get_iss_rate(SANTOS, SOFTWARE, on_date), rate)
		self.assertIsNone(get_iss_rate(CAMPINAS, SOFTWARE, "2026-12-01"))
		with self.assertRaises(frappe.ValidationError):
			doc.start()

	def test_import_of_municipal_codes(self):
		content = with_portal_columns(
			csv(
				(SANTOS, "01.01.01.001", "5", "2026-01-01", ""),
				(SANTOS, "01.01.01.002", "5", "2026-01-01", ""),
				(SANTOS, "17.05.01.001", "5", "2026-01-01", ""),
				(SANTOS, "17.05.01.002", "2", "2026-07-01", ""),
				(SANTOS, "07.02.01.000", "4", "2026-01-01", ""),
				(SANTOS, "07.02.01.001", "3", "2026-01-01", ""),
				(SANTOS, "01.02.01.001", "5", "2026-01-01", ""),
				(SANTOS, "01.02.01.002", "", "2026-01-01", ""),
			)
		)
		doc = self.import_file(content + "\r\n3548500;SP;Santos;01.03.01.000;nacional;5;2026-01-01;", SANTOS)
		for service, on_date, rate in (
			(SOFTWARE, "2026-12-01", 5),
			(LABOUR, "2026-06-30", 5),
			(LABOUR, "2026-07-01", None),
			(WORKS, "2026-12-01", 4),
			("010201", "2026-12-01", None),
			("010301", "2026-12-01", None),
		):
			with self.subTest(service=service, on_date=on_date):
				self.assertEqual(get_iss_rate(SANTOS, service, on_date), rate)
		self.assertEqual((doc.imported_rows, doc.rejected_rows), (3, 6))
		result = json.loads(doc.result)
		self.assertEqual([row["line"] for row in result["rejections"]], [4, 5, 7, 8, 9, 10])
		self.assertEqual(sum(result["reasons"].values()), 6)

	def test_import_replaces_only_imported_rates_of_the_chosen_municipalities(self):
		self.import_file(
			csv(*((city, "01.01.01.000", "2", "2026-01-01", "") for city in (SANTOS, CAMPINAS))),
			SANTOS,
			CAMPINAS,
		)
		manual = self.rate(4, start="2026-03-01")
		# Without Campinas in the file, its rates are kept.
		self.import_file(csv((SANTOS, "01.01.01.000", "3", "2026-01-01", "")), SANTOS, CAMPINAS)
		self.assertEqual(get_iss_rate(CAMPINAS, SOFTWARE, "2026-06-01"), 2)
		self.assertEqual(get_iss_rate(SANTOS, SOFTWARE, "2026-02-01"), 3)
		self.assertEqual(get_iss_rate(SANTOS, SOFTWARE, "2026-06-01"), 4)
		self.assertTrue(frappe.db.exists("BR ISS Rate", manual.name))
		self.assertEqual(frappe.db.count("BR ISS Rate", {"municipality": SANTOS}), 2)

	def test_rates_are_kept_when_every_row_is_rejected(self):
		self.import_file(csv((SANTOS, "01.01.01.000", "3", "2026-01-01", "")), SANTOS)
		doc = self.import_file(csv((SANTOS, "01.01.01.000", "9", "2026-01-01", "")), SANTOS)
		self.assertEqual((doc.imported_rows, doc.rejected_rows), (0, 1))
		self.assertEqual(json.loads(doc.result)["all_rejected"], ["Santos"])
		self.assertEqual(get_iss_rate(SANTOS, SOFTWARE, "2026-06-01"), 3)

	def test_edited_imported_rate_becomes_manual(self):
		self.import_file(csv((SANTOS, "01.01.01.000", "3", "2026-01-01", "")), SANTOS)
		rate = frappe.get_doc("BR ISS Rate", {"municipality": SANTOS})
		self.assertEqual(rate.source, "Imported")
		rate.rate = 4
		rate.save()
		self.assertEqual(rate.source, "Manual")

	def test_whole_state_runs_in_the_background(self):
		content = csv(*((city, "01.01.01.000", "2", "2026-01-01", "") for city in (SANTOS, CAMPINAS)))
		with patch.object(frappe, "enqueue") as enqueue:
			doc = self.import_file(content, all_municipalities=1)
			self.assertEqual(doc.status, "In Progress")
			# Running: refused. Lost by the queue: starts again.
			with patch.object(br_iss_rate_import, "is_job_enqueued", return_value=True):
				self.assertRaises(frappe.ValidationError, doc.start)
			with patch.object(br_iss_rate_import, "is_job_enqueued", return_value=False):
				doc.start()
		self.assertEqual(enqueue.call_count, 2)
		enqueue.call_args.args[0](doc.name)
		doc.reload()
		self.assertEqual((doc.status, doc.imported_rows), ("Completed", 2))
		self.assertEqual(len(json.loads(doc.result)["missing"]), 643)

	def test_choice_of_municipalities(self):
		content = csv((SANTOS, "01.01.01.000", "2", "2026-01-01", ""))
		for cities in ((), (RIO,)):
			with self.subTest(cities=cities), self.assertRaises(frappe.ValidationError):
				self.import_file(content, *cities)

	def test_suggested_municipalities(self):
		customer = frappe.get_doc({"doctype": "Customer", "customer_name": "Brazil Test ISS"}).insert().name
		for city, code in (("Santos", SANTOS), ("Rio de Janeiro", RIO)):
			address(city, code, "Customer", customer)
		company_address = address("Campinas", CAMPINAS, "Customer", customer)
		# The site can have no Company to link.
		frappe.db.set_value("Dynamic Link", {"parent": company_address}, "link_doctype", "Company")
		file = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "SP.csv",
				"content": csv(
					*((code, "01.01.01.000", "2", "2026-01-01", "") for code in (CAMPINAS, SANTOS))
				),
				"is_private": 1,
			}
		).insert()
		# In the state, but not in the file.
		address("Osasco", "3534401", "Customer", customer)
		found = br_iss_rate_import.read_file(file.file_url)
		self.assertEqual(found["state"], "SP")
		self.assertIn({"name": SANTOS, "title": "Santos/SP"}, found["municipalities"])
		self.assertIn(CAMPINAS, [city.name for city in found["municipalities"]])
		self.assertFalse({RIO, "3534401"} & {city.name for city in found["municipalities"]})

	def test_permissions(self):
		user = frappe.get_doc(
			{"doctype": "User", "email": "iss-test@example.com", "first_name": "ISS", "send_welcome_email": 0}
		).insert()
		with self.set_user(user.name), self.assertRaises(frappe.PermissionError):
			br_iss_rate_import.read_file("/private/files/SP.csv")


def address(city, code, link_doctype, link_name, country="Brazil"):
	return (
		frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": f"Brazil Test {city}",
				"address_type": "Billing",
				"address_line1": "Rua A",
				"city": city,
				"country": country,
				"br_ibge_municipality_code": code,
				"links": [{"link_doctype": link_doctype, "link_name": link_name}],
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


class TestISSInInvoice(IntegrationTestCase):
	"""Runs the hook on unsaved invoices: a site without the setup wizard has no Company to invoice."""

	def setUp(self):
		self.company = frappe._dict(
			name="Brazil Test ISS Company",
			country="Brazil",
			default_currency="BRL",
			br_crt=NORMAL,
			br_ibge_municipality_code=SANTOS,
			br_iss_expense_account=EXPENSE,
			br_iss_payable_account=PAYABLE,
		)
		get_cached_doc, get_cached_value = frappe.get_cached_doc, frappe.get_cached_value
		for name, original in (("get_cached_doc", get_cached_doc), ("get_cached_value", get_cached_value)):

			def fake(doctype, key=None, *args, original=original, **kwargs):
				if doctype == "Company" and key == self.company.name:
					return self.company.get(args[0]) if args else self.company
				return original(doctype, key, *args, **kwargs)

			patcher = patch.object(frappe, name, fake)
			patcher.start()
			self.addCleanup(patcher.stop)
		customer = frappe.get_doc({"doctype": "Customer", "customer_name": "Brazil Test ISS"}).insert().name
		self.address = address("Campinas", CAMPINAS, "Customer", customer)
		self.rates = {
			city: frappe.get_doc(
				{
					"doctype": "BR ISS Rate",
					"municipality": city,
					"national_service": service,
					"rate": rate,
					"from_date": "2020-01-01",
				}
			).insert()
			for city, service, rate in ((SANTOS, SOFTWARE, 2), (CAMPINAS, WORKS, 3), (SANTOS, WORKS, 5))
		}

	def tearDown(self):
		frappe.db.rollback()

	def invoice(self, *items, taxes=(), before=None, **values):
		doc = frappe.new_doc("Sales Invoice")
		doc.update(
			{
				"company": self.company.name,
				"posting_date": "2026-12-01",
				"customer_address": self.address,
				"items": [{"br_national_service": code, "base_net_amount": amount} for code, amount in items],
				"taxes": [
					{"account_head": account, "base_tax_amount_after_discount_amount": amount}
					for account, amount in taxes
				],
				**values,
			}
		)
		doc._doc_before_save = before
		return doc

	def validate(self, doc):
		"""Validate and return the warnings."""
		frappe.clear_messages()
		iss.validate_iss(doc)
		return frappe.as_json(frappe.get_message_log())

	def test_normal_regime(self):
		doc = self.invoice((SOFTWARE, 1000), (None, 500), taxes=((EXPENSE, -20), (PAYABLE, 20)))
		self.assertEqual(self.validate(doc), "[]")
		self.assertEqual(doc.br_iss_taxation, "Tributável")
		self.assertEqual((doc.br_service_municipality, doc.br_iss_municipality), (SANTOS, SANTOS))
		self.assertEqual((doc.br_iss_rate, doc.br_iss_base, doc.br_iss_amount), (2, 1000, 20))

	def test_place_where_the_iss_is_due(self):
		for service, expected in (
			(WORKS, (CAMPINAS, CAMPINAS)),
			(LABOUR, (SANTOS, CAMPINAS)),
			(NO_ISS, (SANTOS, None)),
		):
			with self.subTest(service=service):
				doc = self.invoice((service, 100))
				self.validate(doc)
				self.assertEqual((doc.br_service_municipality, doc.br_iss_municipality), expected)
		self.assertEqual((doc.br_iss_taxation, doc.br_iss_amount), ("Não Incidência", 0))

	def test_chosen_municipality_is_kept_and_default_follows_the_service(self):
		before = self.invoice((SOFTWARE, 100))
		self.validate(before)
		saved = {field: before.get(field) for field in iss.FIELDS}
		doc = self.invoice((WORKS, 100), before=before, **saved)
		self.validate(doc)
		self.assertEqual(doc.br_service_municipality, CAMPINAS)
		# The address of the invoice was corrected.
		saved = {field: doc.get(field) for field in iss.FIELDS}
		frappe.db.set_value("Address", self.address, "br_ibge_municipality_code", SANTOS)
		doc = self.invoice((WORKS, 100), before=doc, **saved)
		self.validate(doc)
		self.assertEqual(doc.br_service_municipality, SANTOS)
		frappe.db.set_value("Address", self.address, "br_ibge_municipality_code", CAMPINAS)
		doc = self.invoice((WORKS, 100), before=doc, br_service_municipality=SANTOS)
		self.validate(doc)
		self.assertEqual((doc.br_iss_municipality, doc.br_iss_rate), (SANTOS, 5))

	def test_withheld(self):
		doc = self.invoice((SOFTWARE, 1000), taxes=((EXPENSE, -20),), br_iss_withheld=1)
		self.assertEqual(self.validate(doc), "[]")
		message = self.validate(self.invoice((SOFTWARE, 1000), taxes=((EXPENSE, -20),)))
		self.assertIn("ISS Withheld by the Customer", message)

	def test_simples_nacional(self):
		self.company.br_crt = SIMPLES
		doc = self.invoice((SOFTWARE, 1000), br_iss_rate=3)
		self.assertEqual(self.validate(doc), "[]")
		self.assertEqual((doc.br_iss_rate, doc.br_iss_amount), (0, 0))
		message = self.validate(self.invoice((SOFTWARE, 1000), br_iss_withheld=1))
		self.assertIn("5%", message)
		self.assertIn("br-simples-nacional-month", message)
		# The same warning of all the services is shown once, without their names.
		message = self.validate(self.invoice((SOFTWARE, 1000), (WORKS, 500), br_iss_withheld=1))
		self.assertEqual(message.count("5%"), 1)
		self.assertNotIn(format_service(SOFTWARE), message)
		# The effective rate can be below the 2% of the municipalities.
		doc = self.invoice((SOFTWARE, 1000), taxes=((EXPENSE, -18),), br_iss_withheld=1, br_iss_rate=1.8)
		self.assertEqual(self.validate(doc), "[]")
		with self.assertRaises(frappe.ValidationError):
			self.validate(self.invoice((SOFTWARE, 1000), br_iss_withheld=1, br_iss_rate=6))

	def test_withholding_refused(self):
		for company, values in (
			({}, {"br_iss_taxation": "Imunidade"}),
			({}, {"br_iss_taxation": "Exportação de Serviço"}),
			({"br_crt": MEI}, {}),
			({"br_special_tax_regime": "Estimativa"}, {}),
		):
			with self.subTest(company=company, values=values):
				self.company.update({"br_crt": NORMAL, "br_special_tax_regime": None, **company})
				with self.assertRaises(frappe.ValidationError):
					self.validate(self.invoice((SOFTWARE, 1000), br_iss_withheld=1, **values))

	def test_missing_rate_warns_and_keeps_a_typed_one(self):
		message = self.validate(self.invoice((LABOUR, 100)))
		doc = self.invoice((LABOUR, 100), taxes=((EXPENSE, -4), (PAYABLE, 4)), br_iss_rate=4)
		self.assertEqual(self.validate(doc), "[]")
		self.assertIn("Campinas/SP", message)
		self.assertIn(format_service(LABOUR), message)
		self.assertEqual(doc.br_iss_amount, 4)
		# The rate of another service is not kept.
		before = self.invoice((SOFTWARE, 100))
		self.validate(before)
		doc = self.invoice((LABOUR, 100), before=before, br_iss_rate=before.br_iss_rate)
		self.validate(doc)
		self.assertEqual(doc.br_iss_rate, 0)

	def test_missing_municipality_warns(self):
		self.company.br_ibge_municipality_code = None
		doc = self.invoice((SOFTWARE, 100))
		self.assertNotEqual(self.validate(doc), "[]")
		self.assertFalse(doc.br_iss_municipality)

	def test_suspension(self):
		values = {"br_iss_suspension": "Decisão Judicial"}
		with self.assertRaises(frappe.ValidationError):
			self.validate(self.invoice((SOFTWARE, 100), **values))
		doc = self.invoice((SOFTWARE, 100), br_iss_suspension_process="123", **values)
		self.assertEqual(self.validate(doc), "[]")
		self.assertEqual(doc.br_iss_amount, 2)
		doc.br_iss_suspension = None
		self.validate(doc)
		self.assertFalse(doc.br_iss_suspension_process)
		doc.update({**values, "br_iss_suspension_process": "123"})
		doc.br_iss_taxation = "Imunidade"
		self.validate(doc)
		self.assertFalse(doc.br_iss_suspension or doc.br_iss_suspension_process)

	def test_special_regime_has_no_rate(self):
		self.company.br_special_tax_regime = "Estimativa"
		doc = self.invoice((SOFTWARE, 100))
		self.assertEqual(self.validate(doc), "[]")
		self.assertEqual(doc.br_iss_rate, 0)

	def test_different_services_are_calculated_separately(self):
		doc = self.invoice((SOFTWARE, 100), (WORKS, 200), (None, 50))
		doc.append("items", {"br_national_service": SOFTWARE, "base_net_amount": 300})
		doc.append("taxes", {"account_head": EXPENSE, "base_tax_amount_after_discount_amount": -14})
		doc.append("taxes", {"account_head": PAYABLE, "base_tax_amount_after_discount_amount": 14})
		self.assertEqual(self.validate(doc), "[]")
		self.assertEqual(
			[(row.iss_municipality, row.iss_rate, row.iss_base, row.iss_amount) for row in doc.br_services],
			[(SANTOS, 2, 400, 8), (CAMPINAS, 3, 200, 6)],
		)
		self.assertEqual([row.br_service_number for row in doc.items], [1, 2, 0, 1])
		self.assertEqual((doc.br_iss_municipality, doc.br_iss_rate), (None, 0))
		self.assertEqual((doc.br_iss_base, doc.br_iss_amount), (600, 14))
		# Another save changes nothing.
		saved = [row.as_dict() for row in doc.br_services]
		self.assertEqual(self.validate(doc), "[]")
		self.assertEqual([row.as_dict() for row in doc.br_services], saved)

	def test_choices_of_the_invoice_and_of_one_service(self):
		doc = self.invoice((SOFTWARE, 100), (WORKS, 100), (NO_ISS, 100), br_iss_withheld=1)
		self.validate(doc)
		software, works, no_iss = doc.br_services
		self.assertEqual([row.iss_withheld for row in doc.br_services], [1, 1, 0])
		self.assertEqual((no_iss.iss_taxation, no_iss.iss_amount), ("Não Incidência", 0))
		# One is an exception, and the others follow the invoice.
		works.update({"iss_withheld": 0, "service_municipality": SANTOS})
		self.validate(doc)
		self.assertEqual((works.iss_withheld, works.iss_municipality, works.iss_rate), (0, SANTOS, 5))
		doc.br_iss_withheld = 0
		self.validate(doc)
		self.assertEqual([row.iss_withheld for row in doc.br_services], [0, 0, 0])
		works.iss_withheld = 1
		self.validate(doc)
		self.assertEqual([row.iss_withheld for row in doc.br_services], [0, 1, 0])
		doc.br_service_municipality = CAMPINAS
		self.validate(doc)
		self.assertEqual(software.service_municipality, CAMPINAS)
		self.assertEqual(works.service_municipality, SANTOS)
		# Without the choice of the invoice, the others have the default of their service again.
		doc.br_service_municipality = None
		self.validate(doc)
		self.assertEqual(software.service_municipality, SANTOS)
		self.assertEqual(works.service_municipality, SANTOS)
		# The choices of the service that is left go to the invoice.
		doc.items = [doc.items[1]]
		self.validate(doc)
		self.assertEqual((doc.br_iss_withheld, doc.br_service_municipality, doc.br_iss_rate), (1, SANTOS, 5))
		self.assertEqual(len(doc.br_services), 1)

	def test_warning_names_the_service(self):
		doc = self.invoice((SOFTWARE, 100), (LABOUR, 100))
		message = self.validate(doc)
		self.assertIn(f"{format_service(LABOUR)}</strong>: ", message)
		self.assertNotIn(format_service(SOFTWARE), message)
		self.assertEqual(doc.br_iss_amount, 2)

	def test_another_nbs_is_another_nfse(self):
		doc = self.invoice((SOFTWARE, 100), (SOFTWARE, 100))
		doc.items[0].br_nbs, doc.items[1].br_nbs = "115011000", "115012000"
		self.validate(doc)
		self.assertEqual([row.nbs for row in doc.br_services], ["115011000", "115012000"])
		self.assertEqual((doc.br_iss_rate, doc.br_iss_amount), (2, 4))

	def return_of(self, code, amount, **invoice):
		"""Return, already validated, of an invoice with one item and the ISS of `invoice`."""
		values = dict.fromkeys(iss.RETURN_FIELDS)
		values.update(br_iss_taxation="Tributável", br_iss_base=100, **invoice)
		doc = self.invoice((None, amount), is_return=1, return_against="Brazil Test Invoice")
		doc.items[0].sales_invoice_item = "row"
		with (
			patch.object(iss.frappe.db, "get_value", return_value=frappe._dict(values)),
			patch.object(iss, "get_returned_parts", return_value=[]),
			patch.object(iss.frappe, "get_all", return_value=(("row", code),)),
		):
			self.assertEqual(self.validate(doc), "[]")
		return doc

	def test_return_repeats_its_invoice(self):
		# The Company, the item and the rates have changed since the invoice.
		self.company.update(br_crt=SIMPLES, br_special_tax_regime="Estimativa", br_ibge_municipality_code=RIO)
		doc = self.return_of(
			SOFTWARE,
			-50,
			br_service_municipality=CAMPINAS,
			br_iss_municipality=SANTOS,
			br_iss_rate=4,
			br_iss_withheld=1,
		)
		self.assertEqual((doc.br_service_municipality, doc.br_iss_municipality), (CAMPINAS, SANTOS))
		self.assertEqual((doc.br_iss_rate, doc.br_iss_base, doc.br_iss_amount), (4, -50, -2))
		self.assertTrue(doc.br_iss_withheld)

	def test_return_of_an_invoice_without_rate_has_none(self):
		doc = self.return_of(SOFTWARE, -100, br_iss_municipality=SANTOS, br_iss_rate=0)
		self.assertEqual((doc.br_iss_rate, doc.br_iss_amount), (0, 0))

	def test_rate_out_of_its_period_is_not_kept(self):
		before = self.invoice((SOFTWARE, 100))
		self.validate(before)
		doc = self.invoice(
			(SOFTWARE, 100), before=before, br_iss_rate=before.br_iss_rate, posting_date="2019-12-31"
		)
		self.assertNotEqual(self.validate(doc), "[]")
		self.assertEqual((doc.br_iss_rate, doc.br_iss_amount), (0, 0))
		# Typed after the warning, it is kept in the next saves.
		typed = self.invoice((SOFTWARE, 100), before=doc, br_iss_rate=3, posting_date="2019-12-31")
		self.validate(typed)
		again = self.invoice((SOFTWARE, 100), before=typed, br_iss_rate=3, posting_date="2019-12-31")
		self.validate(again)
		self.assertEqual(again.br_iss_rate, 3)

	def test_rate_of_zero_is_not_a_missing_rate(self):
		self.rates[CAMPINAS].update({"rate": 0}).save()
		self.assertEqual(self.validate(self.invoice((WORKS, 100))), "[]")
		self.assertIn(PAYABLE, self.validate(self.invoice((WORKS, 100), taxes=((PAYABLE, 3),))))

	def test_iss_in_the_taxes_without_a_reason_warns(self):
		withheld = ((EXPENSE, -50),)
		message = self.validate(self.invoice((None, 1000), taxes=withheld))
		self.assertIn("National Tax Code", message)
		message = self.validate(self.invoice((SOFTWARE, 1000), taxes=withheld))
		self.assertIn("ISS Withheld by the Customer", message)
		message = self.validate(self.invoice((LABOUR, 1000), taxes=((EXPENSE, -50), (PAYABLE, 50))))
		self.assertIn("does not come from the rate", message)

	def test_does_not_apply(self):
		for country, item, values in (
			("Portugal", (SOFTWARE, 100), {}),
			("Brazil", (None, 100), {}),
			("Brazil", (SOFTWARE, 100), {"is_opening": "Yes"}),
		):
			with self.subTest(country=country, item=item, values=values):
				self.company.country = country
				doc = self.invoice(item, br_iss_withheld=1, **values)
				self.assertEqual(self.validate(doc), "[]")
				self.assertFalse(any(doc.get(field) for field in iss.FIELDS))
