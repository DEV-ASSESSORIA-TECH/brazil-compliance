frappe.listview_settings["BR CNAE"] = brazil_compliance.catalog.get_list_settings({
	subject: "description",
	formatters: { cnae_code: brazil_compliance.catalog.format_cnae },
});
