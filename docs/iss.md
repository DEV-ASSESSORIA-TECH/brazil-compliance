# ISS na fatura de venda

O app define o município, a alíquota e o valor do ISS da fatura e confere os impostos. Ele não emite NFS-e.

<div class="admonition tip" markdown>
<p class="admonition-title">Antes da primeira fatura</p>

1. Informe o CRT da [empresa](company.md).
1. Escolha o código de tributação nacional de cada [serviço](services.md).
1. No regime normal ou com o CRT 2, tenha a [alíquota](iss-rates.md) do município.

</div>

## Faturar um serviço { #na-fatura-de-venda }

1. Crie a **Fatura de Venda** com o cliente e o serviço.
1. Escolha o [modelo de impostos](iss-taxes.md#modelos-prontos) da situação. Sem retenção, o CRT 1 e o MEI não usam nenhum, salvo o CRT 1 no [regime regular do IBS e da CBS](ibs-cbs.md#modelo-de-impostos); o CRT 2 usa `ISS a Recolher`, como o regime normal.
1. Se o município manda o cliente reter, marque **ISS Retido pelo Cliente** na seção **ISS**. Para reter só alguns serviços, marque a linha deles em **Serviços por NFS-e**, que aparece depois de salvar. Sem nenhum modelo escolhido, o app inclui as linhas do imposto ao salvar e troca o modelo que ele incluiu se você mudar a retenção depois. Se você editou a linha do ISS, ele não troca: confira o modelo e as linhas.
1. Salve. O app preenche a seção e avisa se algo não bate.

![Fatura com ISS retido: a linha de imposto acompanha a alíquota calculada](assets/screenshots/invoice-iss-withheld.png){ .br-shot width="700" }

A seção **ISS** aparece quando a empresa é do Brasil e um item tem código de tributação nacional. Fica aberta no rascunho e recolhida depois do envio.

Depois do envio, em **Ver** > **Livro Razão**, o cliente deve o valor sem o ISS, e o imposto retido reduz a receita:

![Livro Razão da fatura com ISS retido: R$ 965,70 do cliente, R$ 34,30 de ISS e R$ 1.000,00 de receita](assets/screenshots/invoice-general-ledger.png){ .br-shot width="700" }

## O que você pode mudar

| Campo                   | O que o app faz                                                                                         | Quando mudar                                                                                                                    |
| ----------------------- | ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| Tributação do ISS       | Começa como `Tributável`                                                                                | Imunidade, exportação de serviço ou não incidência                                                                              |
| Município da Prestação  | Usa o do endereço do cliente nos serviços devidos no local da prestação; nos demais, o da empresa       | O serviço foi prestado em outro lugar                                                                                           |
| ISS Suspenso por        | Fica vazio                                                                                              | Há decisão judicial ou processo administrativo                                                                                  |
| ISS Retido pelo Cliente | Fica desmarcado                                                                                         | A lei do município manda o cliente reter                                                                                        |
| Alíquota do ISS         | Usa a do município ou, no CRT 1 com retenção, o [ISS efetivo](simples-nacional.md#iss-retido-na-fatura) | Corrija o [cadastro](iss-rates.md); [sem alíquota ou no Simples](iss-calculation.md#municipio-e-aliquota), siga a regra própria |

Com serviços de códigos diferentes, o app calcula cada um e mostra a [lista das notas](invoice-services.md).

**ISS Devido em**, a base e o valor são calculados. Veja [como o app calcula](iss-calculation.md).

## Se aparecer um aviso

Os avisos não impedem o salvamento.

| Aviso                                                                        | O que fazer                                                                                                                                                |
| ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Falta a alíquota do município                                                | Digite a alíquota na fatura, ou [importe ou cadastre](iss-rates.md)                                                                                        |
| Não se sabe onde o ISS é devido                                              | Preencha o **Município da Prestação** ou complete os endereços                                                                                             |
| A alíquota do Simples não foi calculada                                      | Preencha o que a mensagem pede, como a [receita de um mês](simples-nacional.md), ou digite a alíquota: a tabela do município não vale nesse caso           |
| O aviso começa pelo nome de um serviço                                       | Ele é só dos serviços citados; veja [fatura com vários serviços](invoice-services.md)                                                                      |
| Os impostos têm ISS que não vem do município                                 | O valor usa a taxa do modelo, em geral 5%: informe a alíquota antes de enviar                                                                              |
| Nenhum item tem código de tributação                                         | Escolha o código no [serviço](services.md); se a fatura só tem mercadorias, retire o ISS dos impostos                                                      |
| Os impostos descontam o ISS, mas **ISS Retido pelo Cliente** está desmarcado | Marque o campo se o cliente retém; senão, troque o [modelo de impostos](iss-taxes.md#modelos-prontos)                                                      |
| Os impostos não batem com o ISS                                              | Confira o [modelo de impostos](iss-taxes.md) e a taxa dele; veja a [conferência](iss-calculation.md#conferencia-dos-impostos){ #conferencia-dos-impostos } |

A fatura é recusada quando:

- a [retenção não é aceita](iss-calculation.md#retencao-recusada){ #retencao-recusada };
- a suspensão do ISS está sem o número do processo;
- a alíquota digitada passa de 5%;
- ela é enviada com o ISS retido e sem a alíquota. O rascunho pode ser salvo.
