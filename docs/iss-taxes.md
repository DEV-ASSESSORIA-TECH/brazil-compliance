# Configurar os impostos da fatura

O app calcula o ISS, o IBS, a CBS e as retenções federais, mas não cria linhas de imposto. Os lançamentos contábeis vêm dos modelos de impostos do ERPNext, que uma empresa nova com o plano de contas brasileiro já recebe prontos. Com outro plano, o app só cria os modelos cujas contas existem nele; crie os demais com as [linhas abaixo](#vendas).

## Modelos prontos

| Situação da fatura                                    | Modelo                    | O cliente paga   |
| ----------------------------------------------------- | ------------------------- | ---------------- |
| CRT 1 ou MEI, sem retenção                            | Nenhum: o ISS está no DAS | Preço do serviço |
| Com retenção pelo cliente                             | `ISS Retido pelo Cliente` | Valor líquido    |
| Regime normal ou CRT 2, sem retenção                  | `ISS a Recolher`          | Preço do serviço |
| CRT 1 no regime regular do IBS e da CBS, sem retenção | `IBS e CBS`               | Preço do serviço |
| Compra com retenção do ISS do fornecedor              | `ISS Retido de Terceiros` | Valor líquido    |

Quando há [retenções federais](federal-withholdings.md#modelo-de-impostos), use o modelo equivalente com **Retenções Federais** no nome.

![Modelo ISS a Recolher: a linha 1 desconta o ISS, a CBS e o IBS vêm com taxa 0 e a linha 4 devolve o ISS ao total](assets/screenshots/taxes-template.png){ .br-shot width="700" }

Os modelos de vendas também têm as linhas da CBS e do IBS, que ficam em 0 até o início da cobrança, em 01/03/2027. Depois, no regime regular, o cliente paga também os dois. Veja [IBS e CBS na fatura](ibs-cbs.md#modelo-de-impostos).

## Ajustar a taxa

As linhas do ISS vêm com 5%, o máximo da lei, e não com a alíquota do seu município.

- **Regime normal ou CRT 2:** troque a taxa no modelo. A fatura avisa quando ela difere da **Alíquota do ISS**.

- **CRT 1 com retenção:** deixe como está. Ao salvar a fatura, o app corrige a linha. Se o aviso disser que a alíquota não foi calculada, a linha continua com 5%: preencha o que falta, ou digite a alíquota, antes de enviar.

- **IBS, CBS e retenções federais:** deixe como está. O app põe a alíquota em cada fatura.

Nenhum modelo é padrão, e a fatura nova começa sem impostos. Se a maioria das suas faturas usa o mesmo, marque **Padrão** nele. Confirme as contas com a contabilidade; o app não muda os modelos de novo.

## Empresas já cadastradas

Ao ser instalado, o app desmarca **Padrão** nos modelos `Brazil …` das empresas brasileiras que ainda não têm lançamentos contábeis. Sem isso, o ICMS da empresa padrão entraria também nas faturas das outras, que não poderiam ser salvas.

As empresas com lançamentos não mudam, e a atualização do app não desmarca nada. Nesses casos:

1. Em **Modelo de Encargos e Impostos Sobre Vendas** e em **Modelo de Encargos e Impostos Sobre Compras**, desmarque **Padrão** no `Brazil ICMS 19%`.
1. Remova a linha de ICMS dos rascunhos já salvos.

Os modelos também não são criados nas empresas já cadastradas: crie os que o regime pedir, com as linhas abaixo.

Para o IBS e a CBS:

1. No plano de contas, crie `CBS a Recolher` e `IBS a Recolher`, do tipo Tax.
1. Na empresa, aba **Contas**, preencha **Conta de CBS a Recolher** e **Conta de IBS a Recolher**.
1. Acrescente as duas [linhas](#linhas-do-ibs-e-da-cbs) aos modelos de vendas.

Para as retenções federais:

1. No plano de contas, crie as [contas](company-defaults.md#contas-de-tributos) que usar, do tipo Tax.
1. Na empresa, aba **Contas**, preencha-as em **Contas das Retenções Federais**.
1. Acrescente as [linhas](#linhas-das-retencoes-federais) aos modelos.

## Regras

### Contas

| Conta                              | Natureza                 | Na empresa nova                      |
| ---------------------------------- | ------------------------ | ------------------------------------ |
| ISS sobre serviços                 | Dedução da receita bruta | `(-) ISS sobre Serviços`             |
| ISS a recolher                     | Passivo                  | `ISS a Recolher`                     |
| ISS retido de terceiros a recolher | Passivo                  | `ISS Retido de Terceiros a Recolher` |
| CBS a recolher                     | Passivo                  | `CBS a Recolher`                     |
| IBS a recolher                     | Passivo                  | `IBS a Recolher`                     |

Numa empresa com o plano `Brasileira - Planilha de Contas`, do ERPNext, a conta de ISS sobre serviços é a `(-) ISS 1`; as outras têm o mesmo nome. Os nomes e a posição das contas são decisão da contabilidade.

### Vendas

As linhas do ISS têm tipo **Sobre o Total Líquido**. O ERPNext aceita taxa negativa em vendas: a linha diminui o total da fatura e lança a débito na conta da linha.

| Situação                             | Linhas do modelo                                                                                       |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| CRT 1, com retenção                  | ISS sobre serviços, taxa negativa igual à alíquota efetiva                                             |
| Regime normal ou CRT 2, sem retenção | ISS sobre serviços, taxa negativa igual à alíquota do município; ISS a recolher, a mesma taxa positiva |
| Regime normal ou CRT 2, com retenção | ISS sobre serviços, taxa negativa igual à alíquota do município                                        |

Com retenção, o cliente fica devendo o valor líquido e a receita fica com o preço cheio. No regime normal ou no CRT 2 sem retenção, as duas linhas se anulam no total e registram a dedução e a obrigação de recolher. No CRT 1 sem retenção, o ISS é apurado no PGDAS-D e lançado fora da fatura.

O app corrige a taxa no CRT 1 quando a alíquota foi calculada ou digitada, a **Conta de ISS sobre Serviços** da empresa está em uma única linha **Sobre o Total Líquido** e todos os itens têm código de tributação nacional. Nos demais casos, ajuste à mão.

Serviços com alíquotas diferentes usam um **Modelo de Imposto do Item** por alíquota, com as mesmas contas do modelo de vendas. Para escolher o modelo pelo cliente, use **Categoria de Impostos** no cliente e **Regras de Aplicação de Impostos**.

#### Linhas do IBS e da CBS { #linhas-do-ibs-e-da-cbs }

O ISS não entra na base do IBS e da CBS. Por isso, a ordem das linhas importa:

1. ISS sobre serviços, com a taxa negativa.
1. CBS a recolher, tipo **No Total da Linha Anterior**, **Linha de Referência #** 1 e taxa 0.
1. IBS a recolher, com o mesmo tipo, a mesma referência e taxa 0.
1. ISS a recolher, se houver.

Sem ISS na fatura, a CBS e o IBS são as únicas linhas, do tipo **Sobre o Total Líquido**. Use uma linha só para cada conta: com duas, o app não muda a taxa.

### Compras

Se a fatura também tem mercadorias, o app calcula a linha só sobre os serviços, com a taxa dela: a linha passa ao tipo **Real**. São serviços os itens com código de tributação nacional ou com retenção federal. Se nenhum item for reconhecido como serviço, a taxa vale para a fatura inteira. Um valor que você digitar é mantido.

O modelo de compras tem uma linha que deduz, na conta ISS retido de terceiros a recolher, com a alíquota informada na NFS-e do prestador. O total fica com o valor a pagar ao fornecedor, e o valor retido é recolhido em guia do município.

O PIS, a COFINS e a CSLL retidos do fornecedor ficam numa linha só, com as outras [retenções federais](#linhas-das-retencoes-federais).

### Linhas das retenções federais { #linhas-das-retencoes-federais }

Uma linha para cada conta, depois das demais, do tipo **Sobre o Total Líquido** e com taxa 0. Nas compras, a linha deve deduzir. Nas vendas, o INSS leva a descrição `Retenção para a Previdência Social`, que a nota deve mostrar (IN RFB 2.110/2022, art. 121).

### Modelos que o ERPNext criaria

O ERPNext criaria `Brazil ICMS 19%`, como padrão em vendas e compras, e outros quatro modelos. Eles somam ao preço impostos que já estão dentro dele: um serviço de R$ 950,00 virava uma fatura de R$ 1.130,50. O app remove esses modelos e as contas deles na criação da empresa. Se o ERPNext os criar depois, na importação de um plano de contas ou na mudança do país, eles ficam sem a marca de padrão.

A [conferência dos impostos](iss-calculation.md#conferencia-dos-impostos) avisa quando a fatura não bate com o ISS. Quem paga e quem retém em cada regime está nas [regras do ISS](iss-rules.md).
