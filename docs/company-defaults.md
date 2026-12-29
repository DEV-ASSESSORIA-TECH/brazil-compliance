# Padrões da empresa nova

O que o app escolhe para uma empresa brasileira, e por quê. O passo a passo está em [empresa](company.md).

O app só preenche o que ficou vazio. A exceção são as contas padrão, que o ERPNext escolheria sem critério entre as do mesmo tipo. As regras valem também para a API e a importação.

Uma empresa criada com base em outra, ou com empresa controladora, copia o plano dela. Com um plano diferente do brasileiro, valem as contas escolhidas pelo ERPNext.

## Contas padrão

| Campo                           | Conta                                                                                   |
| ------------------------------- | --------------------------------------------------------------------------------------- |
| Contas a receber                | `Clientes`                                                                              |
| Contas a pagar                  | `Fornecedores`                                                                          |
| Conta bancária                  | `Bancos`                                                                                |
| Conta caixa                     | `Caixa`, que passa ao tipo Cash                                                         |
| Conta de receita                | `Receita da Prestação de Serviços – Mercado Interno`                                    |
| Conta de despesa                | `Custos dos Produtos Vendidos em Geral`                                                 |
| Conta de despesa de serviço     | `Custo dos Serviços Prestados em Geral`                                                 |
| Conta de arredondamento         | `Arredondamentos`, criada pelo app                                                      |
| Ajuste de estoque               | `AJUSTES DE ESTOQUES DECORRENTES DE ARBITRAMENTO 1`, que passa ao tipo Stock Adjustment |
| Despesa de depreciação          | `Encargos de Depreciação e Amortização 2`, que passa ao tipo Depreciation               |
| Estoque recebido e não faturado | `Mercadorias Recebidas e Não Faturadas`, renomeada pelo app                             |
| Conta de ISS sobre Serviços     | `(-) ISS 1`, que passa ao tipo Tax                                                      |
| Conta de ISS a Recolher         | `ISS a Recolher`, criada pelo app                                                       |
| Conta de CBS a Recolher         | `CBS a Recolher`, criada pelo app                                                       |
| Conta de IBS a Recolher         | `IBS a Recolher`, criada pelo app                                                       |
| Contas das Retenções Federais   | As [contas dos tributos retidos](#contas-de-tributos), criadas pelo app                 |

O ERPNext escolheria, para o ajuste de estoque e a depreciação, contas da atividade rural. As escolhidas são as equivalentes da atividade geral. Como as rurais, elas ficam no grupo de resultado do plano, e o formulário da empresa só aceita contas de despesa nesses dois campos: depois de trocá-las, não é possível escolhê-las de novo pela tela.

A conta `Mercadorias Recebidas e Não Faturadas` vem no plano com nome em espanhol. Uma subsidiária mantém o nome que está no plano da empresa controladora.

As contas de baixa e de variação cambial ficam vazias: o ERPNext exige uma conta de despesa para a baixa, e as despesas operacionais do plano brasileiro ficam no grupo de resultado. Defina-as quando precisar.

### Contas de tributos { #contas-de-tributos }

O app também cria estas contas, todas do tipo Tax, para os tributos que o plano brasileiro não tem:

| Conta                                                                                                                              | Grupo                         | Uso                                                         |
| ---------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- | ----------------------------------------------------------- |
| `ISS Retido de Terceiros a Recolher`                                                                                               | `OBRIGAÇÕES DE CURTO PRAZO`   | ISS retido nas compras                                      |
| `Simples Nacional a Recolher`                                                                                                      | `OBRIGAÇÕES DE CURTO PRAZO`   | DAS do mês, até o pagamento                                 |
| `(-) Simples Nacional`                                                                                                             | `DEDUÇÕES DA RECEITA BRUTA 2` | DAS do mês, que reduz a receita                             |
| `IBS a Recolher`, `CBS a Recolher`                                                                                                 | `OBRIGAÇÕES DE CURTO PRAZO`   | IBS e CBS das vendas, no regime regular                     |
| `IBS a Recuperar`, `CBS a Recuperar`                                                                                               | `CRÉDITOS`                    | Créditos das compras, no regime regular                     |
| `IRRF a Compensar`, `PIS Retido a Compensar`, `COFINS Retida a Compensar`, `CSLL Retida a Compensar`, `INSS Retido a Compensar`    | `CRÉDITOS`                    | Retenções dos clientes nas vendas                           |
| `IRRF Retido de Terceiros a Recolher`, `PIS, COFINS e CSLL Retidos de Terceiros a Recolher`, `INSS Retido de Terceiros a Recolher` | `OBRIGAÇÕES DE CURTO PRAZO`   | [Retenções](federal-withholdings.md) da empresa nas compras |

Toda empresa nova com o plano brasileiro recebe as mesmas contas, qualquer que seja o CRT, porque o regime pode mudar. O `CBS a Recolher` e o `IBS a Recolher` recebem os valores das faturas de venda pelos [modelos de impostos](iss-taxes.md), e as contas das retenções, os das vendas e das compras; nas demais, o app não lança nada. Veja como [lançar o DAS](simples-nacional.md#lancar-o-das).

### Empresas já cadastradas

O app não altera as contas das empresas existentes. Na aba **Contas**, confira as contas padrão: o ERPNext pode ter escolhido `Contas Bancárias – Doações`, `Clientes 1`, `Fornecedores 1` (longo prazo) e `Receita de Locação de Bens Móveis e Imóveis`. Troque-as pelas da tabela, exceto as de ajuste de estoque e de depreciação, que a tela não aceita. `Arredondamentos`, `ISS a Recolher` e as [contas de tributos](#contas-de-tributos) que a empresa usar precisam ser criadas no plano de contas.

A conta `Mercadorias Recebidas e Não Faturadas` existe nessas empresas com o nome original do plano, `Gastos incluidos en la valoración`. É a mesma conta: mantenha-a no campo ou renomeie-a no plano de contas.

Confira também o [modelo de impostos padrão](iss-taxes.md#empresas-ja-cadastradas).

## Arredondamento

O ERPNext arredonda o total das faturas, dos pedidos e dos orçamentos para um múltiplo do menor valor da moeda, e para reais inteiros quando esse valor está vazio: uma fatura de R$ 965,70 seria cobrada por R$ 966,00.

Na instalação ou na atualização, o app preenche uma vez **Menor valor de fração monetária** (`smallest_currency_fraction_value`) da moeda `BRL` com 0,01, e os totais em reais mantêm os centavos. Um valor já escolhido no site é mantido, e as outras moedas não mudam. Documentos já enviados ficam como estão.

## Feriados nacionais

A primeira empresa brasileira cria a lista `Feriados Nacionais do Brasil`, com o ano atual e os quatro seguintes; as próximas usam a mesma lista enquanto ela estiver em vigor. Uma lista escolhida na criação é mantida.

A lista tem os feriados nacionais por lei e a Sexta-feira Santa. Carnaval e Corpus Christi, que são pontos facultativos, feriados estaduais e municipais e folgas semanais não são incluídos: acrescente-os à lista. Os feriados vêm da biblioteca [holidays](https://github.com/vacanza/holidays), dependência do ERPNext.

## Detalhes técnicos

Código em `brazil_compliance/setup/company.py` e, para o arredondamento, `brazil_compliance/setup/site_defaults.py`.
