frappe.listview_settings["BR NBS"] = brazil_compliance.catalog.get_list_settings({
	subject: "description",
	code_field: "nbs_code",
	formatters: { nbs_code: brazil_compliance.catalog.format_nbs },
});
