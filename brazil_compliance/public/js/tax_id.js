// CPF and CNPJ typed with their separators. The server validates them.
frappe.provide("brazil_compliance");

// As the server compares them: only the separators may differ.
brazil_compliance.normalize_tax_id = (value) => (value || "").replace(/[\s./-]/g, "").toUpperCase();

// Join the parts of `characters`, also of a value still being typed.
const join_parts = (characters, sizes, separators) => {
	let start = 0;
	return sizes.reduce((text, size, index) => {
		const part = characters.slice(start, (start += size));
		return part ? text + separators[index] + part : text;
	}, "");
};

// 12ABC34501DE35 -> 12.ABC.345/01DE-35. A CPF pasted with its separators is kept; one typed without them
// cannot be told from a CNPJ, and the server formats it.
brazil_compliance.mask_cnpj = function (value) {
	if (/^\s*\d{3}\.\d{3}\.\d{3}-\d{2}\s*$/.test(value)) return value;
	const characters = brazil_compliance.normalize_tax_id(value);
	if (characters.length > 14 || /[^0-9A-Z]/.test(characters)) return value;
	return join_parts(characters, [2, 3, 3, 4, 2], ["", ".", ".", "/", "-"]);
};

// 52998224725 -> 529.982.247-25. Anything longer, such as a CNPJ, is kept.
brazil_compliance.mask_cpf = function (value) {
	const characters = brazil_compliance.normalize_tax_id(value);
	if (!/^\d{0,11}$/.test(characters)) return value;
	return join_parts(characters, [3, 3, 3, 2], ["", ".", ".", "-"]);
};

// The filters, any of which may match, of a CPF or CNPJ filtered without its separators: with them, or as typed,
// which is how an invalid number is stored. Nothing for a value with any separator, or too short to have one: see
// `get_search_forms`.
brazil_compliance.get_tax_id_filters = function ([doctype, field, operator, value]) {
	if (field !== "tax_id" || !["=", "like"].includes(operator)) return null;
	const typed = cstr(value).replace(/^%|%$/g, "").trim().toUpperCase();
	if (!/^((?=[A-Z]*\d)[0-9A-Z]{5,14}|[A-Z]{8,12})$/.test(typed)) return null;
	const forms = new Set([typed, brazil_compliance.mask_cnpj(typed), brazil_compliance.mask_cpf(typed)]);
	return [...forms].map((form) => [doctype, field, operator, operator === "like" ? `%${form}%` : form]);
};

// `get_mask` returns the function that formats the value, or nothing to leave it as typed.
brazil_compliance.mask_tax_id_input = function (input, get_mask) {
	input?.off("input.br_mask").on("input.br_mask", function () {
		const masked = get_mask()?.(this.value) ?? this.value;
		if (masked === this.value) return;
		// Keep the cursor after the same character, whatever the separators before it.
		const typed = brazil_compliance.normalize_tax_id(this.value.slice(0, this.selectionStart)).length;
		let position = 0;
		for (let count = 0; count < typed && position < masked.length; position++) {
			if (/[0-9A-Z]/.test(masked[position])) count++;
		}
		this.value = masked;
		this.setSelectionRange(position, position);
	});
};
