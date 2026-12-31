frappe.listview_settings["BR National Service"] = brazil_compliance.catalog.get_list_settings({
	subject: "description",
	code_field: "service_code",
	formatters: { service_code: brazil_compliance.catalog.format_service },
});
