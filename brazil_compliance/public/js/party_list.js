// Lists of Customer and Supplier: the CPF/CNPJ filter also accepts a value without separators.
// ERPNext has settings for both lists, so this only adds to them.
for (const doctype of ["Customer", "Supplier"]) {
	const settings = frappe.listview_settings[doctype];
	// This file runs once for each of the two lists.
	if (!settings || settings.br_finds_tax_id) continue;
	settings.br_finds_tax_id = true;
	const { onload } = settings;
	settings.onload = function (listview) {
		brazil_compliance.convert_filters(listview, brazil_compliance.get_tax_id_filter);
		return onload?.call(this, listview);
	};
}
