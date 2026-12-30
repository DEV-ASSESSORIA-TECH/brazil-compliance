"""What other apps may import. Import from here: the modules behind these names can move or change.

See `docs/integrations.md`.
"""

from brazil_compliance.core.formats.address import normalize_state
from brazil_compliance.core.formats.tax_id import format_tax_id, is_valid_cnpj, is_valid_cpf
from brazil_compliance.core.formats.tax_id import normalize as normalize_tax_id
from brazil_compliance.documents.legal_name import get_legal_name
from brazil_compliance.documents.printing import get_amount_in_words
from brazil_compliance.lookups import is_enabled as is_lookup_enabled
from brazil_compliance.lookups.cep import find_municipality, lookup_cep
from brazil_compliance.lookups.cnpj import find_state_registration, lookup_cnpj
from brazil_compliance.simples.months import get_calculation, get_document_rates
from brazil_compliance.simples.situation import get_simples_nacional_situation
from brazil_compliance.tables.ibs_cbs_rates import get_ibs_cbs_rates
from brazil_compliance.tables.iss_rates import get_iss_rate
from brazil_compliance.tables.simples import get_effective_rate
from brazil_compliance.validators.customer import get_customer_address
from brazil_compliance.validators.invoice_services import get_invoice_services
from brazil_compliance.validators.state_registration import (
	get_state_registration_state,
	get_taxpayer_indicator_code,
)

__all__ = [
	"find_municipality",
	"find_state_registration",
	"format_tax_id",
	"get_amount_in_words",
	"get_calculation",
	"get_customer_address",
	"get_document_rates",
	"get_effective_rate",
	"get_ibs_cbs_rates",
	"get_invoice_services",
	"get_iss_rate",
	"get_legal_name",
	"get_simples_nacional_situation",
	"get_state_registration_state",
	"get_taxpayer_indicator_code",
	"is_lookup_enabled",
	"is_valid_cnpj",
	"is_valid_cpf",
	"lookup_cep",
	"lookup_cnpj",
	"normalize_state",
	"normalize_tax_id",
]
