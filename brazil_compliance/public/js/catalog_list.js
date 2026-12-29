// Lists of the official tables. The title joins the code and the description, for the links in other forms;
// the list has a column for each, so its first column shows only `subject`.
frappe.provide("brazil_compliance.catalog");

const percentage = (value) => `${format_number(flt(value), null, 2)}%`;

// `formatters` receive the value of a column. `percentages` are columns that the framework would show as a
// progress bar, without the number.
brazil_compliance.catalog.get_list_settings = function ({ subject, formatters = {}, percentages = [] }) {
	return {
		hide_name_column: true,
		add_fields: subject ? [subject] : [],
		formatters: {
			...(subject && { title: (value, df, doc) => cstr(doc[subject]) || value }),
			...Object.fromEntries(percentages.map((field) => [field, percentage])),
			...formatters,
		},
	};
};

const get_code_formatter = (pattern, replacement) => (value) =>
	frappe.utils.escape_html(cstr(value).replace(pattern, replacement));

brazil_compliance.catalog.format_cnae = get_code_formatter(/^(\d{4})(\d)(\d{2})$/, "$1-$2/$3");
brazil_compliance.catalog.format_service = get_code_formatter(/^(\d{2})(\d{2})(\d{2})$/, "$1.$2.$3");
brazil_compliance.catalog.format_nbs = get_code_formatter(/^(\d)(\d{4})(\d{2})(\d{2})$/, "$1.$2.$3.$4");
