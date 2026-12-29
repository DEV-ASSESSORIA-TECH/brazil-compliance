frappe.ui.form.on("BR ISS Rate", {
	refresh(frm) {
		// `hide_toolbar` also hides the menu, which has the actions to delete and duplicate.
		if (!frm.is_new()) frm.page.show_menu();
		// The title field is a link: show the municipality instead of its code.
		const title = frappe.utils.get_link_title("BR Municipality", frm.doc.municipality);
		if (title) frm.page.set_title(title);
	},
});
