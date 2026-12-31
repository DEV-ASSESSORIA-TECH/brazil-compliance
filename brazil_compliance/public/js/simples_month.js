// Dialogs of BR Simples Nacional Month: a new month, and the previous months at once.
frappe.provide("brazil_compliance.simples");

const METHOD = "brazil_compliance.brazil.doctype.br_simples_nacional_month.br_simples_nacional_month";
const MONTHS = [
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
];

// The month before the current one, which is the one to declare now.
brazil_compliance.simples.get_last_month = function () {
	const [year, month] = frappe.datetime.get_today().split("-").map(Number);
	return month === 1 ? { month: MONTHS[11], year: year - 1 } : { month: MONTHS[month - 2], year };
};

// The company in use: the one filtered in the list, or the last one opened in a report or month.
brazil_compliance.simples.get_company = () => {
	const is_list = frappe.get_route()[0] === "List" && cur_list?.doctype === "BR Simples Nacional Month";
	const filter = is_list && cur_list.filter_area?.get().find((row) => row[1] === "company" && row[2] === "=");
	return (
		filter?.[3] || brazil_compliance.simples.last_company || frappe.defaults.get_user_default("Company")
	);
};

brazil_compliance.simples.get_first_day = (month, year) =>
	`${year}-${String(MONTHS.indexOf(month) + 1).padStart(2, "0")}-01`;

// The table of the framework, closer to the lists: no row of filters and no row numbers.
brazil_compliance.simples.get_datatable_options = (options) => ({
	...options,
	inlineFilters: false,
	serialNoColumn: false,
});

// The framework styles the first column for the row numbers.
brazil_compliance.simples.align_first_column = (datatable) =>
	$(datatable.wrapper).addClass("br-no-row-numbers");

// The footer has only the help of the row of filters and the execution time.
brazil_compliance.simples.remove_report_footer = (report) => report.$report_footer?.remove();

brazil_compliance.simples.get_report_filters = () => {
	const { month, year } = brazil_compliance.simples.get_last_month();
	return [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: brazil_compliance.simples.get_company(),
			on_change: (report) => {
				brazil_compliance.simples.last_company = report.get_filter_value("company");
				report.refresh();
			},
			get_query: () => ({ filters: { country: "Brazil" } }),
			reqd: 1,
		},
		{
			fieldname: "month",
			label: __("Month"),
			fieldtype: "Select",
			options: MONTHS.map((value) => ({ value, label: __(value) })),
			default: month,
			reqd: 1,
		},
		{ fieldname: "year", label: __("Year"), fieldtype: "Int", default: year, reqd: 1 },
	];
};

frappe.ui.form.BRSimplesNacionalMonthQuickEntryForm = class extends frappe.ui.form.QuickEntryForm {
	constructor(...args) {
		super(...args);
		this.skip_redirect_on_error = true;
		this.hide_full_form_button = true;
		// The list of companies would open over the dialog.
		this.no_focus = true;
	}

	set_meta_and_mandatory_fields() {
		super.set_meta_and_mandatory_fields();
		this.original_name = this.doc.name;
		const { month, year } = brazil_compliance.simples.get_last_month();
		if (!this.doc.year) Object.assign(this.doc, { month, year });
		if (!this.doc.company) this.doc.company = brazil_compliance.simples.get_company();
		this.docfields = brazil_compliance.get_quick_entry_fields(this, [
			{ fieldname: "company" },
			{ fieldtype: "Section Break", hide_border: 1 },
			{ fieldname: "month" },
			{ fieldtype: "Column Break" },
			{ fieldname: "year" },
			{ fieldtype: "Section Break", hide_border: 1 },
			{ fieldname: "payroll" },
			{ fieldname: "no_payroll" },
			{ fieldname: "revenue_informed" },
			{ fieldname: "domestic_revenue" },
			{ fieldname: "export_revenue" },
		]);
	}

	get_title() {
		return __("Add Simples Nacional Month");
	}

	render_dialog() {
		super.render_dialog();
		this.$wrapper.addClass("br-dialog");
		this.set_secondary_action(() => this.hide());
		this.set_secondary_action_label(__("Cancel"));
		this.onhide = () => {
			frappe.quick_entry = null;
			brazil_compliance.clear_quick_entry_fields(this, this.original_name);
		};
	}

	process_after_insert(r) {
		super.process_after_insert(r);
		// The rates and limits are in the form.
		if (!frappe._from_link) frappe.set_route("Form", this.doctype, r.message.name);
	}
};

