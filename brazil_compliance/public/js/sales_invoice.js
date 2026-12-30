// The server creates and removes the rows, from the items.
frappe.ui.form.on("Sales Invoice", {
	setup(frm) {
		for (const property of ["cannot_add_rows", "cannot_delete_rows"]) {
			frm.set_df_property("br_services", property, true);
		}
	},
	refresh(frm) {
		const has_several = (frm.doc.br_services || []).length > 1;
		frm.set_df_property(
			"br_iss_withheld",
			"description",
			has_several && frm.doc.docstatus === 0
				? __("Of all the services. To withhold the ISS of only some, mark them in the table Services by NFS-e, above.")
				: ""
		);
	},
});
