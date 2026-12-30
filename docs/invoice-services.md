# Fatura com vários serviços

Uma NFS-e tem um só código de serviço, mas a fatura pode ter vários. O app separa os itens por nota, calcula os impostos de cada uma e mantém uma cobrança só.

## Faturar

1. Crie a **Fatura de Venda** com todos os serviços do cliente.
1. Escolha o [modelo de impostos](iss-taxes.md#modelos-prontos), como numa fatura de um serviço.
1. Salve. A seção **Serviços por NFS-e** mostra uma linha por nota, com o valor, a alíquota e o ISS.

A seção só aparece quando há mais de uma nota. Com uma só, a fatura funciona como em [ISS na fatura](iss.md).

## O que você pode mudar

O que é escolhido nas seções **ISS** e **IBS e CBS** da fatura vale para todos os serviços. Se um deles for exceção, abra a linha dele e mude:

| Campo                                            | Exemplo de exceção                         |
| ------------------------------------------------ | ------------------------------------------ |
| ISS Retido pelo Cliente                          | O município manda reter só um dos serviços |
| Município da Prestação                           | Um serviço foi prestado em outra cidade    |
| Tributação do ISS                                | Um serviço é exportação                    |
| Classificação Tributária e Indicador da Operação | Um serviço tem redução do IBS e da CBS     |
| Alíquota do ISS                                  | O município não tem alíquota cadastrada    |

A linha mudada mantém a escolha; as outras continuam seguindo a fatura. A suspensão do ISS vale para todos os serviços tributáveis.

## Impostos { #impostos }

O app põe o valor do ISS, do IBS e da CBS nas linhas do modelo, que passam ao tipo **Real**: cada serviço tem a sua alíquota, e uma linha do ERPNext aplica uma só à fatura inteira. Uma linha marcada como incluída no preço não é alterada.

Se um serviço não puder ser calculado, o aviso diz qual, e a linha do imposto mantém o valor digitado.

## Regras

- **O que separa as notas:** código de tributação nacional, NBS, classificação tributária e indicador da operação. No Simples Nacional, também o anexo.
- **Classificação escolhida na fatura:** vale para todos os itens e não separa as notas.
- **Soma:** a base e os valores da fatura são a soma dos valores já arredondados de cada nota. A alíquota e o município aparecem na fatura só quando são iguais em todas.
- **Outros itens:** mercadorias e itens sem código de tributação nacional ficam fora das notas e do ISS, do IBS e da CBS calculados por nota. As retenções federais seguem as [próprias regras](federal-withholdings.md).
- **Devolução:** repete as alíquotas e as escolhas de cada serviço devolvido, com o valor dos itens devolvidos, nas contas da fatura original.
- **Fatura duplicada:** mantém as escolhas da fatura, mas não as das linhas.
- **Retenções federais:** são calculadas [para a fatura inteira](federal-withholdings.md), que aceita um só tipo de retenção.

## Detalhes técnicos

Os grupos ficam em `br_services`, do DocType `BR Invoice Service`, e cada item guarda o número do seu em `br_service_number`. O agrupamento está em `brazil_compliance/validators/invoice_services.py`, e as linhas de imposto, em `brazil_compliance/validators/service_taxes.py`. Outro app lê os grupos com [`get_invoice_services`](integrations.md#servicos-por-nfs-e).
