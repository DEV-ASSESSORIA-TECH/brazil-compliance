"""Brazilian phone numbers, with the numbering plan in `phonenumbers`."""

import re

import phonenumbers
from phonenumbers import PhoneNumberFormat, PhoneNumberType

BRAZIL = 55
# 0800, 0300, 4004 and similar numbers do not work with the country code.
GEOGRAPHIC_TYPES = {PhoneNumberType.FIXED_LINE, PhoneNumberType.MOBILE, PhoneNumberType.FIXED_LINE_OR_MOBILE}
# Mobile number from before the ninth digit: area code and 8 digits. 7 is left out: it still has 8-digit numbers.
OLD_MOBILE = re.compile(r"\d{2}[689]\d{7}")


def format_phone(value: str) -> tuple[str | None, bool]:
	"""The number in its stored format, None if invalid, and whether the ninth digit was added.

	`66 99624-0268` -> `+55 66 99624-0268`; `08007220001` -> `0800 722 0001`. A number is Brazilian unless it
	starts with the `+` of another country, which returns it as typed.
	"""
	value = value.strip()
	if value.startswith("+") and not re.sub(r"\D", "", value).startswith(str(BRAZIL)):
		return value, False
	# The library reads letters as the digits of a keypad.
	if any(character.isalpha() for character in value):
		return None, False
	try:
		number = phonenumbers.parse(value, "BR")
	except phonenumbers.NumberParseException:
		return None, False
	if number.country_code != BRAZIL or number.extension:
		return None, False

	completed = False
	if not phonenumbers.is_valid_number(number):
		national = phonenumbers.national_significant_number(number)
		if not OLD_MOBILE.fullmatch(national):
			return None, False
		number = phonenumbers.parse(f"+{BRAZIL}{national[:2]}9{national[2:]}")
		if not phonenumbers.is_valid_number(number):
			return None, False
		completed = True
	geographic = phonenumbers.number_type(number) in GEOGRAPHIC_TYPES
	style = PhoneNumberFormat.INTERNATIONAL if geographic else PhoneNumberFormat.NATIONAL
	return phonenumbers.format_number(number, style), completed
