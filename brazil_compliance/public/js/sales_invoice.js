// The server creates and removes the rows, from the items.
frappe.ui.form.on("Sales Invoice", {
	setup(frm) {
		for (const property of ["cannot_add_rows", "cannot_delete_rows"]) {
			frm.set_df_property("br_services", property, true);
		}
	},
});
