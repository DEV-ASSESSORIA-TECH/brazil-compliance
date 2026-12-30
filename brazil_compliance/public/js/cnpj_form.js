// Forms of Company, Customer and Supplier: CNPJ lookup, collapsed secondary CNAEs, and the address in a
// dialog, after the first save and from the list of addresses.
// Each of the three forms runs this file: registering again would repeat every handler.
const cnpj_doctypes = brazil_compliance.has_cnpj_forms ? [] : ["Company", "Customer", "Supplier"];
brazil_compliance.has_cnpj_forms = true;
for (const doctype of cnpj_doctypes) {
	frappe.ui.form.on(doctype, {
		refresh(frm) {
			frm.br_tax_id = brazil_compliance.normalize_tax_id(frm.doc.tax_id);
			brazil_compliance.toggle_cnpj_lookup(frm);
			brazil_compliance.show_secondary_cnaes(frm);
			brazil_compliance.add_address_edit_buttons(frm);
			if (frm.doctype === "Company") brazil_compliance.show_address_columns(frm);
		},
		br_lookup_cnpj: (frm) => brazil_compliance.lookup_cnpj(frm),
		br_secondary_cnaes: brazil_compliance.show_secondary_cnaes,
		tax_id(frm) {
			const tax_id = brazil_compliance.normalize_tax_id(frm.doc.tax_id);
			if (tax_id === frm.br_tax_id) return;
			const previous = frm.br_tax_id;
			frm.br_tax_id = tax_id;
			const fields = [...brazil_compliance.CNPJ_FIELDS];
			// The option belongs to the company: its branches have the same CNPJ root.
			if (previous && previous.slice(0, 8) !== tax_id.slice(0, 8)) fields.push("br_simples_nacional_option");
			const filled = fields.filter((field) => frm.doc[field]);
			if (filled.length) frm.set_value(Object.fromEntries(filled.map((field) => [field, ""])));
		},
		before_save(frm) {
			frm.br_first_save = frm.is_new();
			frm.doc.__br_address_is_next = frm.is_new() && frappe.model.can_create("Address") ? 1 : 0;
		},
		after_save(frm) {
			// Also triggered by some failed saves; the address then waits for the next one.
			if (frm.is_new() || !frm.br_first_save) return;
			frm.br_first_save = false;
			const found = frm.br_found_address;
			frm.br_found_address = null;
			if (frm.doctype === "Company" && frm.doc.country !== "Brazil") return;
			// A customer created from a lead receives the addresses of the lead.
			if (!frappe.model.can_create("Address") || frm.doc.__onload?.addr_list?.length) return;
			const same = found?.tax_id === brazil_compliance.normalize_tax_id(frm.doc.tax_id);
			const { name } = frm.doc;
			// The form is still loading what it shows for a saved record.
			const open = () =>
				brazil_compliance.is_open(frm, name) &&
				brazil_compliance.new_address(frm.doc, {
					result: same ? found.result : null,
					country: frm.doctype === "Customer" ? null : frm.doc.country,
					is_next: true,
				});
			setTimeout(() => frappe.after_ajax(open), 300);
		},
	});
}
