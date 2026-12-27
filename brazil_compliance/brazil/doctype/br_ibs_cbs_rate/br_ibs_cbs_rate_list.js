frappe.provide("frappe.listview_settings");

{
	// The framework shows a percentage as a progress bar, without the number.
	const format_percentage = (value) => `${format_number(flt(value), null, 2)}%`;

	frappe.listview_settings["BR IBS CBS Rate"] = {
		formatters: {
			cbs_rate: format_percentage,
			ibs_state_rate: format_percentage,
			ibs_municipal_rate: format_percentage,
		},
	};
}
