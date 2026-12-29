# Empresa

Uma empresa com **País** `Brasil` tem um formulário mais curto e já nasce com moeda, plano de contas, impostos e feriados brasileiros.

## Primeira empresa { #primeira-empresa }

O assistente de configuração do ERPNext cria a primeira empresa. Com o país `Brasil`, ele tem duas etapas a mais, antes da etapa da empresa:

1. **Sua empresa no Brasil:** digite o CNPJ e clique em **Buscar CNPJ**. Complete o **CRT**, a **Inscrição Municipal** e o que a busca não trouxe, e confira [o que a empresa faz](chart-of-accounts.md#atividades). A busca preenche também o telefone e o e-mail do cadastro: confira-os, porque costumam ser do contador.
1. **Endereço da empresa:** confira o endereço do CNPJ ou busque pelo CEP. Ele vira o [endereço principal](address.md).

O nome e a abreviação da etapa seguinte já vêm preenchidos. Só a atividade da empresa é obrigatória: os outros dados das duas etapas podem ser cadastrados depois, na empresa, com duas exceções:

- com o CRT `3 - Regime Normal`, informe também o **Regime Tributário**;
- com a **Inscrição Estadual** preenchida, informe o endereço, que a valida, ou apague a inscrição.

Na etapa seguinte, mantenha o **Plano de Contas** já escolhido.

## Criar outra empresa

### 1. Busque os dados pelo CNPJ

Digite o **CPF/CNPJ** e clique em **Buscar CNPJ**. Confira o que foi encontrado, desmarque o que não quiser e clique em **Aplicar Selecionados**.

![Dados encontrados para um CNPJ, com a seleção do que aplicar](assets/screenshots/company-cnpj-lookup.png){ .br-shot width="700" }

### 2. Complete e salve { #o-que-aparece-em-cada-momento }

Ajuste o nome e a abreviação. Marque as [atividades](chart-of-accounts.md#atividades), ou deixe o app escolhê-las: pelos CNAEs, com o plano do app, ou iguais às da outra empresa, quando a nova copia o plano dela. Com outro plano, ele não escolhe nenhuma. Complete o que a busca não traz: o **CRT**, a **Inscrição Municipal** e, se vazios, a **Data de Fundação** e o **Indicador de Contribuinte do ICMS**.

![Formulário de criação da empresa preenchido](assets/screenshots/company-creation.png){ .br-shot width="700" }

Salve e confirme o [endereço](address.md).

O **CRT** e a **Data de Fundação** decidem os cálculos do Simples Nacional: confirme os dois com o contador. Veja [regime tributário](tax-regime.md).

## O que o app preenche { #o-que-o-app-preenche }

Só na criação, e sem trocar a moeda, o plano de contas ou a lista de feriados que você escolher:

| Dado                | Valor                                                                            |
| ------------------- | -------------------------------------------------------------------------------- |
| Moeda               | `BRL`                                                                            |
| Plano de contas     | [`Brasil - Plano de Contas`](chart-of-accounts.md), conforme as atividades       |
| Contas padrão       | [Contas do plano brasileiro](company-defaults.md#contas-padrao)                  |
| Contas de tributos  | [Simples Nacional, IBS, CBS e retenções](company-defaults.md#contas-de-tributos) |
| Modelos de impostos | [ISS, IBS, CBS e retenções](iss-taxes.md#modelos-prontos)                        |
| Lista de feriados   | [Feriados nacionais](company-defaults.md#feriados-nacionais) de cinco anos       |

As contas padrão e os modelos de impostos dependem do plano brasileiro. Com [outro plano](company-defaults.md), confira as contas e crie os modelos que faltarem.

Confirme as contas com a contabilidade antes dos primeiros lançamentos. Elas ficam na aba **Contas**, que aparece depois de salvar, e o app não as altera de novo.

Na aba **Contas**, as seções **Câmbio**, **Contabilidade Diferida**, **Adiantamentos** e **Padrões do Ativo Imobilizado** ficam recolhidas enquanto não são usadas.

## Empresa que já existia { #empresas-ja-cadastradas }

O app não troca as contas nem cria os modelos de impostos. Confira as [contas padrão](company-defaults.md#empresas-ja-cadastradas) e os [impostos padrão](iss-taxes.md#empresas-ja-cadastradas).

## Detalhes técnicos

- Domínio, Detalhes de registro, Descrição da Empresa, Data de Constituição e Fax ficam ocultos enquanto estão vazios. **Moeda de relatório** aparece só quando difere da moeda padrão.
- A ordem e a visibilidade dos campos nativos podem ser mudadas em **Personalizar Formulário**: o app mantém a mudança do site.
- As etapas do assistente ficam em `brazil_compliance/public/js/setup_wizard.js` e `brazil_compliance/setup/wizard.py`. Cada etapa é validada no servidor antes de avançar, e os dados são gravados depois que o ERPNext cria a empresa.
- Código em `brazil_compliance/setup/company.py` e `brazil_compliance/public/js/company.js`.
