frappe.ui.form.on("BR Lookup Settings", {
	refresh(frm) {
		// `hide_toolbar` also hides the menu.
		frm.page.show_menu();
	},
});
