frappe.listview_settings["BR CNAE"] = brazil_compliance.catalog.get_list_settings({
	subject: "description",
	code_field: "cnae_code",
	formatters: { cnae_code: brazil_compliance.catalog.format_cnae },
});
