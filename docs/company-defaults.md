# Padrões da empresa nova

O que o app escolhe para uma empresa brasileira, e por quê. O passo a passo está em [empresa](company.md).

O app só preenche o que ficou vazio. A exceção são as contas padrão, que o ERPNext escolheria sem critério entre as do mesmo tipo. As regras valem também para a API e a importação.

Uma empresa criada com base em outra, ou com empresa controladora, copia o plano dela. Com um plano diferente do brasileiro, valem as contas escolhidas pelo ERPNext.

## Contas padrão

As contas vêm do [plano de contas do app](chart-of-accounts.md). Estas dependem da **Atividade Principal**:

| Campo            | Serviços                           | Comércio                            | Indústria                      |
| ---------------- | ---------------------------------- | ----------------------------------- | ------------------------------ |
| Conta de receita | `Receita de Prestação de Serviços` | `Receita de Revenda de Mercadorias` | `Receita de Venda de Produtos` |
| Conta de despesa | `Materiais Aplicados nos Serviços` | `Custo das Mercadorias Vendidas`    | `Custo dos Produtos Vendidos`  |
| Estoque          | `Materiais de Consumo`             | `Mercadorias para Revenda`          | `Matérias-Primas e Insumos`    |

Um campo que a atividade principal não define usa a conta de outra atividade marcada: numa prestadora que também vende, o estoque é o de mercadorias.

As demais são iguais em todas as empresas:

