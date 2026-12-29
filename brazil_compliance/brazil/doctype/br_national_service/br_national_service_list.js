frappe.listview_settings["BR National Service"] = brazil_compliance.catalog.get_list_settings({
	subject: "description",
	formatters: { service_code: brazil_compliance.catalog.format_service },
});
