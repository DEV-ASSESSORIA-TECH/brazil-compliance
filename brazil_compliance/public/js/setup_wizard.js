// Steps of the setup wizard for a first company in Brazil: CNPJ and fiscal data, and address. They come
// before the company step of ERPNext, which receives the name found. `setup/wizard.py` saves the values.
frappe.provide("brazil_compliance.setup_wizard");

(function (wizard) {
	const COMPANY = "br_company_";
	const ADDRESS = "br_address_";
	const STATES =
		"AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split(" ");
	const FOUND_FIELDS = ["br_main_cnae", "br_secondary_cnaes", "br_lookup_source", "br_lookup_date"];

	// Field of the Company: option of `br_main_activity`.
	const ACTIVITIES = {
		br_provides_services: "Serviços",
		br_sells_goods: "Comércio",
		br_manufactures: "Indústria",
	};

	const in_brazil = () =>
		(frappe.wizard.values.country || frappe.defaults.get_default("country")) === "Brazil";
	const prefixed = (prefix, values) =>
		Object.fromEntries(Object.entries(values).map(([field, value]) => [prefix + field, value ?? ""]));

	// Fill in fields of any step. A step not shown yet takes them from the wizard when it opens.
	wizard.fill = async function (values) {
		Object.assign(frappe.wizard.values, values);
		for (const slide of Object.values(frappe.wizard.slide_dict)) {
			if (!slide?.made) continue;
			for (const [field, value] of Object.entries(values)) {
				if (slide.form.fields_dict[field]) await slide.form.set_value(field, value);
			}
		}
	};

	// What the CNPJ lookup filled in, to clear when the CNPJ changes: see `clear_found`.
	wizard.found = {};

	const get_current = (field) => {
		const slide = Object.values(frappe.wizard.slide_dict).find(
			(slide) => slide?.made && slide.form.fields_dict[field]
		);
		return cstr(slide ? slide.form.get_value(field) : frappe.wizard.values[field]);
	};

	wizard.fill_found = async function (values) {
		await wizard.fill(values);
		// Read back: a field may change the value it receives.
		for (const field of Object.keys(values)) wizard.found[field] = get_current(field);
	};

	// The values belong to the previous CNPJ, except those that the user changed.
	wizard.clear_found = async function () {
		const fields = Object.keys(wizard.found).filter((field) => get_current(field) === wizard.found[field]);
		wizard.found = {};
		wizard.found_tax_id = null;
		const values = Object.fromEntries(fields.map((field) => [field, ""]));
		for (const field of ["company_name", "company_abbr"]) {
			if (field in values) frappe.boot.sysdefaults[field] = "";
		}
		await wizard.fill(values);
	};

	// The country is chosen in a previous step, and the wizard has no conditional steps.
	const skip = (slide, offset) => {
		slide.$wrapper.addClass("hidden");
		setTimeout(() => frappe.wizard.show_slide(slide.id + offset));
	};

	// The session only changes its language at the end of the setup.
	const get_language = () => {
		const names = Object.entries(frappe.setup.data.lang?.codes_to_names || {});
		return names.find(([, name]) => name === frappe.wizard.values.language)?.[0];
	};

	// The wizard moves on as soon as `validate` returns, so the server must answer before that.
	const check = (step, values) => {
		let valid = false;
		frappe.call({
			method: "brazil_compliance.setup.wizard.check_step",
			args: { step, values: { ...frappe.wizard.values, ...values }, _lang: get_language() },
			async: false,
			callback: () => (valid = true),
		});
		return valid;
	};

	// The form omits empty fields: without this, one cleared by the user would come back from the wizard.
	const keep_cleared = (slide) => {
		for (const { fieldname } of slide.fields) if (fieldname) slide.values[fieldname] ??= "";
	};

	const lookup = async (method, args, message) => {
		const response = await frappe
			.call({ method, args: { ...args, _lang: get_language() }, freeze: true, freeze_message: message })
			.catch(() => null);
		return response?.message;
	};

	// As ERPNext suggests it from the name typed, without the separators of a trade name.
	const get_abbr = (name) =>
		name
			.split(" ")
			.map((word) => word.charAt(0))
			.filter((letter) => /[\p{L}\d]/u.test(letter))
			.join("")
			.slice(0, 10)
			.toUpperCase();

	const get_missing_chart_message = () =>
		__(
			"The chart of accounts does not yet have the accounts of rural activities and associations. Review it with your accountant"
		);

	wizard.lookup_cnpj = async function (slide) {
		const cnpj = slide.get_value(`${COMPANY}tax_id`);
		if (!cnpj) {
			frappe.msgprint(__("Fill in the CNPJ in {0} first", ["CNPJ".bold()]));
			return;
		}
		const result = await lookup(
			"brazil_compliance.lookups.cnpj.lookup_cnpj",
			{ cnpj, doctype: "Company" },
			__("Looking up CNPJ...")
		);
		if (!result || slide.get_value(`${COMPANY}tax_id`) !== cnpj) return;

		const { br_ibge_municipality_code, br_secondary_cnaes, ...values } = result.values;
		// Suggested from the State Registration, so it never replaces what the user chose.
		const indicator = `${COMPANY}br_taxpayer_indicator`;
		if (get_current(indicator) && get_current(indicator) !== wizard.found[indicator]) {
			delete values.br_taxpayer_indicator;
		} else {
			// Without a registration this time, the previous suggestion goes with it.
			values.br_taxpayer_indicator ??= "";
		}
		const lookup_data = { br_lookup_source: result.source, br_lookup_date: result.date };
		wizard.found_tax_id = brazil_compliance.normalize_tax_id(cnpj);
		const company = { company_name: result.name, company_abbr: get_abbr(result.name) };
		// The step of ERPNext starts with these values; `fill` changes them when it is already open.
		Object.assign(frappe.boot.sysdefaults, company);
		await wizard.fill_found({
			...company,
			...prefixed(COMPANY, {
				br_legal_name: "",
				br_trade_name: "",
				date_of_establishment: "",
				br_state_registration: "",
				br_main_cnae: "",
				phone_no: "",
				email: "",
				...values,
				br_secondary_cnaes: (br_secondary_cnaes || []).map((row) => row.cnae).join(";"),
				...Object.fromEntries(
					Object.keys(ACTIVITIES).map((field) => [field, result.activities.includes(field) ? 1 : 0])
				),
				br_main_activity: result.main_activity,
				...lookup_data,
			}),
		});
		const { phone, country, ...address } = result.address;
		if (Object.keys(address).length) await wizard.fill_address({ ...address, ...lookup_data });

		slide.get_field("br_company_status").$wrapper.html(
			`${brazil_compliance.get_status_pill(result)}
			${result.has_chart ? "" : `<p class="text-warning">${get_missing_chart_message()}</p>`}`
		);
	};

	wizard.fill_address = async function (address) {
		const empty = ["address_line1", "br_address_number", "address_line2", "br_neighborhood", "pincode"];
		await wizard.fill_found(
			prefixed(ADDRESS, {
				...Object.fromEntries(empty.map((field) => [field, ""])),
				br_ibge_municipality_code: "",
				...address,
			})
		);
		wizard.city = `${address.city}|${address.state}`;
	};

	wizard.lookup_cep = async function (slide) {
		const cep = slide.get_value(`${ADDRESS}pincode`);
		if (!cep) {
			frappe.msgprint(__("Fill in the CEP in {0} first", [__("CEP").bold()]));
			return;
		}
		const result = await lookup("brazil_compliance.lookups.cep.lookup_cep", { cep }, __("Looking up CEP..."));
		if (!result || slide.get_value(`${ADDRESS}pincode`) !== cep) return;
		// A CEP of a whole municipality has no street: what was typed stays.
		const values = prefixed(ADDRESS, {
			br_ibge_municipality_code: "",
			...result.values,
			br_lookup_source: result.source,
			br_lookup_date: result.date,
		});
		await wizard.fill(values);
		// Chosen by the user, no longer by the CNPJ.
		for (const field of [`${ADDRESS}pincode`, ...Object.keys(values)]) delete wizard.found[field];
		wizard.city = `${result.values.city}|${result.values.state}`;
		slide.get_field(`${ADDRESS}br_address_number`).set_focus();
	};

	const hidden = (prefix, fields) =>
		fields.map((field) => ({ fieldname: prefix + field, fieldtype: "Data", hidden: 1 }));

	const align_button = (slide, fieldname) =>
		slide.get_field(fieldname).$wrapper.css("padding-top", "calc(var(--text-base) * 1.5 + 6px)");

	const get_company_slide = () => ({
		name: "br_company",
		title: __("Your company in Brazil"),
		help: __("Look up the CNPJ to fill in the registration data and the address. You can change it all later."),
		fields: [
			{ fieldname: `${COMPANY}tax_id`, label: __("CNPJ"), fieldtype: "Data" },
			{ fieldtype: "Column Break" },
			{
				fieldname: "br_company_lookup",
				label: __("Look Up CNPJ"),
				fieldtype: "Button",
				hidden: frappe.boot.br_lookups_enabled ? 0 : 1,
			},
			{ fieldtype: "Section Break", hide_border: 1 },
			{ fieldname: "br_company_status", fieldtype: "HTML" },
			{ fieldname: `${COMPANY}br_legal_name`, label: __("Legal Name"), fieldtype: "Data" },
			{ fieldname: `${COMPANY}br_trade_name`, label: __("Trade Name"), fieldtype: "Data" },
			{ fieldtype: "Section Break", hide_border: 1 },
			{
				fieldname: `${COMPANY}br_crt`,
				label: __("CRT"),
				fieldtype: "Select",
				options: [
					"",
					"1 - Simples Nacional",
					"2 - Simples Nacional - excesso de sublimite de receita bruta",
					"3 - Regime Normal",
					"4 - Simples Nacional - Microempreendedor Individual (MEI)",
				].join("\n"),
			},
			{
				fieldname: `${COMPANY}br_tax_regime`,
				label: __("Tax Regime"),
				fieldtype: "Select",
				options: "\nLucro Presumido\nLucro Real",
				depends_on: `eval:(doc.${COMPANY}br_crt || '')[0] === '3'`,
			},
			{ fieldtype: "Section Break", hide_border: 1 },
			{
				fieldname: `${COMPANY}br_state_registration`,
				label: __("State Registration"),
				fieldtype: "Data",
			},
			{
				fieldname: `${COMPANY}br_municipal_registration`,
				label: __("Municipal Registration"),
				fieldtype: "Data",
			},
			{ fieldname: `${COMPANY}phone_no`, label: __("Phone"), fieldtype: "Data" },
			{ fieldtype: "Column Break" },
			{
				fieldname: `${COMPANY}br_taxpayer_indicator`,
				// The label of the Company takes two lines here and would misalign the columns.
				label: __("ICMS Taxpayer"),
				fieldtype: "Select",
				options: "\nContribuinte\nContribuinte isento\nNão contribuinte",
			},
			{
				fieldname: `${COMPANY}date_of_establishment`,
				label: __("Date of Establishment"),
				fieldtype: "Date",
			},
			{ fieldname: `${COMPANY}email`, label: __("Email"), fieldtype: "Data", options: "Email" },
			{
				fieldname: "br_company_activities",
				fieldtype: "Section Break",
				hide_border: 1,
				label: __("What does the company do?"),
			},
			{ fieldname: `${COMPANY}br_provides_services`, label: __("Provides Services"), fieldtype: "Check" },
			{ fieldtype: "Column Break" },
			{ fieldname: `${COMPANY}br_sells_goods`, label: __("Sells Goods"), fieldtype: "Check" },
			{ fieldtype: "Column Break" },
			{ fieldname: `${COMPANY}br_manufactures`, label: __("Manufactures"), fieldtype: "Check" },
			{
				// In the section, because one whose only field starts hidden stays hidden.
				fieldname: "br_company_main_activity_section",
				fieldtype: "Section Break",
				hide_border: 1,
				depends_on: `eval:(${Object.keys(ACTIVITIES)
					.map((field) => `cint(doc.${COMPANY}${field})`)
					.join(" + ")}) > 1`,
			},
			{
				fieldname: `${COMPANY}br_main_activity`,
				label: __("Main Activity"),
				fieldtype: "Select",
				options: ["", ...Object.values(ACTIVITIES)].join("\n"),
				description: __("Its accounts are the default ones of a new company."),
			},
			...hidden(COMPANY, FOUND_FIELDS),
		],
		onload(slide) {
			align_button(slide, "br_company_lookup");
			// The heading is indented and the fields are not.
			slide.$wrapper.find(".section-head").css({ "padding-left": 0, "padding-right": 0 });
			slide.$wrapper.find(".checkbox .label-area").css("white-space", "nowrap");
			slide.get_input("br_company_lookup").on("click", () => wizard.lookup_cnpj(slide));
			const $tax_id = slide.get_input(`${COMPANY}tax_id`);
			brazil_compliance.mask_tax_id_input($tax_id, () => brazil_compliance.mask_cnpj);
			$tax_id.on("change", () => {
				const tax_id = brazil_compliance.normalize_tax_id($tax_id.val());
				if (!wizard.found_tax_id || tax_id === wizard.found_tax_id) return;
				slide.get_field("br_company_status").$wrapper.empty();
				wizard.clear_found();
			});
		},
		before_show() {
			// Reached from the step before both.
			if (!in_brazil()) skip(this, 2);
		},
		validate() {
			keep_cleared(this);
			if (!check("company", this.values)) return false;
			// Without the lookup, the name typed here is the suggestion of the next steps.
			const name = this.values[`${COMPANY}br_trade_name`] || this.values[`${COMPANY}br_legal_name`];
			if (name && !get_current("company_name")) {
				const company = { company_name: name, company_abbr: get_abbr(name) };
				Object.assign(frappe.boot.sysdefaults, company);
				wizard.fill(company);
			}
			return true;
		},
	});

	const get_address_slide = () => ({
		name: "br_address",
		title: __("Company address"),
		help: __("It is printed on invoices and defines the municipality of the ISS. Leave it empty to add it later."),
		fields: [
			{ fieldname: `${ADDRESS}pincode`, label: __("CEP"), fieldtype: "Data" },
			{ fieldtype: "Column Break" },
			{
				fieldname: "br_address_lookup",
				label: __("Look Up CEP"),
				fieldtype: "Button",
				hidden: frappe.boot.br_lookups_enabled ? 0 : 1,
			},
			{ fieldtype: "Section Break", hide_border: 1 },
			{ fieldname: `${ADDRESS}address_line1`, label: __("Street"), fieldtype: "Data" },
			{ fieldtype: "Section Break", hide_border: 1 },
			{ fieldname: `${ADDRESS}br_address_number`, label: __("Number"), fieldtype: "Data" },
			{ fieldtype: "Column Break" },
			{ fieldname: `${ADDRESS}address_line2`, label: __("Address Complement"), fieldtype: "Data" },
			{ fieldtype: "Section Break", hide_border: 1 },
			{ fieldname: `${ADDRESS}br_neighborhood`, label: __("Neighborhood"), fieldtype: "Data" },
			{ fieldtype: "Section Break", hide_border: 1 },
			{ fieldname: `${ADDRESS}city`, label: __("Municipality"), fieldtype: "Data" },
			{ fieldtype: "Column Break" },
			{
				fieldname: `${ADDRESS}state`,
				label: __("State"),
				fieldtype: "Select",
				options: ["", ...STATES].join("\n"),
			},
			...hidden(ADDRESS, ["br_ibge_municipality_code", "br_lookup_source", "br_lookup_date"]),
		],
		onload(slide) {
			align_button(slide, "br_address_lookup");
			slide.get_input("br_address_lookup").on("click", () => wizard.lookup_cep(slide));
		},
		before_show() {
			// Reached with the back button of the step after both.
			if (!in_brazil()) skip(this, -2);
		},
		validate() {
			// The code belongs to the city found; the server finds the one of the city typed.
			const city = `${this.values[`${ADDRESS}city`]}|${this.values[`${ADDRESS}state`]}`;
			if (city !== wizard.city) this.values[`${ADDRESS}br_ibge_municipality_code`] = "";
			keep_cleared(this);
			return check("address", this.values);
		},
	});

	// Put the steps before the one that creates the company, replacing those of a previous language.
	const add_steps = (slides) => {
		for (let i = slides.length - 1; i >= 0; i--) {
			if (["br_company", "br_address"].includes(slides[i].name)) slides.splice(i, 1);
		}
		const index = slides.findIndex((slide) => slide.name === "organization");
		if (index >= 0) slides.splice(index, 0, get_company_slide(), get_address_slide());
		return index >= 0;
	};

	// The scripts of the wizard load in parallel, so ERPNext may add its steps before or after this. When it
	// is after, they are added from its own list. It does not add them when it already has a company.
	frappe.setup.on("before_load", () => {
		if (!add_steps(frappe.setup.slides)) add_steps(erpnext.setup.slides_settings);
	});
})(brazil_compliance.setup_wizard);
