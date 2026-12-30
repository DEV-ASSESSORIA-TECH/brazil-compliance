# Integrações

Como modelos de impressão, integrações fiscais e outros apps leem os dados do app, e como outro app entra no menu **BR**.

| Dado                                                                        | Forma de leitura                                                           |
| --------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| Campos do app nos cadastros e na fatura                                     | API REST do Frappe, pelos nomes em [campos customizados](custom-fields.md) |
| [Razão social](#razao-social)                                               | Python e modelo de impressão                                               |
| [Situação no Simples Nacional](#situacao-no-simples-nacional)               | Python                                                                     |
| [Código do indicador de contribuinte](#codigo-do-indicador-de-contribuinte) | Python                                                                     |
| [CPF e CNPJ](#cpf-e-cnpj)                                                   | Python                                                                     |
| [Endereço e UF do cadastro](#endereco-e-uf-do-cadastro)                     | Python                                                                     |
| [Serviços por NFS-e](#servicos-por-nfs-e)                                   | Python                                                                     |
| [Alíquota de ISS](#aliquota-de-iss)                                         | Python                                                                     |
| [Alíquotas do Simples Nacional](#aliquotas-do-simples-nacional)             | Python                                                                     |
| [Alíquotas do IBS e da CBS](#aliquotas-do-ibs-e-da-cbs)                     | Python                                                                     |
| [Dados do cartão CNPJ](#dados-do-cartao-cnpj)                               | API REST do Frappe                                                         |
| [Consultas de CEP e CNPJ](#consultas-de-cep-e-cnpj)                         | Python e API REST do app                                                   |
| [Itens no menu BR](#itens-no-menu-br)                                       | Hook do Frappe                                                             |

<div class="admonition warning" markdown>
<p class="admonition-title">Permissões</p>

As funções Python não verificam permissões: quem as chama verifica. A exceção são `lookup_cep` e `lookup_cnpj`, que exigem as mesmas permissões das chamadas REST. As chamadas REST usam as permissões do usuário da API.

</div>

As funções Python são importadas de `brazil_compliance.api`. Não importe dos outros módulos: eles podem mudar de lugar.

As validações também rodam ao gravar pela API e pela importação de dados: o valor gravado pode voltar formatado, como em [CPF e CNPJ](tax-id.md#regras) e [endereços](address-rules.md#quando-valida).

## Razão social

`get_legal_name` devolve a razão social ou, quando `br_legal_name` está vazio, o nome nativo. Retorna `None` se o cadastro não existir e lança `ValueError` para DocTypes diferentes de Company, Customer e Supplier. O valor é o do cadastro no momento da leitura: mudar a razão social muda a reimpressão de faturas antigas.

Num modelo de impressão Jinja:

```jinja
{{ get_legal_name("Company", doc.company) }}
{{ get_legal_name("Customer", doc.customer) }}
```

Em Python:

```python
from brazil_compliance.api import get_legal_name

get_legal_name("Supplier", invoice.supplier)
```

`get_amount_in_words(valor, "BRL")` também está disponível no Jinja e devolve o valor em reais por extenso quando a impressão é em português; retorna `None` para outra moeda ou outro idioma.

## Situação no Simples Nacional

Informa a opção e se os tributos federais e o ISS são pagos no DAS, conforme a [tabela por CRT](tax-regime.md#situacao-no-simples-nacional). Retorna `None` quando a Company não existe ou o CRT está vazio ou não é reconhecido.

```python
from brazil_compliance.api import get_simples_nacional_situation

situation = get_simples_nacional_situation("Minha Empresa")
# SimplesNacionalSituation(option='ME/EPP', federal_taxes_in_simples=True, iss_in_simples=True)
```

## Código do indicador de contribuinte

Converte o valor gravado no [código dos documentos fiscais](state-registration.md#indicador-de-contribuinte). Retorna `None` para um valor vazio ou não reconhecido.

```python
from brazil_compliance.api import get_taxpayer_indicator_code

get_taxpayer_indicator_code(customer.br_taxpayer_indicator)  # "9"
```

## CPF e CNPJ

Aplicam as [regras de CPF e CNPJ](tax-id.md#regras) a um texto, com ou sem separadores, sem ler o banco.

```python
from brazil_compliance.api import format_tax_id, is_valid_cnpj, is_valid_cpf, normalize_tax_id

is_valid_cnpj("11222333000181")  # True
is_valid_cpf("11222333000181")  # False
format_tax_id("11222333000181")  # "11.222.333/0001-81"
normalize_tax_id("11.222.333/0001-81")  # "11222333000181"
```

`format_tax_id` devolve sem alteração um valor inválido. `normalize_tax_id` só retira os separadores e passa as letras para maiúsculas: não valida.

Para procurar um cadastro pelo `tax_id`, compare com o valor formatado e com o normalizado: só os cadastros brasileiros são gravados formatados.

## Endereço e UF do cadastro

| Função                              | Retorno                                                                                                                                    |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| `get_customer_address(doc)`         | `country` e `state` do endereço que [decide as validações](tax-id.md#endereco-do-customer) do Customer, ou `None` sem endereço             |
| `get_state_registration_state(doc)` | O estado que valida a [Inscrição Estadual](state-registration.md) de Company, Customer ou Supplier, como está gravado, ou `None`           |
| `normalize_state(texto)`            | A sigla da UF, a partir da sigla ou do nome, ou `None` se não for uma UF                                                                   |
| `find_municipality(cidade, uf)`     | O registro de [BR Municipality](municipalities.md) com esse nome na UF, com `name` (código IBGE), `municipality_name` e `state`, ou `None` |

As duas primeiras recebem o documento, que pode ainda não estar gravado. `find_municipality` espera a sigla da UF e ignora acentos e maiúsculas no nome da cidade.

```python
from brazil_compliance.api import find_municipality, normalize_state

uf = normalize_state("Mato Grosso")  # "MT"
find_municipality("cuiaba", uf).name  # "5103403"
```

## Serviços por NFS-e

Devolve o que cada NFS-e de uma fatura gravada tem, na ordem: os campos de `BR Invoice Service`, o número do grupo em `number` e os nomes das linhas dos itens em `item_rows`. Aceita o documento ou o nome dele.

```python
from brazil_compliance.api import get_invoice_services

for service in get_invoice_services("ACC-SINV-2027-00001"):
	service.national_service, service.net_amount, service.iss_amount  # ('010701', 1000.0, 50.0)
```

Uma fatura enviada antes da tabela existir tem um grupo só, com os valores dela. A lista é vazia sem serviços, e numa fatura anterior com mais de um código, que não foi calculada.

## Alíquota de ISS

Devolve a [alíquota que vale](iss-rates.md#qual-aliquota-vale) na data, ou `None` quando não há. O município é o código IBGE; o serviço, o código nacional sem pontos.

```python
from brazil_compliance.api import get_iss_rate

get_iss_rate("3550308", "010101", "2026-12-23")
```

## Alíquotas do Simples Nacional

`get_calculation` devolve a RBT12 e o Fator R do mês da data, ou `None` antes do início de atividade. Lança `frappe.ValidationError` se alguma empresa da raiz de CNPJ não usa BRL. `calculation.get_rate` devolve as alíquotas efetivas de um anexo, em porcentagem, ou `None` se não houver tabela para o anexo na data.

```python
from brazil_compliance.api import get_calculation

calculation = get_calculation("Minha Empresa", "2027-03-10")
calculation.rbt12  # {'domestic': 600000.0, 'export': 0.0}
annex = calculation.resolve_annex(item.br_simples_annex)  # "III", "IV", "V" ou None
rate = calculation.get_rate(annex)
rate.rate, rate.iss  # (10.56, 3.432)
rate.taxes  # a parte de cada tributo
```

Confira antes `calculation.missing_revenue` e `calculation.missing_payroll`, os meses sem receita ou folha informada: com eles, o Fator R é `None`, e sem a receita a RBT12 está incompleta.

Para um anexo, uma RBT12 e uma data quaisquer, use `get_effective_rate("III", 600000, "2027-03-10")`; retorna `None` se não houver tabela para o anexo na data.

Para as alíquotas que a NFS-e informa, com duas casas, use `get_document_rates`. Retorna `(alíquotas, None)` no sucesso ou `({}, motivo)` quando não é possível calcular, inclusive se alguma empresa da raiz não usa BRL. O motivo é texto traduzido para exibição, não um código estável para decisões da integração.

```python
from brazil_compliance.api import get_document_rates

get_document_rates("Minha Empresa", ["Anexo III"], "2027-03-10")
# ({'CBS': 1.73, 'IBS': 0.02}, None)
```

## Alíquotas do IBS e da CBS

Devolve as [alíquotas padrão](ibs-cbs-rates.md) em vigor na data, em porcentagem, ou `None` fora dos períodos da tabela.

```python
from brazil_compliance.api import get_ibs_cbs_rates

rates = get_ibs_cbs_rates("2027-03-10")
rates.cbs_rate  # 10.4
rates.ibs_state_rate, rates.ibs_municipal_rate  # (0.05, 0.05)
rates.charged  # True; False quando o destaque é só um teste
rates.simples_highlight  # True; destaque obrigatório no Simples Nacional sem o regime regular
```

## Dados do cartão CNPJ

Os campos fazem parte do Customer na API REST do Frappe:

```text
GET /api/resource/Customer?fields=["name","tax_id","br_establishment_type","br_head_office","br_opening_date","br_registration_status","br_registration_status_date","br_lookup_date"]
```

Para listar as filiais de uma matriz, acrescente `filters=[["br_head_office","=","<nome da matriz>"]]`. Um campo sem valor vem como `null` ou vazio.

**Data da Consulta** (`br_lookup_date`) é a da última consulta aplicada ao cadastro. Ela só é a data da situação quando a linha **Situação Cadastral** foi aplicada nessa consulta e não foi alterada depois à mão.

## Consultas de CEP e CNPJ

As duas consultas devolvem o que os [provedores](lookups.md#provedores) informam e seguem os mesmos limites de uso dos botões.

`POST /api/method/brazil_compliance.lookups.cep.lookup_cep` com `cep` devolve `values` (os campos encontrados), `source` e `date`, sem gravar nada. Exige permissão de criar ou alterar Address.

`POST /api/method/brazil_compliance.lookups.cnpj.lookup_cnpj` com `cnpj` e `doctype` (`Company`, `Customer` ou `Supplier`) devolve também `status`, `active`, `simples` e `mei` (`null` quando não informados) e `address`, com os campos de um Address. Exige permissão de criar ou alterar o DocType.

Em Python, as mesmas consultas são funções, com os mesmos parâmetros, retornos, permissões e limites:

```python
from brazil_compliance.api import find_state_registration, is_lookup_enabled, lookup_cep, lookup_cnpj

if is_lookup_enabled():
    address = lookup_cep("78005-000")["values"]
    company = lookup_cnpj("11.222.333/0001-81", "Customer")
    registration = find_state_registration("11222333000181", "MT")
```

- `is_lookup_enabled` informa se as consultas estão ativas em **BR Lookup Settings**. Com elas desativadas, `lookup_cep` e `lookup_cnpj` lançam `frappe.ValidationError`, como quando nada é encontrado ou nenhum provedor responde.
- `find_state_registration` recebe o CNPJ normalizado e a sigla da UF e devolve a inscrição ativa, ou `None` quando não há uma única inscrição válida na UF, a fonte falha ou essa consulta está desativada. Ela não depende de `is_lookup_enabled`.

## Itens no menu BR

Um app instalado no mesmo site coloca as suas telas no menu **BR** pelo `hooks.py`:

```python
brazil_menu_items = [
    {
        "label": "My Section",
        "icon": "file-text",
        "items": [
            {"label": "My DocType", "link_to": "My DocType", "icon": "receipt-text"},
            {"label": "My Report", "link_type": "Report", "link_to": "My Report"},
        ],
    }
]
```

- Cada seção tem `label`, `icon` e `items`. Seções com o mesmo `label`, de um ou mais apps, viram uma só. Elas ficam antes das seções deste app, na ordem de instalação.
- Cada item aceita os campos de `Sidebar Item`, do Frappe. Sem `link_type`, ele abre um DocType. O ícone é um nome do [Lucide](https://lucide.dev/icons/).
- Só aparece o que o usuário tem permissão de abrir. Os textos são traduzidos pelo app que os declara.
- O menu é atualizado quando um app é instalado ou desinstalado e no `bench migrate`. Rode o `bench migrate` depois de mudar o hook.

Se todas as telas de um módulo ficam no menu BR, declare também `code_only_modules = {"My Module": ["Brazil"]}`: sem isso, o Frappe cria um menu separado para o módulo.
