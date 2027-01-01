"""CPF and CNPJ: normalization, check digits and formatting.

CNPJ accepts the alphanumeric format: 12 characters in [0-9A-Z] followed by 2 numeric check digits.
Each character is worth its ASCII code minus 48, so digits keep their value and letters go from 17 to 42.
"""

import re

CNPJ_WEIGHTS = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)

# Characters people type between the parts of a CPF or CNPJ.
SEPARATORS = re.compile(r"[\s./-]")
CPF_PATTERN = re.compile(r"\d{11}")
CNPJ_PATTERN = re.compile(r"[0-9A-Z]{12}\d{2}")
# Only letters may be the root of a CNPJ, which has eight; with less, they are a name.
SEARCH_PATTERN = re.compile(r"(?=[A-Z]*[0-9])[0-9A-Z]{5,14}|[A-Z]{8,12}")


def normalize(value: str) -> str:
	"""Remove separators and uppercase letters: `12.abc.345/01de-35` -> `12ABC34501DE35`."""
	return SEPARATORS.sub("", value or "").upper()


def check_digit(base: str, weights: tuple[int, ...]) -> int:
	total = sum((ord(character) - 48) * weight for character, weight in zip(base, weights, strict=True))
	remainder = total % 11
	return 0 if remainder < 2 else 11 - remainder


def is_valid_cpf(value: str) -> bool:
	cpf = normalize(value)
	if not CPF_PATTERN.fullmatch(cpf) or len(set(cpf)) == 1:
		return False
	first = check_digit(cpf[:9], tuple(range(10, 1, -1)))
	second = check_digit(cpf[:10], tuple(range(11, 1, -1)))
	return cpf[9:] == f"{first}{second}"


def is_valid_cnpj(value: str) -> bool:
	cnpj = normalize(value)
	if not CNPJ_PATTERN.fullmatch(cnpj) or len(set(cnpj)) == 1:
		return False
	first = check_digit(cnpj[:12], CNPJ_WEIGHTS[1:])
	second = check_digit(cnpj[:13], CNPJ_WEIGHTS)
	return cnpj[12:] == f"{first}{second}"


def format_tax_id(value: str) -> str:
	"""Format a valid CPF (`000.000.000-00`) or CNPJ (`00.000.000/0000-00`). Return other values unchanged."""
	normalized = normalize(value)
	if is_valid_cpf(normalized):
		return f"{normalized[:3]}.{normalized[3:6]}.{normalized[6:9]}-{normalized[9:]}"
	if is_valid_cnpj(normalized):
		return f"{normalized[:2]}.{normalized[2:5]}.{normalized[5:8]}/{normalized[8:12]}-{normalized[12:]}"
	return value


def get_search_forms(text: str) -> list[str]:
	"""How the tax ID that starts with `text` may be stored: `33000167` -> `33000167`, `33.000.167`, `330.001.67`.

	Empty when the text is not the start of a CPF or CNPJ. No group of a formatted one has more than four
	characters, so a shorter text is found as it was typed.
	"""
	value = normalize(text)
	if not SEARCH_PATTERN.fullmatch(value):
		return []
	forms = [value, join_groups(value, (2, 3, 3, 4, 2), ("", ".", ".", "/", "-"))]
	if value.isdigit() and len(value) <= 11:
		forms.append(join_groups(value, (3, 3, 3, 2), ("", ".", ".", "-")))
	return forms


def show_as_typed(tax_id: str, text: str) -> str:
	"""`tax_id` with the separators of `text`, a part of it: `33.000.167/0001-01`, `33000167` -> `33000167000101`."""
	value, part = normalize(tax_id), normalize(text)
	position = value.find(part)
	if not part or position < 0:
		return tax_id
	return value[:position] + text.strip() + value[position + len(part) :]


def join_groups(value: str, sizes: tuple[int, ...], separators: tuple[str, ...]) -> str:
	text, start = "", 0
	for size, separator in zip(sizes, separators, strict=True):
		if group := value[start : start + size]:
			text += separator + group
		start += size
	return text


def get_cnpj_root(tax_id: str | None) -> str | None:
	"""The part of a CNPJ shared by the head office and its branches; None when it is not a CNPJ."""
	digits = "".join(char for char in (tax_id or "").upper() if char.isalnum())
	return digits[:8] if len(digits) == 14 else None
