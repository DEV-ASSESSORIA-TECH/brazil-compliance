frappe.query_reports["BR Simples Nacional Revenue"] = {
	filters: [
		...brazil_compliance.simples.get_report_filters(),
		{
			fieldname: "annex",
			label: __("Annex"),
			fieldtype: "Select",
			options: ["Anexo I", "Anexo III", "Anexo IV", "Anexo V"],
			default: "Anexo III",
			reqd: 1,
		},
	],
	get_datatable_options: brazil_compliance.simples.get_datatable_options,
	after_datatable_render: brazil_compliance.simples.align_first_column,
	after_refresh: brazil_compliance.simples.remove_report_footer,
	formatter(value, row, column, data, default_formatter) {
		// The framework shows an unknown value as zero, and as many decimals as each percentage has.
		if (value == null) return "";
		if (column.fieldtype !== "Percent") return default_formatter(value, row, column, data);
		return `<div class="text-right">${format_number(value, null, 2)}%</div>`;
	},
	onload(report) {
		if (!frappe.model.can_create("BR Simples Nacional Month")) return;
		report.page.add_inner_button(__("Fill In Previous Months"), () => {
			const { company, month, year } = report.get_values();
			const last = brazil_compliance.simples.get_first_day(month, year);
			brazil_compliance.simples.fill_previous_months(company, () => report.refresh(), {
				month: last,
				// The first of the 12 months shown uses the 12 or, from March 2027, 13 before it.
				count: last < "2027-12-01" ? 23 : 24,
			});
		});
	},
};
