"""UF, CEP and IBGE municipality code: normalization and formatting."""

import re
import unicodedata

# UF: (IBGE code, name)
STATES = {
	"RO": ("11", "Rondônia"),
	"AC": ("12", "Acre"),
	"AM": ("13", "Amazonas"),
	"RR": ("14", "Roraima"),
	"PA": ("15", "Pará"),
	"AP": ("16", "Amapá"),
	"TO": ("17", "Tocantins"),
	"MA": ("21", "Maranhão"),
	"PI": ("22", "Piauí"),
	"CE": ("23", "Ceará"),
	"RN": ("24", "Rio Grande do Norte"),
	"PB": ("25", "Paraíba"),
	"PE": ("26", "Pernambuco"),
	"AL": ("27", "Alagoas"),
	"SE": ("28", "Sergipe"),
	"BA": ("29", "Bahia"),
	"MG": ("31", "Minas Gerais"),
	"ES": ("32", "Espírito Santo"),
	"RJ": ("33", "Rio de Janeiro"),
	"SP": ("35", "São Paulo"),
	"PR": ("41", "Paraná"),
	"SC": ("42", "Santa Catarina"),
	"RS": ("43", "Rio Grande do Sul"),
	"MS": ("50", "Mato Grosso do Sul"),
	"MT": ("51", "Mato Grosso"),
	"GO": ("52", "Goiás"),
	"DF": ("53", "Distrito Federal"),
}

UF_BY_IBGE_CODE = {code: uf for uf, (code, _name) in STATES.items()}

# Characters people type inside a CEP or an IBGE code.
SEPARATORS = re.compile(r"[\s.-]")
CEP_PATTERN = re.compile(r"\d{8}")
IBGE_MUNICIPALITY_PATTERN = re.compile(r"\d{7}")


def fold(value: str) -> str:
	"""Lowercase without accents: `São Paulo` -> `sao paulo`."""
	decomposed = unicodedata.normalize("NFKD", value.strip())
	return " ".join("".join(c for c in decomposed if not unicodedata.combining(c)).casefold().split())


UF_BY_NAME = {fold(name): uf for uf, (_code, name) in STATES.items()}


def normalize_state(value: str) -> str | None:
	"""The UF for a UF or a state name, in any case and with or without accents; None if unknown."""
	uf = (value or "").strip().upper()
	if uf in STATES:
		return uf
	return UF_BY_NAME.get(fold(value or ""))


def format_cep(value: str) -> str | None:
	"""`01310100` or `01.310-100` -> `01310-100`; None if it does not have 8 digits."""
	cep = SEPARATORS.sub("", value or "")
	if not CEP_PATTERN.fullmatch(cep):
		return None
	return f"{cep[:5]}-{cep[5:]}"


def normalize_ibge_municipality_code(value: str) -> str | None:
	"""The 7-digit code if its first 2 digits are a UF; None otherwise."""
	code = SEPARATORS.sub("", value or "")
	if not IBGE_MUNICIPALITY_PATTERN.fullmatch(code) or code[:2] not in UF_BY_IBGE_CODE:
		return None
	return code
