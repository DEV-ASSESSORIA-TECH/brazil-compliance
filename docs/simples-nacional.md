# Simples Nacional

O app soma a receita das faturas, calcula a alíquota efetiva e o ISS de cada mês e avisa quando a empresa se aproxima dos limites. Ele não calcula o valor do DAS nem transmite o PGDAS-D.

As telas ficam em **BR** > **Simples Nacional**.

## Preparar

1. Na [empresa](company.md), informe o CNPJ, o CRT `1 - Simples Nacional` e a **Data de Fundação**.
1. Em cada serviço, escolha o [anexo](#anexo-do-servico).
1. Preencha os [meses anteriores](#preencher-os-meses-anteriores) ao uso do ERPNext.

### Anexo do serviço { #anexo-do-servico }

O campo **Anexo do Simples Nacional** fica no Item, na aba **Imposto**. Confirme o anexo com o contador.

| Valor                      | Quando usar                                      |
| -------------------------- | ------------------------------------------------ |
| `Anexo III`                | Serviços sempre tributados pelo Anexo III        |
| `Anexo IV`                 | Serviços sempre tributados pelo Anexo IV         |
| `Anexo III ou V (Fator R)` | Serviços cujo anexo depende da folha de cada mês |

Produtos, com **Manter estoque** marcado, são sempre do Anexo I. A venda de produtos industrializados pela empresa, do Anexo II, não é calculada.

### Preencher os meses anteriores { #preencher-os-meses-anteriores }

A alíquota de um mês depende da receita de até 13 meses antes. A tela pede os últimos 14, para calcular também o mês anterior.

1. Em **Meses**, clique em **Preencher Meses Anteriores** e escolha a empresa.
1. Digite a receita de cada mês e, se houver serviços sujeitos ao Fator R, a folha. Digite 0 quando não houve. Se os meses são iguais, preencha a primeira linha e clique em **Repetir a Primeira Linha nos Meses Vazios**.
1. Com filiais, digite a soma de todos os estabelecimentos.
1. Exclua da lista os meses que não quer informar agora e salve.

![Diálogo para preencher a receita e a folha dos meses anteriores](assets/screenshots/simples-previous-months.png){ .br-shot width="700" }

Nos meses com faturas, a receita já vem preenchida e continua acompanhando as faturas, a menos que você mude o valor. Os meses que ficaram sem folha voltam à lista quando há serviços sujeitos ao Fator R.

## Todo mês { #informar-a-folha-do-mes }

Em **Meses**, clique em **Adicionar** e informe a **Folha Paga**: salários, pró-labore, contribuição previdenciária patronal e FGTS pagos no mês. Ela é usada só no Fator R: sem serviços sujeitos a ele, não é preciso informá-la.

![Mês com o Fator R, a RBT12 e as alíquotas de cada anexo](assets/screenshots/simples-month.png){ .br-shot width="700" }

- Num mês sem folha, marque **Sem Folha no Mês**. A folha vazia conta como não informada, e o Fator R não é calculado.
- Marque **Digitar a Receita** quando as faturas não têm toda a receita do mês. O valor digitado substitui o das faturas.
- Informe cada mês uma vez: ele vale para a matriz e as filiais.

O relatório **Receita e Alíquotas** traz 12 meses de uma vez e diz que receita e que folha faltam. A coluna **Origem** mostra de onde vem a receita de cada mês e se a RBT12 ou a folha está incompleta. Enquanto falta a receita de algum mês, a RBT12 e a alíquota ficam vazias. Com filiais, os valores são a soma dos estabelecimentos. Para a declaração, use o [relatório para o PGDAS-D](pgdas-d.md).

![Relatório com a receita, a folha, a RBT12 e as alíquotas de 12 meses; as alíquotas só aparecem nos meses completos](assets/screenshots/simples-revenue-report.png){ .br-shot width="700" }

### Lançar o DAS { #lancar-o-das }

Depois de calcular o DAS no PGDAS-D, registre-o com um **Lançamento no Livro Diário**, no último dia do mês da receita:

| Conta                         | Débito       | Crédito      |
| ----------------------------- | ------------ | ------------ |
| `(-) Simples Nacional`        | Valor do DAS |              |
| `Simples Nacional a Recolher` |              | Valor do DAS |

No pagamento, debite `Simples Nacional a Recolher` e credite o banco. As duas contas já vêm na [empresa nova](company-defaults.md#contas-de-tributos). Confirme o lançamento com a contabilidade, sobretudo quando houver encargos por atraso.

## ISS retido na fatura

Com o CRT 1, quando você marca **ISS Retido pelo Cliente**, o app preenche a alíquota com o [ISS efetivo](simples-nacional-rules.md#iss-retido) do anexo e corrige a linha do [modelo de impostos](iss-taxes.md#ajustar-a-taxa).

- Uma alíquota digitada é mantida. Apague-a para o app calcular de novo.
- Quando falta algum dado, a alíquota fica vazia e o aviso diz o que preencher.
- Serviços de anexos diferentes podem ficar na mesma fatura: cada NFS-e tem a sua alíquota. [Veja como](invoice-services.md).
- Ao desmarcar a retenção, a linha de imposto volta a zero se ainda tiver a alíquota calculada. Uma taxa alterada à mão continua: retire o modelo de impostos.

## IBS e CBS na fatura

A partir de 01/03/2027, a fatura de serviço mostra o IBS e a CBS pagos dentro do DAS, calculados com a receita e o anexo informados. Veja [IBS e CBS na fatura](ibs-cbs.md#simples-nacional).

## Avisos de limite

O app avisa quando a receita do ano passa de 80% do sublimite, do sublimite, do limite e de mais de 20% de cada um deles. O aviso aparece no mês e chega uma vez por nível, no sino do ERPNext.

![Notificação de receita perto do sublimite](assets/screenshots/simples-limit-notification.png){ .br-shot width="355" }

Acima do limite, o aviso diz quando a empresa sai do Simples Nacional e quando o ISS e o ICMS saem, o que acontece antes.

Nenhuma venda é bloqueada, e o CRT não muda sozinho: com a receita acima do sublimite, confirme com o contador quando passar a empresa para o CRT 2. Veja [os valores e os efeitos](simples-nacional-rules.md#sublimite-e-limite).

## Detalhes técnicos

O que conta como receita e quem vê cada dado está nas [regras do Simples Nacional](simples-nacional-rules.md). O cálculo está em `brazil_compliance/core/taxes/simples.py`, a leitura das faturas em `brazil_compliance/simples/months.py`, as tabelas em `brazil_compliance/tables/simples.py` e os avisos, num job diário, em `brazil_compliance/simples/alerts.py`. Para usar os valores em outro app, veja [integrações](integrations.md#aliquotas-do-simples-nacional).
