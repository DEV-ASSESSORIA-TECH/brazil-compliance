# Plano de contas

Uma empresa brasileira nova recebe o `Brasil - Plano de Contas`: um núcleo comum a todas e as contas de cada atividade que ela exerce.

O plano segue a estrutura do modelo sugerido pela [ITG 1000 do CFC](https://cfc.org.br/wp-content/uploads/2023/01/ITG-1000.pdf) para pequenas empresas, que pode ser adaptado. Confirme-o com a contabilidade antes dos primeiros lançamentos: depois deles, mudar a estrutura é trabalhoso.

## Atividades

| Atividade         | O que acrescenta ao núcleo                                                                     |
| ----------------- | ---------------------------------------------------------------------------------------------- |
| Presta Serviços   | Receita de serviços e de locação; terceiros, salários e materiais aplicados nos serviços       |
| Vende Mercadorias | Mercadorias para revenda, receita de revenda e custo das mercadorias vendidas                  |
| Fabrica Produtos  | Insumos, produtos em elaboração e acabados, receita e custo da produção própria, IPI e ICMS-ST |

O núcleo tem caixa e bancos, clientes, fornecedores, folha, despesas, patrimônio líquido e as contas de todos os outros tributos, qualquer que seja o regime tributário, porque ele pode mudar.

### Na criação

O botão **Buscar CNPJ** do assistente de configuração marca as atividades pelos [CNAEs](cnae.md). Confira-as: pelo menos uma é obrigatória. Uma empresa criada pelo formulário, pela API ou pela importação sem nenhuma atividade marcada recebe as dos CNAEs ou, sem eles, a de serviços.

Com mais de uma atividade, a **Atividade Principal** decide as contas padrão de receita, custo e estoque.

### Depois

Marque a nova atividade na seção **Atividades Econômicas** da empresa e salve. O app cria só as contas que faltam para ela, e não troca as contas padrão: confira-as, principalmente a de estoque. Desmarcar uma atividade não remove contas.

### Mudar as contas

A contabilidade pode renumerar, renomear, desabilitar e excluir contas e criar outras: o app reconhece as do plano por um código interno, e não pelo número. Ao acrescentar uma atividade:

- **Conta igual já criada**, com o mesmo nome e tipo: é aproveitada.
- **Número já usado por outra conta:** a nova é criada sem número, e o app avisa. Numere-a no plano de contas.
- **Conta desabilitada:** não é escolhida como padrão.

### Atividade rural e associações

O plano ainda não tem as contas próprias dessas atividades. Quando o CNAE principal é um desses:

- **No assistente de configuração:** a busca do CNPJ avisa e sugere só as atividades dos CNAEs secundários. Sem nenhuma, escolha a mais próxima.
- **Nas outras formas de criação:** sem nenhuma atividade marcada, o app avisa e usa as atividades dos CNAEs secundários ou, sem elas, a de serviços. Com uma atividade já marcada, ele a mantém e não avisa.

Nos dois casos, revise as contas com a contabilidade.

## Empresa com mais de uma atividade

O ERPNext tem uma só conta padrão de receita e uma de custo por empresa. Para separar as vendas, o app põe as contas de cada atividade em um **Grupo de Itens**:

| Atividade         | Grupo do ERPNext | Quando o grupo já tem contas da empresa |
| ----------------- | ---------------- | --------------------------------------- |
| Presta Serviços   | Serviços         | `Serviços`                              |
| Vende Mercadorias | Produtos         | `Mercadorias para Revenda`              |
| Fabrica Produtos  | Produtos         | `Produtos Fabricados`                   |

Cadastre cada item no grupo da atividade. Um item em outro grupo usa as contas da atividade principal.

O grupo de comércio e o de indústria recebem a conta de receita e a de custo; o de serviços, só a de receita.

Na compra de um item que não é de estoque, a conta padrão da empresa que presta serviços é `Serviços Contratados de Terceiros`, que é custo. Para energia, internet e outras despesas, escolha a conta no item ou na fatura: senão, elas reduzem o lucro bruto.

## Lançamentos que pedem atenção

| Situação                                                                                                                    | Conta                                                                                                                                                                                     |
| --------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Devolução de venda                                                                                                          | O ERPNext a lança na conta de receita. Para separá-la, escolha `(-) Devoluções e Cancelamentos` como conta de receita nas linhas da devolução                                             |
| IBS e CBS recolhidos na liquidação ou pelo adquirente, dentro do Simples Nacional                                           | `IBS e CBS Recolhidos por Terceiros a Compensar`, baixada contra o DAS ([OT CFC 4/2026](https://cfc.org.br/wp-content/uploads/2026/12/OT_04-2026_micro_e_pequenas_entidades.pdf), item 8) |
| Simples Nacional pago a maior                                                                                               | `Simples Nacional a Compensar` (OT CFC 4/2026, item 14)                                                                                                                                   |
| Créditos perdidos na volta do IBS e da CBS ao DAS                                                                           | `Perda com Tributos a Recuperar` (OT CFC 4/2026, item 17)                                                                                                                                 |
| IRRF sobre lucros distribuídos ([Lei 15.270/2025](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15270.htm)) | `IRRF sobre Lucros e Dividendos a Recolher`, separada das retenções das faturas                                                                                                           |
| IPI das vendas                                                                                                              | Direto em `IPI a Recolher`: cobrado à parte do cliente, não integra a receita bruta (Decreto-Lei 1.598/1977, art. 12, § 4º)                                                               |
| ICMS-ST, DIFAL e antecipação, pagos fora do DAS                                                                             | `ICMS-ST a Recolher` e `ICMS DIFAL e Antecipação a Recolher`                                                                                                                              |

O app não faz esses lançamentos. Confirme o tratamento com a contabilidade.

## Indústria

Os depósitos de produção em andamento e de produtos acabados recebem as contas `Produtos em Elaboração` e `Produtos Acabados`, se ainda não tiverem conta nem movimento. Uma conta já escolhida no depósito é mantida. Um depósito sem conta, nem em um depósito superior, usa a conta de estoque padrão da empresa.

## Outros planos

- **Empresa criada antes deste plano:** continua com o plano que já usa, em geral o `Brasileira - Planilha de Contas`, do ERPNext. Marcar atividades não cria contas nela. Confira qual é no campo **Modelo de Plano de Contas** da empresa.
- **Empresa com controladora ou baseada em outra:** copia o plano da outra e, se nenhuma atividade estiver marcada, também as atividades dela.
- **Plano importado de um arquivo:** o **Importador de Plano de Contas** do ERPNext substitui o plano, e a empresa passa a ter outro, mesmo que o arquivo seja uma cópia deste: marcar atividades não cria contas, e os modelos de impostos do app precisam ser refeitos.
- **Plano brasileiro do ERPNext:** o `Brasileira - Planilha de Contas` não aparece no assistente de configuração nem na empresa nova, porque classifica despesas como receita e contas de resultado como ativo. As empresas que já o usam continuam com ele.

## Detalhes técnicos

- As contas ficam em `brazil_compliance/data/chart_of_accounts.csv`. `activities` vazio é o núcleo; `company_field` é o campo da Company que a conta preenche; `key` identifica as contas dos [modelos de impostos](iss-taxes.md), e o campo oculto `br_chart_code` da Account guarda o `code` original.
- O ERPNext só lê planos da própria pasta. O app cria as contas no `after_insert` da Company, antes de o ERPNext procurá-las, e troca o plano brasileiro do ERPNext pelo seu nas listas pelo hook `override_whitelisted_methods`. O mesmo hook corrige, no importador, a escolha das contas de clientes e fornecedores.
- A sugestão pelos CNAEs está em `brazil_compliance/core/activities.py`, e o restante em `brazil_compliance/setup/chart_of_accounts.py`.
