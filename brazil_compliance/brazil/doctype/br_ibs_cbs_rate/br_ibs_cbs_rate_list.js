frappe.listview_settings["BR IBS CBS Rate"] = brazil_compliance.catalog.get_list_settings({
	percentages: ["cbs_rate", "ibs_state_rate", "ibs_municipal_rate"],
	// The title is the first day of the period.
	formatters: { title: (value) => frappe.datetime.str_to_user(value) },
});
