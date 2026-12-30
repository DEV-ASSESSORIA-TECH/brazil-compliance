// Company in Brazil: currency of a new company, CNPJ typed with its separators.
frappe.ui.form.on("Company", {
	refresh(frm) {
		brazil_compliance.mask_tax_id_input(frm.fields_dict.tax_id?.$input, () =>
			frm.doc.country === "Brazil" ? brazil_compliance.mask_cnpj : null
		);
		frm.trigger("br_set_currency");
	},
	country: (frm) => frm.trigger("br_set_currency"),
	br_set_currency(frm) {
		if (frm.is_new() && frm.doc.country === "Brazil" && !frm.doc.default_currency) {
			frm.set_value("default_currency", "BRL");
		}
	},
});
