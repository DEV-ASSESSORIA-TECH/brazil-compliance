# Retenções federais na fatura

O app calcula o IRRF, o PIS, a COFINS, a CSLL e o INSS que o cliente retém nas suas vendas de serviços e os que a sua empresa retém nas compras. O [modelo de impostos](#modelo-de-impostos) desconta os valores do total e os lança na contabilidade.

<div class="admonition warning" markdown>
<p class="admonition-title">Confirme com o contador</p>

O tipo de retenção de cada serviço, as dispensas e as deduções do INSS são decisão da contabilidade. O app aplica as alíquotas e os limites; não sabe se o serviço está na lista da lei.

</div>

## Preparar os cadastros

Informe o [CRT da empresa](tax-regime.md); sem ele, as retenções não são calculadas.

1. No Item do [serviço](services.md), aba **Imposto**, seção **Brasil**, escolha o **Tipo de Retenção Federal**:

   | Tipo                                          | IRRF | PIS, COFINS e CSLL |
   | --------------------------------------------- | ---- | ------------------ |
   | Limpeza, manutenção, segurança ou mão de obra | 1%   | Sim                |
   | Serviço profissional ou assessoria            | 1,5% | Sim                |
   | Comissão, corretagem ou publicidade           | 1,5% | Não                |
   | Vazio                                         | Não  | Não                |

1. Marque **Retenção de INSS** se o serviço for cessão de mão de obra ou empreitada.

1. No cliente e no fornecedor, aba **Detalhes**, seção **Tributação**, preencha a **Opção pelo Simples Nacional**. O botão **Buscar CNPJ** a preenche quando o provedor a informa.

![Tipo de Retenção Federal e Retenção de INSS no Item](assets/screenshots/item-federal-withholding.png){ .br-shot width="466" }

## Faturar

1. Crie a **Fatura de Venda** ou a **Fatura de Compra** com o serviço.
1. Escolha o [modelo de impostos](#modelo-de-impostos) e salve. O app calcula a seção **Retenções Federais**, que vem recolhida, e preenche as linhas. Sem nenhuma linha de imposto, ele [inclui as do modelo](#sem-linhas).
1. Se uma retenção não se aplica, marque **Não Reter IRRF**, **Não Reter PIS, COFINS e CSLL** ou **Não Reter INSS** e salve de novo. Um condomínio, por exemplo, não retém o IRRF.
1. No INSS, digite em **Deduções da Base do INSS** os materiais e equipamentos discriminados no contrato e na nota.

![Retenções Federais de um serviço de limpeza de R$ 5.000,00, com R$ 1.000,00 de materiais deduzidos da base do INSS](assets/screenshots/invoice-federal-withholdings.png){ .br-shot width="700" }

Neste exemplo, as retenções somam R$ 722,50, e o cliente paga R$ 4.277,50. A receita fica com o preço cheio.

## Descontar do total { #modelo-de-impostos }

A empresa nova com o plano de contas brasileiro já tem os modelos:

| Fatura | Situação                                  | Modelo                                         |
| ------ | ----------------------------------------- | ---------------------------------------------- |
| Venda  | O cliente também retém o ISS              | `ISS Retido pelo Cliente e Retenções Federais` |
| Venda  | A empresa recolhe o ISS                   | `ISS a Recolher e Retenções Federais`          |
| Compra | Só retenções federais                     | `Retenções Federais de Terceiros`              |
| Compra | A empresa também retém o ISS do prestador | `ISS e Retenções Federais de Terceiros`        |

As linhas das retenções vêm com taxa 0, e o app as preenche ao salvar. Quando a retenção incide sobre a fatura inteira, a linha recebe a alíquota. Numa fatura com outros itens, com deduções no INSS ou com diferença de centavos, a linha passa ao tipo **Real** e recebe o valor, porque o ERPNext aplicaria a taxa a todos os itens e a arredondaria.

### Fatura sem linhas de imposto { #sem-linhas }

Se há algo a reter e a tabela de impostos está vazia, o app inclui as linhas ao salvar o rascunho e avisa:

- **Com um modelo escolhido:** as dele.
- **Sem modelo, na compra:** as de `Retenções Federais de Terceiros`. Se a empresa também retém o ISS, troque o modelo.
- **Sem modelo, na venda:** as do modelo da tabela acima, conforme **ISS Retido pelo Cliente** em cada serviço. A taxa do ISS é a da fatura, quando o app a conhece; senão, fica em 5%. Ela acompanha o rascunho a cada gravação, até você alterar a linha. Se você marcar ou desmarcar **ISS Retido pelo Cliente** depois, o app troca o modelo que incluiu. O modelo que você escolheu não muda, nem o do app se você editou a linha do ISS que sairia: confira as linhas nesses casos. Com o CRT 1 ou o MEI e sem retenção do ISS, a linha do ISS fica com taxa 0.

Sem retenção federal, a venda com [ISS retido](iss.md) recebe as linhas de `ISS Retido pelo Cliente` ou, se só alguns serviços têm o ISS retido e a empresa recolhe o dos outros fora do DAS, de `ISS a Recolher`.

Para não reter, marque a dispensa: apagar as linhas não basta. Ao enviar, o app só avisa, sem mudar o total.

### Casos especiais

- **Simples Nacional, Anexo IV, com INSS e sem retenção do ISS:** use `ISS Retido pelo Cliente e Retenções Federais` com taxa 0 na linha do ISS.
- **Empresa já cadastrada:** [crie as contas e as linhas](iss-taxes.md#empresas-ja-cadastradas).

## Se aparecer um aviso { #se-aparecer-um-aviso }

Os avisos não impedem o salvamento.

| Aviso                                              | O que fazer                                                                                                                                                       |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Preencha a Opção pelo Simples Nacional             | Preencha no cliente ou no fornecedor. Sem ela, o app calcula como se fosse não optante                                                                            |
| Os serviços têm tipos de retenção diferentes       | Faça uma fatura para cada tipo. Não aparece quando nada seria retido, como de um MEI                                                                              |
| Órgãos públicos retêm por uma tabela própria       | Digite as taxas nas linhas dos impostos, com sinal de menos (`-4,8`): elas são mantidas. O INSS é calculado. Veja [administração pública](#administracao-publica) |
| A conta tem um valor, mas as retenções pedem outro | Escolha o [modelo de impostos](#modelo-de-impostos) certo, ou corrija a linha                                                                                     |

## Regras

### Alíquotas e limites

| Tributo            | Alíquota                                                  | Quando não é retido         | Norma                                             |
| ------------------ | --------------------------------------------------------- | --------------------------- | ------------------------------------------------- |
| IRRF               | 1% ou 1,5%, conforme o tipo                               | Valor de até R$ 10,00       | IN RFB 2.356/2026, arts. 2º, 3º e 135             |
| PIS, COFINS e CSLL | 0,65%, 3% e 1%; só a CSLL para pagamento desde 01/03/2027 | Soma de até R$ 10,00        | Lei 10.833/2003, arts. 30 e 31; IN RFB 2.356/2026 |
| INSS               | 11%                                                       | Valor menor do que R$ 10,00 | Lei 8.212/1991, art. 31; IN RFB 2.110/2022        |

- **Base:** o preço dos serviços com retenção, já sem o desconto incondicional e na moeda da empresa. O IBS e a CBS somados ao total não entram. No INSS, saem as deduções.
- **Limite por fatura:** o app compara o limite com cada fatura. Ele não soma as faturas do mesmo dia ou do mês.
- **Alíquotas especiais do INSS:** os acréscimos por atividade em condições especiais não são calculados.

### Quem retém

| Situação                            | IRRF                  | PIS, COFINS e CSLL | INSS           |
| ----------------------------------- | --------------------- | ------------------ | -------------- |
| Prestador e tomador fora do Simples | Sim                   | Sim                | Sim            |
| Prestador ME/EPP                    | Não                   | Não                | Só no Anexo IV |
| Prestador MEI                       | Não                   | Não                | Não            |
| Tomador ME/EPP ou MEI               | Não, desde 01/01/2027 | Não                | Sim            |
| Pessoa física ou outro país         | Não                   | Não                | Não            |

A opção da sua empresa vem do [CRT](tax-regime.md). O país do cliente vem do endereço da fatura ou, sem esse endereço, do [endereço do cliente](tax-id.md#endereco-do-customer); o do fornecedor, do cadastro. Sem país informado, o app assume Brasil. O anexo do serviço vem do **Anexo do Simples Nacional** do Item. Numa fatura de ME/EPP com anexos diferentes, só os itens do Anexo IV entram na base do INSS.

### Fim do PIS e da COFINS { #fim-do-pis-e-da-cofins }

A LC 214/2025, art. 509, deixa só a CSLL na retenção. O [comunicado da Receita Federal e do Comitê Gestor do IBS](https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2026/dezembro/comunicado-conjunto-receita-federal-do-brasil-2013-rfb-e-comite-gestor-do-ibs-2013-cgibs) mantém o PIS e a COFINS até 28/02/2027, com as mesmas regras.

A retenção é feita no pagamento. Por isso, o app usa o último vencimento da fatura: com vencimento até 28/02/2027, retém 4,65%; depois, 1%. Se o pagamento ocorrer do outro lado dessa data, ou em parcelas dos dois lados, ajuste com o contador. O comunicado não trata da retenção em particular: confirme esta leitura com ele.

### Administração pública { #administracao-publica }

Órgãos públicos retêm por uma tabela própria, que depende do ente e do que é fornecido. Com **Administração Pública** marcado no cliente, o app calcula só o INSS e mantém as taxas digitadas nas outras linhas. Na venda, uma taxa positiva somaria ao total: digite-a com sinal de menos.

### Devolução

Repete as alíquotas e as dispensas da fatura original, na proporção dos itens devolvidos, qualquer que seja a data. Se as contas da Company mudaram depois da fatura, o app avisa: as linhas copiadas têm as contas antigas, e o valor delas deve ser conferido à mão.

## Recolher e compensar

- **Vendas:** os valores ficam nas contas `... a Compensar`, até a apuração do tributo. No Simples Nacional, o INSS retido no Anexo IV também fica nelas.
- **Compras:** os valores ficam nas contas `... Retido de Terceiros a Recolher`. O PIS, a COFINS e a CSLL dividem uma conta, porque são pagos no mesmo DARF.

O app não emite guias nem entrega declarações. Veja as [contas de tributos](company-defaults.md#contas-de-tributos).

## Detalhes técnicos

A [conferência dos impostos](iss-calculation.md#conferencia-dos-impostos) segue a regra compartilhada.

Regras em `brazil_compliance/core/taxes/withholdings.py`; leitura e gravação das faturas em `brazil_compliance/validators/withholdings.py`. As linhas são incluídas e preenchidas no `before_validate` da Sales Invoice e da Purchase Invoice, antes de o ERPNext calcular o total; os demais valores, no `validate`. As linhas são reconhecidas pelas contas da Company: sem elas, nada é descontado nem comparado. Tributos com a mesma conta dividem a linha. Cada conta deve ter uma só linha, do tipo **Sobre o Total Líquido** ou **Real** e, nas compras, que deduza.

### Retenção do ERPNext { #retencao-do-erpnext }

A **Categoria de Retenção Fiscal** do ERPNext não é usada: nas vendas, ela soma o imposto ao total em vez de descontar, e aceita uma só categoria por item. Os campos dela, como **Considerar para Retenção de Impostos**, só aparecem quando estão preenchidos, no cliente, no fornecedor, no Item, nas faturas e no pagamento. Para usá-la, apague em **Personalizar Formulário** a condição de exibição de cada campo. Os identificadores estão em [campos customizados](custom-fields.md#sales-invoice).
