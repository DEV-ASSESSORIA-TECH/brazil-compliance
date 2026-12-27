# IBS e CBS na fatura de venda

O app registra a classificação do serviço e calcula a base, as alíquotas e os valores do IBS e da CBS da fatura. O cálculo é informativo e segue o layout da NFS-e nacional.

<div class="admonition warning" markdown>
<p class="admonition-title">Os valores não entram no total</p>

O IBS e a CBS não são somados ao total da fatura nem lançados na contabilidade, mesmo com a cobrança iniciada.

</div>

## Classificar o serviço no Item

1. Abra o Item do [serviço](services.md), na aba **Imposto**, seção **Brasil**.
1. Escolha a **Classificação Tributária do IBS e da CBS**. As listas só mostram os códigos aceitos na NFS-e.
1. Escolha o **Indicador da Operação**.
1. Salve.

As duas escolhas são do contador. As opções estão na página da [classificação](tax-classification.md).

## Faturar

1. Crie a **Fatura de Venda** com o serviço e salve. A seção **IBS e CBS** é preenchida.
1. Se esta operação for diferente da do Item, como uma exportação, troque a classificação ou o indicador na fatura e salve de novo.

O valor escolhido na fatura é mantido. O que veio do Item acompanha o Item.

**IBS e CBS São Cobrados** fica desmarcado enquanto o destaque é só um teste; veja os [períodos](ibs-cbs-rates.md#tabela).

## Se aparecer um aviso

Os avisos não impedem o salvamento. Os valores ficam zerados.

| Aviso                                                                                     | O que fazer                                                                                                    |
| ----------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| Falta a classificação ou o indicador                                                      | Preencha no Item ou na fatura. Itens com classificações diferentes não têm padrão: escolha na fatura ou separe |
| A classificação ou o indicador não é aceito na NFS-e, ou a classificação não vale na data | Escolha outro na fatura e corrija o Item                                                                       |
| A classificação tem alíquotas ou regras próprias                                          | Calcule com o contador: alíquota fixa ou uniforme, diferimento e suspensão                                     |
| Venda para a administração pública                                                        | Calcule com o contador: há um redutor nas compras governamentais                                               |
| Falta a receita, a folha ou o anexo do Simples                                            | Informe a [receita e a folha](simples-nacional.md) dos meses citados, ou o anexo no Item                       |
| A classificação não é permitida no Simples Nacional                                       | Escolha outra com o contador                                                                                   |
| Falta o ISS                                                                               | Resolva o [aviso do ISS](iss.md#se-aparecer-um-aviso)                                                          |
| Não há alíquotas para a data                                                              | Atualize o app: a [tabela](ibs-cbs-rates.md) não tem o período                                                 |

## Quem tem os valores calculados { #por-regime }

| Empresa                                                      | CBS           | IBS           |
| ------------------------------------------------------------ | ------------- | ------------- |
| Regime normal (CRT 3)                                        | Calculada     | Calculado     |
| Simples Nacional com **IBS e CBS no Regime Regular** marcado | Calculada     | Calculado     |
| Simples Nacional, CRT 1                                      | Dentro do DAS | Dentro do DAS |
| Simples Nacional acima do sublimite, CRT 2                   | Dentro do DAS | Calculado     |
| MEI (CRT 4)                                                  | Não calculada | Não calculado |

- Marque **IBS e CBS no Regime Regular** na [empresa](tax-regime.md#ibs-e-cbs-no-regime-regular) que optou por pagar os dois fora do DAS.
- No Simples Nacional sem essa opção, os valores aparecem a partir de 01/03/2027, quando o destaque passa a ser obrigatório.

## Simples Nacional { #simples-nacional }

O IBS e a CBS que a empresa paga dentro do DAS aparecem em campos próprios. É esse valor que dá crédito ao cliente do regime regular.

1. Mantenha a [receita e a folha](simples-nacional.md) dos meses anteriores informadas e o **Anexo do Simples Nacional** no Item.
1. Salve a fatura. O app preenche a **Receita Bruta do Simples Nacional**, as alíquotas e os valores.

Exemplo: no Anexo III, com RBT12 de R$ 600.000,00, a alíquota efetiva é 10,56%. A parte da CBS, de 16,41%, dá 1,73%, e a do IBS, de 0,19%, dá 0,02%. Num serviço de R$ 1.000,00, são R$ 17,30 de CBS e R$ 0,20 de IBS.

Esses valores já estão no preço: não aumentam o total da nota.

## Regras

- **Base:** total líquido dos serviços, já sem o desconto incondicional, menos o ISS da fatura (LC 214/2025, art. 12), na moeda da empresa.
- **Alíquota:** a padrão da data da fatura, com a redução da classificação. Não é arredondada: 0,05% com redução de 30% é 0,035%.
- **Dentro do DAS:** a base é o total líquido dos serviços, sem descontar o ISS. A alíquota é a parte de cada tributo na [alíquota efetiva](simples-nacional-rules.md) do mês (LC 123/2006, art. 23, § 2º), com duas casas, como na NFS-e. A redução da classificação e o redutor das compras governamentais não se aplicam.
- **Receita bruta no Simples:** a [classificação](tax-classification.md) define se a operação conta como receita. Exportação conta, com IBS e CBS zerados.
- **Início:** faturas com data a partir de 01/01/2027. Antes, a base também exclui o PIS e a Cofins, que a fatura não tem.
- **Operação sem tributação:** isenção, imunidade e exportação têm classificação e valores zerados, sem aviso.
- **Serviços com códigos nacionais diferentes:** nada é calculado, como no ISS.
- **Regime especial do ISS:** a base não desconta o ISS, porque o app não o calcula.
- **Devolução:** repete a classificação e as alíquotas da fatura original, com a base dos itens devolvidos.
- **Fatura duplicada:** usa de novo a classificação do Item.
- **Mercadorias:** a seção só trata itens com código de tributação nacional.

## Detalhes técnicos

Código em `brazil_compliance/validators/ibs_cbs.py`, no `validate` da Sales Invoice, depois do ISS. Os identificadores estão em [campos customizados](custom-fields.md#sales-invoice). As fórmulas são as dos campos `vBC`, `vReceitaBrutaSN`, `vCBSSN` e `vIBSSN` do Anexo VI da [documentação técnica da NFS-e](https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica/rtc).
