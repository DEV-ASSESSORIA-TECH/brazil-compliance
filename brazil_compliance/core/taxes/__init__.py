def calculate_amount(base: float, rate: float) -> float:
	"""Amount of a tax, without rounding. `rate` is in percent."""
	return base * rate / 100
