"""What other apps may import. Import from here: the modules behind these names can move or change.

See `docs/integrations.md`.
"""

from brazil_compliance.documents.legal_name import get_legal_name
from brazil_compliance.documents.printing import get_amount_in_words
from brazil_compliance.simples.months import get_calculation, get_document_rates
from brazil_compliance.simples.situation import get_simples_nacional_situation
from brazil_compliance.tables.ibs_cbs_rates import get_ibs_cbs_rates
from brazil_compliance.tables.iss_rates import get_iss_rate
from brazil_compliance.tables.simples import get_effective_rate
from brazil_compliance.validators.state_registration import get_taxpayer_indicator_code

__all__ = [
	"get_amount_in_words",
	"get_calculation",
	"get_document_rates",
	"get_effective_rate",
	"get_ibs_cbs_rates",
	"get_iss_rate",
	"get_legal_name",
	"get_simples_nacional_situation",
	"get_taxpayer_indicator_code",
]