| Campo                           | Conta                                                                                                     |
| ------------------------------- | --------------------------------------------------------------------------------------------------------- |
| Contas a receber e a pagar      | `Clientes` e `Fornecedores`                                                                               |
| Conta bancária e conta caixa    | `Bancos Conta Movimento` e `Caixa`                                                                        |
| Conta de despesa de serviço     | `Serviços Contratados de Terceiros` ou, sem a atividade de serviços, `Serviços Profissionais Contratados` |
| Baixa                           | `Perdas com Clientes`                                                                                     |
| Variação cambial                | `Variações Cambiais`, para ganhos e perdas                                                                |
| Arredondamento                  | `Arredondamentos` e `Arredondamentos de Abertura`                                                         |
| Ajuste de estoque               | `Ajuste de Estoque`                                                                                       |
| Estoque recebido e não faturado | `Mercadorias Recebidas e Não Faturadas`                                                                   |
| Depreciação                     | `Encargos de Depreciação e Amortização` e `(-) Depreciação Acumulada`                                     |
| Imobilizado                     | `Imobilizado em Andamento`, `Imobilizado Recebido e Não Faturado` e `Resultado na Baixa de Imobilizado`   |
| Conta de ISS sobre Serviços     | `(-) ISS sobre Serviços`                                                                                  |
| ISS, CBS e IBS a recolher       | `ISS a Recolher`, `CBS a Recolher` e `IBS a Recolher`                                                     |
| Contas das Retenções Federais   | As [contas dos tributos retidos](#contas-de-tributos)                                                     |

O modo de pagamento em dinheiro da empresa nova usa a mesma conta `Caixa`. Nas empresas já cadastradas, confira-a em **Modo de Pagamento**.

### Contas de tributos { #contas-de-tributos }

O plano tem estas contas, do tipo Tax, em toda empresa, qualquer que seja o CRT:

| Conta                                                                                                                              | Grupo                           | Uso                                                         |
| ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- | ----------------------------------------------------------- |
| `ISS Retido de Terceiros a Recolher`                                                                                               | `Tributos Retidos de Terceiros` | ISS retido nas compras                                      |
| `Simples Nacional a Recolher`                                                                                                      | `Tributos a Recolher`           | DAS do mês, até o pagamento                                 |
| `(-) Simples Nacional`                                                                                                             | `Deduções da Receita Bruta`     | DAS do mês, que reduz a receita                             |
| `IBS a Recolher`, `CBS a Recolher`                                                                                                 | `Tributos a Recolher`           | IBS e CBS das vendas, no regime regular                     |
| `IBS a Recuperar`, `CBS a Recuperar`                                                                                               | `Tributos a Recuperar`          | Créditos das compras, no regime regular                     |
| `IRRF a Compensar`, `PIS Retido a Compensar`, `COFINS Retida a Compensar`, `CSLL Retida a Compensar`, `INSS Retido a Compensar`    | `Tributos Retidos por Clientes` | Retenções dos clientes nas vendas                           |
| `IRRF Retido de Terceiros a Recolher`, `PIS, COFINS e CSLL Retidos de Terceiros a Recolher`, `INSS Retido de Terceiros a Recolher` | `Tributos Retidos de Terceiros` | [Retenções](federal-withholdings.md) da empresa nas compras |

O `CBS a Recolher` e o `IBS a Recolher` recebem os valores das faturas de venda pelos [modelos de impostos](iss-taxes.md), e as contas das retenções, os das vendas e das compras; nas demais, o app não lança nada. Veja como [lançar o DAS](simples-nacional.md#lancar-o-das).

### Plano do ERPNext { #plano-do-erpnext }

Uma empresa nova com o `Brasileira - Planilha de Contas`, copiado de outra ou informado pela API, recebe as mesmas contas de tributos nos grupos desse plano. O app também escolhe as contas padrão da atividade geral, e não da rural, renomeia para `Mercadorias Recebidas e Não Faturadas` a conta que vem em espanhol, `Gastos incluidos en la valoración`, e cria `Arredondamentos`. Uma subsidiária mantém o nome que está no plano da empresa controladora.

Nesse plano, as despesas operacionais ficam no grupo de resultado, e o formulário da empresa só aceita contas de despesa nos campos de ajuste de estoque e de depreciação: depois de trocá-las, não é possível escolhê-las de novo pela tela. As contas de baixa e de variação cambial ficam vazias pelo mesmo motivo.

### Empresas já cadastradas

O app não altera as contas das empresas existentes, que continuam com o plano que já usam. Na aba **Contas**, confira as contas padrão. Com o `Brasileira - Planilha de Contas`, o ERPNext pode ter escolhido `Contas Bancárias – Doações`, `Clientes 1`, `Fornecedores 1` (longo prazo) e `Receita de Locação de Bens Móveis e Imóveis`. Troque-as por `Bancos`, `Clientes`, `Fornecedores` e `Receita da Prestação de Serviços – Mercado Interno`. `Arredondamentos`, `ISS a Recolher` e as [contas de tributos](#contas-de-tributos) que a empresa usar precisam ser criadas no plano de contas.

A conta `Mercadorias Recebidas e Não Faturadas` existe nessas empresas com o nome original do plano, `Gastos incluidos en la valoración`. É a mesma conta: mantenha-a no campo ou renomeie-a no plano de contas.

Confira também o [modelo de impostos padrão](iss-taxes.md#empresas-ja-cadastradas).

## Arredondamento

O ERPNext arredonda o total das faturas, dos pedidos e dos orçamentos para um múltiplo do menor valor da moeda, e para reais inteiros quando esse valor está vazio: uma fatura de R$ 965,70 seria cobrada por R$ 966,00.

Na instalação ou na atualização, o app preenche uma vez **Menor valor de fração monetária** (`smallest_currency_fraction_value`) da moeda `BRL` com 0,01, e os totais em reais mantêm os centavos. Um valor já escolhido no site é mantido, e as outras moedas não mudam. Documentos já enviados ficam como estão.

## Feriados nacionais

A primeira empresa brasileira cria a lista `Feriados Nacionais do Brasil`, com o ano atual e os quatro seguintes; as próximas usam a mesma lista enquanto ela estiver em vigor. Uma lista escolhida na criação é mantida.

A lista tem os feriados nacionais por lei e a Sexta-feira Santa. Carnaval e Corpus Christi, que são pontos facultativos, feriados estaduais e municipais e folgas semanais não são incluídos: acrescente-os à lista. Os feriados vêm da biblioteca [holidays](https://github.com/vacanza/holidays), dependência do ERPNext.

## Detalhes técnicos

Código em `brazil_compliance/setup/chart_of_accounts.py`, `brazil_compliance/setup/company.py` e, para o arredondamento, `brazil_compliance/setup/site_defaults.py`.
