// Lists of Customer and Supplier: the CPF/CNPJ filter also accepts a value without separators.
brazil_compliance.find_tax_id = function (listview) {
	const get_args = listview.get_args.bind(listview);
	const get_count_str = listview.get_count_str.bind(listview);

	listview.get_args = () => {
		const args = get_args();
		for (const filter of args.filters || []) {
			const or_filters = brazil_compliance.get_tax_id_filters(filter);
			if (!or_filters) continue;
			// The server accepts a single group of alternatives.
			return { ...args, or_filters, filters: args.filters.filter((other) => other !== filter) };
		}
		return args;
	};

	// The native count only sends `filters`.
	listview.get_count_str = async () => {
		const { doctype, filters, or_filters } = listview.get_args();
		if (!or_filters) return get_count_str();
		const total = await frappe.xcall("frappe.desk.reportview.get_count", {
			doctype,
			filters,
			or_filters,
			fields: [],
			distinct: filters.some((filter) => filter[0] !== doctype),
		});
		listview.total_count = total;
		const shown = listview.data.uniqBy((row) => row.name).length;
		return __("{0} of {1}", [format_number(shown, null, 0), format_number(total, null, 0)]);
	};
};

// ERPNext has settings for both lists, so this only adds to them.
for (const doctype of ["Customer", "Supplier"]) {
	const settings = frappe.listview_settings[doctype];
	// This file runs once for each of the two lists.
	if (!settings || settings.br_finds_tax_id) continue;
	settings.br_finds_tax_id = true;
	const { onload } = settings;
	settings.onload = function (listview) {
		brazil_compliance.find_tax_id(listview);
		return onload?.call(this, listview);
	};
}
