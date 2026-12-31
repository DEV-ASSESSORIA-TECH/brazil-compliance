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
		frm.trigger("br_show_ibs_cbs_test");
	},
	// Before the taxes are charged, the invoice informs their amounts and the total does not have them.
	br_show_ibs_cbs_test(frm) {
		const has_amounts = ["br_cbs_amount", "br_ibs_state_amount", "br_ibs_municipal_amount"].some(
			(field) => flt(frm.doc[field])
		);
		frm.set_df_property(
			"br_tax_classification",
			"description",
			has_amounts && !frm.doc.br_ibs_cbs_charged
				? __("Test period: the IBS and the CBS are only informed, and are not in the total of the invoice.")
				: ""
		);
	},
});
