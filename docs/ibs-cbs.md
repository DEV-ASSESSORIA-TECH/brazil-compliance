# IBS e CBS na fatura de venda

O app registra a classificação do serviço e calcula a base, as alíquotas e os valores do IBS e da CBS da fatura, conforme o layout da NFS-e nacional. A partir de 01/03/2027, o [modelo de impostos](#modelo-de-impostos) soma os dois ao total.

<div class="admonition warning" markdown>
<p class="admonition-title">O cliente paga mais do que o preço do serviço</p>

No regime regular, o IBS e a CBS são cobrados por fora: um serviço de R$ 1.000,00, com R$ 50,00 de ISS, vira uma fatura de R$ 1.099,75. Sem o modelo de impostos, a fatura mostra os valores, mas o total não os inclui.

</div>

## Classificar o serviço no Item

1. Abra o Item do [serviço](services.md), na aba **Imposto**, seção **Brasil**.
1. Escolha a **Classificação Tributária do IBS e da CBS**. As listas só mostram os códigos aceitos na NFS-e.
1. Escolha o **Indicador da Operação**.
1. Salve.

As duas escolhas são do contador. As opções estão na página da [classificação](tax-classification.md).

## Faturar

1. Crie a **Fatura de Venda** com o serviço e salve. A seção **IBS e CBS**, que vem recolhida, é preenchida; os valores aparecem quando não são zero.
1. Escolha o [modelo de impostos](#modelo-de-impostos) e salve de novo.
1. Se esta operação for diferente da do Item, como uma exportação, troque a classificação ou o indicador na fatura e salve de novo.

O valor escolhido na fatura é mantido. O que veio do Item acompanha o Item.

Enquanto o destaque é só um teste, os valores não são somados ao total; veja os [períodos](ibs-cbs-rates.md#tabela).

## Somar ao total { #modelo-de-impostos }

Os modelos de vendas da empresa nova já têm as linhas da CBS e do IBS. Escolha o modelo pela situação do ISS:

| Situação da fatura                                         | Modelo                    |
| ---------------------------------------------------------- | ------------------------- |
| Regime normal ou CRT 2, sem retenção do ISS                | `ISS a Recolher`          |
| Com retenção do ISS pelo cliente                           | `ISS Retido pelo Cliente` |
| CRT 1 com **IBS e CBS no Regime Regular**, sem ISS a reter | `IBS e CBS`               |
| CRT 1 sem essa opção, ou MEI, sem ISS a reter              | Nenhum                    |

Se o cliente também retém tributos federais, use o [modelo com as retenções](federal-withholdings.md#modelo-de-impostos).

As linhas vêm com taxa 0, e o app põe a alíquota ao salvar a fatura:

- **Até 28/02/2027:** a taxa fica em 0, porque o destaque é só um teste.
- **A partir de 01/03/2027:** a taxa é a da CBS e a do IBS estadual e municipal somados, já com a redução da classificação.
- **Dentro do DAS:** a taxa fica em 0. Nada é somado ao preço.

![Fatura de R$ 1.000,00 em 01/03/2027: a CBS de R$ 98,80 e o IBS de R$ 0,95 levam o total a R$ 1.099,75](assets/screenshots/invoice-ibs-cbs-taxes.png){ .br-shot width="700" }

Quando o app não sabe a alíquota, mostra um [aviso](#se-aparecer-um-aviso), e uma taxa digitada na linha é mantida.

Orçamentos e pedidos não recebem a alíquota: avise o cliente do valor total. A fatura criada a partir deles é atualizada ao salvar.

Numa empresa já cadastrada, [crie as contas e as linhas](iss-taxes.md#empresas-ja-cadastradas).

## Se aparecer um aviso { #se-aparecer-um-aviso }

Os avisos não impedem o salvamento. Exceto na diferença dos impostos, ficam zerados os valores dos tributos que não puderam ser calculados. No CRT 2, a falta de dados do Simples Nacional pode impedir o cálculo da CBS no DAS sem impedir o do IBS no regime regular.

| Aviso                                                                                     | O que fazer                                                                                                                                              |
| ----------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Falta a classificação ou o indicador                                                      | Preencha no Item ou na fatura. Itens com classificações diferentes vão em [notas diferentes](invoice-services.md); a escolhida na fatura vale para todos |
| A classificação ou o indicador não é aceito na NFS-e, ou a classificação não vale na data | Escolha outro na fatura e corrija o Item                                                                                                                 |
| A classificação tem alíquotas ou regras próprias                                          | Calcule com o contador: alíquota fixa ou uniforme, diferimento e suspensão                                                                               |
| A conta tem um valor nos impostos, mas o IBS e a CBS pedem outro                          | Escolha o [modelo de impostos](#modelo-de-impostos) certo, ou corrija a linha. Confira também a taxa do ISS                                              |
| Venda para a administração pública                                                        | Calcule com o contador: há um redutor nas compras governamentais                                                                                         |
| Falta a receita, a folha ou o anexo do Simples                                            | Informe a [receita e a folha](simples-nacional.md) dos meses citados, ou o anexo no Item                                                                 |
| A classificação não é permitida no Simples Nacional                                       | Escolha outra com o contador                                                                                                                             |
| Falta o ISS                                                                               | Resolva o [aviso do ISS](iss.md#se-aparecer-um-aviso)                                                                                                    |
| Não há alíquotas para a data                                                              | Atualize o app: a [tabela](ibs-cbs-rates.md) não tem o período                                                                                           |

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

- **Cobrança por fora:** o IBS e a CBS não integram a própria base (LC 214/2025, art. 12, § 2º, I) e são somados ao valor líquido, como no campo `vTotNF` da NFS-e.
- **Base:** total líquido dos serviços, já sem o desconto incondicional, menos o ISS da fatura (LC 214/2025, art. 12), na moeda da empresa.
- **Alíquota:** a padrão da data da fatura, com a redução da classificação. Não é arredondada: 0,05% com redução de 30% é 0,035%.
- **Dentro do DAS:** a base é o total líquido dos serviços, sem descontar o ISS. A alíquota é a parte de cada tributo na [alíquota efetiva](simples-nacional-rules.md) do mês (LC 123/2006, art. 23, § 2º), com duas casas, como na NFS-e. A redução da classificação e o redutor das compras governamentais não se aplicam.
- **Receita bruta no Simples:** a [classificação](tax-classification.md) define se a operação conta como receita. Exportação conta, com IBS e CBS zerados.
- **Início:** faturas com data a partir de 01/01/2027. Antes, a base também exclui o PIS e a Cofins, que a fatura não tem.
- **Operação sem tributação:** isenção, imunidade e exportação têm classificação e valores zerados, sem aviso.
- **Serviços que vão em NFS-e diferentes:** cada um tem a sua base, alíquota e valor; veja [fatura com vários serviços](invoice-services.md).
- **Regime especial do ISS:** a base não desconta o ISS, porque o app não o calcula.
- **Devolução:** repete a classificação e as alíquotas da fatura original, com a base dos itens devolvidos.
- **Fatura duplicada:** usa de novo a classificação do Item.
- **Mercadorias:** a seção só trata itens com código de tributação nacional. Numa fatura de um só serviço que também tem outros itens, o app não muda a taxa das linhas de imposto.
- **Arredondamento:** o IBS é uma linha só. O total pode diferir em R$ 0,01 do da NFS-e, que arredonda o estadual e o municipal separados.
- **Compras:** o crédito do IBS e da CBS das compras não é calculado.

## Detalhes técnicos

A [conferência dos impostos](iss-calculation.md#conferencia-dos-impostos) segue a regra compartilhada.

Regras em `brazil_compliance/core/taxes/ibs_cbs.py`; leitura e gravação da fatura em `brazil_compliance/validators/ibs_cbs.py`. A taxa das linhas de imposto é posta no `before_validate` da Sales Invoice, antes de o ERPNext calcular o total; os demais valores, no `validate`, depois do ISS. As linhas são reconhecidas pela **Conta de CBS a Recolher** e pela **Conta de IBS a Recolher** da Company; sem as contas, nada é somado nem comparado. Os identificadores estão em [campos customizados](custom-fields.md#sales-invoice). As fórmulas são as dos campos `vBC`, `vTotNF`, `vReceitaBrutaSN`, `vCBSSN` e `vIBSSN` do Anexo VI da [documentação técnica da NFS-e](https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica/rtc).