// In a table without a form, Tab out of the first or last field of a row closes the row before the
// typed value is stored. Store it, then move to the next or previous row; past the ends of the table,
// Tab leaves it.
function keep_value_on_tab(event, grid) {
	if (event.key !== "Tab") return;
	const get_inputs = (row) => row.wrapper.find("input:enabled:visible:not([type='checkbox'])").get();
	const index = grid.grid_rows.findIndex((row) => row.wrapper[0].contains(event.target));
	const row = grid.grid_rows[index];
	const inputs = row ? get_inputs(row) : [];
	if (event.target !== inputs.at(event.shiftKey ? 0 : -1)) return;

	// The handler of the grid must not run.
	event.stopPropagation();
	const target = grid.grid_rows[index + (event.shiftKey ? -1 : 1)];
	if (!target) return;
	event.preventDefault();
	const { field } = row.columns[event.target.dataset.fieldname];
	field.parse_validate_and_set_in_model(field.get_input_value()).then(() => {
		target.toggle_editable_row(true);
		const input = get_inputs(target).at(event.shiftKey ? -1 : 0);
		input?.focus();
		input?.select();
	});
}

// Only what is empty: a revenue of the invoices or already typed stays.
function repeat_first_row(grid) {
	const [first, ...others] = grid.get_data();
	const is_empty = (value) => value === null || value === undefined || value === "";
	for (const row of others) {
		for (const field of ["domestic_revenue", "export_revenue", "payroll"]) {
			if (is_empty(row[field]) && !is_empty(first[field])) row[field] = first[field];
		}
	}
	grid.refresh();
}

// Payroll and revenue missing in the months that the rates use. `period` has the `month` whose previous
// months are filled in, by default the current one, and their `count`.
brazil_compliance.simples.fill_previous_months = function (company, on_save, period = {}) {
	const currency = (fieldname, label) => ({
		fieldname,
		label,
		fieldtype: "Currency",
		options: "BRL",
		in_list_view: 1,
		columns: 3,
	});
	const load = async () => {
		const company = dialog.get_value("company");
		const grid = dialog.get_field("months").grid;
		// The rows of the previous company must not be saved in this one.
		dialog.br_loaded = null;
		dialog.get_primary_btn().prop("disabled", true);
		grid.df.data = [];
		grid.refresh();
		const { message = [] } = company
			? await frappe.call({ method: `${METHOD}.get_missing_months`, args: { company, ...period } })
			: {};
		if (dialog.get_value("company") !== company) return;
		dialog.br_loaded = company;
		grid.df.data = message.map((row, i) => ({ ...row, idx: i + 1, name: `month-${i}`, payroll: null }));
		grid.refresh();
		dialog.set_df_property("months", "hidden", !message.length);
		dialog.get_field("intro").$wrapper.html(
			`<p class="text-muted">${
				message.length
					? `${__(
							"The revenue of the invoices is already filled in. Enter the revenue of the months before ERPNext and the payroll, used only in factor R; 0 means that there was none. Delete the months you do not want to save."
						  )} ${__("With branches, enter the sum of all the establishments with the same CNPJ root.")}`
					: company
						? __("Every month that the rates use is filled in.")
						: ""
			}</p>`
		);
		dialog.set_df_property("repeat", "hidden", message.length < 2);
		dialog.get_primary_btn().prop("disabled", !message.length);
	};
	const dialog = new frappe.ui.Dialog({
		title: __("Fill In Previous Months"),
		size: "large",
		fields: [
			{
				fieldname: "company",
				label: __("Company"),
				fieldtype: "Link",
				options: "Company",
				default: company || brazil_compliance.simples.get_company(),
				get_query: () => ({ filters: { country: "Brazil" } }),
				reqd: 1,
				onchange: () => dialog.get_value("company") !== dialog.br_company && refresh(),
			},
			{ fieldname: "intro", fieldtype: "HTML" },
			{
				fieldname: "repeat",
				fieldtype: "Button",
				label: __("Repeat the First Row in the Empty Months"),
				hidden: 1,
				click: () => repeat_first_row(dialog.get_field("months").grid),
			},
			{
				fieldname: "months",
				fieldtype: "Table",
				cannot_add_rows: true,
				in_place_edit: true,
				data: [],
				fields: [
					{
						fieldname: "month",
						label: __("Month"),
						fieldtype: "Data",
						read_only: 1,
						in_list_view: 1,
						columns: 1,
					},
					currency("domestic_revenue", __("Domestic Revenue")),
					currency("export_revenue", __("Export Revenue")),
					currency("payroll", __("Payroll Paid")),
				],
			},
		],
		primary_action_label: __("Save"),
		async primary_action({ company }) {
			const rows = dialog.get_field("months").grid.get_data();
			if (!rows.length || company !== dialog.br_loaded) return;
			const saved = await frappe
				.call({
					method: `${METHOD}.save_months`,
					args: { company, rows, ...period },
					freeze: true,
				})
				.catch(() => null);
			// The framework already shows the error, and the dialog stays open to try again.
			if (!saved || saved.exc) return;
			dialog.hide();
			const message =
				saved.message === 1 ? __("1 month saved") : __("{0} months saved", [saved.message]);
			frappe.show_alert({ message, indicator: "green" });
			on_save?.();
		},
	});
	const refresh = () => {
		dialog.br_company = dialog.get_value("company");
		return load();
	};
	const months = dialog.get_field("months");
	months.$wrapper[0].addEventListener("keydown", (event) => keep_value_on_tab(event, months.grid), true);
	dialog.show();
	refresh();
};
