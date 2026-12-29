"""What a company does, from its CNAE codes. It decides the accounts of the chart that the company receives."""

SERVICES = "services"
TRADE = "trade"
MANUFACTURING = "manufacturing"

# Divisions 01 to 03: agriculture, forestry and fishing. Division 94: associations, unions and churches.
RURAL_DIVISIONS = range(1, 4)
ASSOCIATIONS_DIVISION = 94
# Restaurants also sell goods.
FOOD_SERVICES_DIVISION = 56
# In the divisions of the trade and of the manufacturing: vehicle repair, commercial agents and maintenance
# of machines, which are services.
SERVICE_CODES = ("33", "4512901", "452", "4530706", "4542101", "4543900", "461")


def get_activities(cnae: str) -> list[str]:
	"""Activities of a CNAE subclass, the main one first. Empty when the chart has no accounts for it."""
	division = int(cnae[:2])
	if division in RURAL_DIVISIONS or division == ASSOCIATIONS_DIVISION:
		return []
	if cnae.startswith(SERVICE_CODES):
		return [SERVICES]
	if 5 <= division <= 32:
		return [MANUFACTURING]
	if 45 <= division <= 47:
		return [TRADE]
	return [SERVICES, TRADE] if division == FOOD_SERVICES_DIVISION else [SERVICES]


def suggest_activities(cnaes: list[str]) -> list[str]:
	"""Activities of a company, in the order of its CNAEs: the first code is the main one."""
	return list(dict.fromkeys(activity for cnae in cnaes if cnae for activity in get_activities(cnae)))


def has_own_chart(cnae: str | None) -> bool:
	"""Whether the chart covers the main CNAE. Rural producers and associations have other accounts."""
	return not cnae or bool(get_activities(cnae))
