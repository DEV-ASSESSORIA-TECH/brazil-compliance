frappe.query_reports["BR PGDAS-D Revenue"] = {
	filters: brazil_compliance.simples.get_report_filters(),
	get_datatable_options: brazil_compliance.simples.get_datatable_options,
	after_datatable_render: brazil_compliance.simples.align_first_column,
	after_refresh: brazil_compliance.simples.remove_report_footer,
	formatter(value, row, column, data, default_formatter) {
		const text = default_formatter(value, row, column, data);
		return data?.bold ? `<b>${text}</b>` : text;
	},
};
