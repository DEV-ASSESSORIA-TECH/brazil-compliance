frappe.provide("frappe.listview_settings");

{
	// The framework shows a percentage as a progress bar, without the number.
	const format_percentage = (value) => `${format_number(flt(value), null, 2)}%`;

	frappe.listview_settings["BR Tax Classification"] = {
		formatters: {
			ibs_reduction: format_percentage,
			cbs_reduction: format_percentage,
		},
	};
}
