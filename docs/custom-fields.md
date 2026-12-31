# Campos customizados

Campos que o app acrescenta aos DocTypes do ERPNext, para consulta em integrações, relatórios e importação de dados. CPF, CNPJ e CEP usam os campos nativos `tax_id` e `pincode`.

[Company](#company) · [Customer](#customer) · [Supplier](#supplier) · [Address](#address) · [Item](#item) · [Sales Invoice](#sales-invoice) · [Sales Invoice Item](#sales-invoice-item) · [Purchase Invoice](#purchase-invoice) · [Purchase Invoice Item](#purchase-invoice-item) · [Account](#account)

Valem para todos os cadastros que os têm:

- A origem e a data da consulta aparecem em qualquer registro que as tenha, de qualquer país.
- O indicador de contribuinte grava o nome da opção, e não o código fiscal; veja [Inscrição Estadual](state-registration.md#indicador-de-contribuinte).
- O e-mail para documentos fiscais é validado como endereço de e-mail.
- Os CNAEs vêm da tabela do IBGE; veja [CNAE](cnae.md).
- As seções e colunas que só organizam os formulários de Company, Customer e Supplier não estão listadas.

## Company

| Campo                                     | Tipo              | Rótulo                                              | Posição                                        |
| ----------------------------------------- | ----------------- | --------------------------------------------------- | ---------------------------------------------- |
| `br_lookup_cnpj`                          | Button            | Buscar CNPJ                                         | após `tax_id`                                  |
| `br_legal_name`                           | Data              | Razão Social                                        | início da segunda coluna                       |
| `br_trade_name`                           | Data              | Nome Fantasia                                       | após `br_legal_name`                           |
| `br_state_registration`                   | Data              | Inscrição Estadual                                  | após `br_ibge_municipality_code`               |
| `br_taxpayer_indicator`                   | Select            | Indicador de Contribuinte do ICMS                   | segunda coluna de Cadastro Fiscal              |
| `br_municipal_registration`               | Data              | Inscrição Municipal                                 | após `br_taxpayer_indicator`                   |
| `br_crt`                                  | Select            | CRT                                                 | seção Tributação                               |
| `br_tax_regime`                           | Select            | Regime Tributário                                   | após `br_crt`                                  |
| `br_ibge_municipality_code`               | Data (7)          | Código IBGE do Município                            | seção Cadastro Fiscal                          |
| `br_special_tax_regime`                   | Select            | Regime Especial de Tributação                       | segunda coluna de Tributação                   |
| `br_ibs_cbs_regular_regime`               | Check             | IBS e CBS no Regime Regular                         | após `br_special_tax_regime`; com CRT 1 ou 2   |
| `br_main_cnae`                            | Link (`BR CNAE`)  | CNAE Principal                                      | seção Atividades Econômicas                    |
| `br_provides_services`                    | Check             | Presta Serviços                                     | após `br_main_cnae`                            |
| `br_sells_goods`                          | Check             | Vende Mercadorias                                   | após `br_provides_services`                    |
| `br_manufactures`                         | Check             | Fabrica Produtos                                    | após `br_sells_goods`                          |
| `br_secondary_cnaes`                      | Table MultiSelect | CNAEs Secundários                                   | segunda coluna de Atividades                   |
| `br_main_activity`                        | Select            | Atividade Principal                                 | após `br_secondary_cnaes`; com mais de uma     |
| `br_lookup_source`                        | Data              | Origem da Consulta                                  | após `br_lookup_cnpj`; só leitura              |
| `br_lookup_date`                          | Datetime          | Data da Consulta                                    | após `br_lookup_source`; só leitura            |
| `br_iss_expense_account`                  | Link (`Account`)  | Conta de ISS sobre Serviços                         | aba Contas, seção Contas de ISS, IBS e CBS     |
| `br_iss_payable_account`                  | Link (`Account`)  | Conta de ISS a Recolher                             | após `br_iss_expense_account`                  |
| `br_cbs_payable_account`                  | Link (`Account`)  | Conta de CBS a Recolher                             | após `br_iss_payable_account`                  |
| `br_ibs_payable_account`                  | Link (`Account`)  | Conta de IBS a Recolher                             | após `br_cbs_payable_account`                  |
| `br_irrf_recoverable_account`             | Link (`Account`)  | Conta de IRRF Retido por Clientes                   | após `br_withholding_accounts_section`         |
| `br_pis_recoverable_account`              | Link (`Account`)  | Conta de PIS Retido por Clientes                    | após `br_irrf_recoverable_account`             |
| `br_cofins_recoverable_account`           | Link (`Account`)  | Conta de COFINS Retida por Clientes                 | após `br_pis_recoverable_account`              |
| `br_csll_recoverable_account`             | Link (`Account`)  | Conta de CSLL Retida por Clientes                   | após `br_cofins_recoverable_account`           |
| `br_inss_recoverable_account`             | Link (`Account`)  | Conta de INSS Retido por Clientes                   | após `br_csll_recoverable_account`             |
| `br_irrf_payable_account`                 | Link (`Account`)  | Conta de IRRF Retido de Fornecedores                | após `br_withholding_accounts_column`          |
| `br_social_contributions_payable_account` | Link (`Account`)  | Conta de PIS, COFINS e CSLL Retidos de Fornecedores | após `br_irrf_payable_account`                 |
| `br_inss_payable_account`                 | Link (`Account`)  | Conta de INSS Retido de Fornecedores                | após `br_social_contributions_payable_account` |

- Os campos aparecem só quando **País** é `Brasil` (`Brazil` na API).
- Opções de CRT: 1 - Simples Nacional; 2 - Simples Nacional - excesso de sublimite de receita bruta; 3 - Regime Normal; 4 - Simples Nacional - Microempreendedor Individual (MEI).
- Opções de regime tributário: Simples Nacional, Lucro Presumido, Lucro Real. Veja quando cada uma vale em [regime tributário](tax-regime.md).
- Opções de regime especial de tributação: Cooperativa, Estimativa, Microempresa Municipal, Notário ou Registrador, Profissional Autônomo, Sociedade de Profissionais.
- A data de início de atividade usa o campo nativo `date_of_establishment`.

## Customer

| Campo                         | Tipo              | Rótulo                            | Posição                                   |
| ----------------------------- | ----------------- | --------------------------------- | ----------------------------------------- |
| `br_lookup_cnpj`              | Button            | Buscar CNPJ                       | após `tax_id`                             |
| `br_legal_name`               | Data              | Razão Social                      | após `customer_name`                      |
| `br_trade_name`               | Data              | Nome Fantasia                     | após `br_legal_name`                      |
| `br_state_registration`       | Data              | Inscrição Estadual                | seção Cadastro Fiscal                     |
| `br_taxpayer_indicator`       | Select            | Indicador de Contribuinte do ICMS | segunda coluna de Cadastro Fiscal         |
| `br_municipal_registration`   | Data              | Inscrição Municipal               | após `br_state_registration`              |
| `br_fiscal_email`             | Data (Email)      | E-mail para Documentos Fiscais    | após `br_taxpayer_indicator`              |
| `br_main_cnae`                | Link (`BR CNAE`)  | CNAE Principal                    | seção Atividades Econômicas, recolhida    |
| `br_secondary_cnaes`          | Table MultiSelect | CNAEs Secundários                 | segunda coluna de Atividades Econômicas   |
| `br_establishment_type`       | Select            | Tipo de Estabelecimento           | seção Cartão CNPJ, recolhida              |
| `br_head_office`              | Link (`Customer`) | Matriz                            | após `br_establishment_type`              |
| `br_opening_date`             | Date              | Data de Abertura                  | após `br_head_office`                     |
| `br_registration_status`      | Select            | Situação Cadastral                | após `br_opening_date`                    |
| `br_registration_status_date` | Date              | Data da Situação Cadastral        | após `br_registration_status`             |
| `br_simples_nacional_option`  | Select            | Opção pelo Simples Nacional       | seção Tributação                          |
| `br_public_administration`    | Check             | Administração Pública             | segunda coluna de Tributação              |
| `br_lookup_source`            | Data              | Origem da Consulta                | segunda coluna de Cartão CNPJ; só leitura |
| `br_lookup_date`              | Datetime          | Data da Consulta                  | após `br_lookup_source`; só leitura       |

- O Customer não tem país próprio: seus campos não dependem do país.
- O nome fantasia não aparece quando o tipo é Pessoa Física; veja [nomes](names.md).
- Opções de opção pelo Simples Nacional: Não optante, ME/EPP, MEI. O campo não aparece quando o tipo é Pessoa Física.
- **Administração Pública** separa a receita no [relatório para o PGDAS-D](pgdas-d.md#administracao-publica).
- Os dados do cartão CNPJ aparecem só com um CNPJ em **CPF/CNPJ**; veja [cartão CNPJ](cnpj-registration.md).

## Supplier

| Campo                        | Tipo              | Rótulo                            | Posição                                   |
| ---------------------------- | ----------------- | --------------------------------- | ----------------------------------------- |
| `br_lookup_cnpj`             | Button            | Buscar CNPJ                       | após `tax_id`                             |
| `br_legal_name`              | Data              | Razão Social                      | após `supplier_name`                      |
| `br_trade_name`              | Data              | Nome Fantasia                     | após `br_legal_name`                      |
| `br_state_registration`      | Data              | Inscrição Estadual                | seção Cadastro Fiscal                     |
| `br_taxpayer_indicator`      | Select            | Indicador de Contribuinte do ICMS | segunda coluna de Cadastro Fiscal         |
| `br_municipal_registration`  | Data              | Inscrição Municipal               | após `br_state_registration`              |
| `br_fiscal_email`            | Data (Email)      | E-mail para Documentos Fiscais    | após `br_taxpayer_indicator`              |
| `br_simples_nacional_option` | Select            | Opção pelo Simples Nacional       | seção Tributação                          |
| `br_main_cnae`               | Link (`BR CNAE`)  | CNAE Principal                    | seção Atividades Econômicas, recolhida    |
| `br_secondary_cnaes`         | Table MultiSelect | CNAEs Secundários                 | segunda coluna de Atividades Econômicas   |
| `br_lookup_source`           | Data              | Origem da Consulta                | seção Cartão CNPJ, recolhida; só leitura  |
| `br_lookup_date`             | Datetime          | Data da Consulta                  | segunda coluna de Cartão CNPJ; só leitura |

- Os campos aparecem só quando **País** é `Brasil` (`Brazil` na API).
- O nome fantasia não aparece quando o tipo é Pessoa Física; veja [nomes](names.md).
- Opções de opção pelo Simples Nacional: Não optante, ME/EPP, MEI.

## Address

| Campo                       | Tipo     | Rótulo                   | Posição                             |
| --------------------------- | -------- | ------------------------ | ----------------------------------- |
| `br_address_number`         | Data     | Número                   | após `address_line1`                |
| `br_neighborhood`           | Data     | Bairro                   | após `br_address_number`            |
| `br_ibge_municipality_code` | Data (7) | Código IBGE do Município | após `city`                         |
| `br_lookup_source`          | Data     | Origem da Consulta       | após `pincode`; só leitura          |
| `br_lookup_date`            | Datetime | Data da Consulta         | após `br_lookup_source`; só leitura |

- Os campos aparecem só quando **País** é `Brasil` (`Brazil` na API).
- UF, CEP e código IBGE são validados; veja [regras de endereço](address-rules.md#quando-valida).

## Item

| Campo                     | Tipo                            | Rótulo                                   | Posição                             |
| ------------------------- | ------------------------------- | ---------------------------------------- | ----------------------------------- |
| `br_section`              | Section Break                   | Brasil                                   | aba Imposto, após `taxes`           |
| `br_national_service`     | Link (`BR National Service`)    | Código de Tributação Nacional            | após `br_section`                   |
| `br_simples_annex`        | Select                          | Anexo do Simples Nacional                | após `br_national_service`          |
| `br_service_code`         | Data                            | Código de Serviço (LC 116)               | após `br_simples_annex`; só leitura |
| `br_nbs`                  | Link (`BR NBS`)                 | NBS                                      | após `br_service_code`              |
| `br_municipal_tax_code`   | Data                            | Código de Tributação Municipal           | após `br_nbs`                       |
| `br_taxation_column`      | Column Break                    |                                          | após `br_municipal_tax_code`        |
| `br_tax_classification`   | Link (`BR Tax Classification`)  | Classificação Tributária do IBS e da CBS | após `br_taxation_column`           |
| `br_operation_indicator`  | Link (`BR Operation Indicator`) | Indicador da Operação                    | após `br_tax_classification`        |
| `br_withholding_type`     | Select                          | Tipo de Retenção Federal                 | após `br_operation_indicator`       |
| `br_has_inss_withholding` | Check                           | Retenção de INSS                         | após `br_withholding_type`          |

Os campos aparecem só quando **Manter estoque** está desmarcado; veja [serviços](services.md).

## Sales Invoice

| Campo                             | Tipo                            | Rótulo                                   | Posição                                            |
| --------------------------------- | ------------------------------- | ---------------------------------------- | -------------------------------------------------- |
| `br_services_section`             | Section Break                   | Serviços por NFS-e                       | após `total_taxes_and_charges`                     |
| `br_services`                     | Table (`BR Invoice Service`)    | Notas da Fatura                          | após `br_services_section`                         |
| `br_iss_section`                  | Section Break                   | ISS                                      | após `br_services`                                 |
| `br_iss_taxation`                 | Select                          | Tributação do ISS                        | após `br_iss_section`                              |
| `br_service_municipality`         | Link (`BR Municipality`)        | Município da Prestação                   | após `br_iss_taxation`                             |
| `br_default_service_municipality` | Link (`BR Municipality`)        | Município Padrão da Prestação            | após `br_service_municipality`; oculto             |
| `br_iss_municipality`             | Link (`BR Municipality`)        | ISS Devido em                            | após `br_default_service_municipality`; só leitura |
| `br_iss_suspension`               | Select                          | ISS Suspenso por                         | após `br_iss_municipality`                         |
| `br_iss_suspension_process`       | Data (30)                       | Número do Processo de Suspensão          | após `br_iss_suspension`                           |
| `br_iss_column`                   | Column Break                    | —                                        | após `br_iss_suspension_process`                   |
| `br_iss_withheld`                 | Check                           | ISS Retido pelo Cliente                  | após `br_iss_column`                               |
| `br_iss_rate`                     | Percent                         | Alíquota do ISS                          | após `br_iss_withheld`                             |
| `br_iss_rate_from_table`          | Check                           | Alíquota do ISS Vem da Tabela            | após `br_iss_rate`; oculto                         |
| `br_iss_base`                     | Currency                        | Base do ISS                              | após `br_iss_rate_from_table`; só leitura          |
| `br_iss_amount`                   | Currency                        | Valor do ISS                             | após `br_iss_base`; só leitura                     |
| `br_ibs_cbs_section`              | Section Break                   | IBS e CBS                                | após `br_iss_amount`                               |
| `br_tax_classification`           | Link (`BR Tax Classification`)  | Classificação Tributária do IBS e da CBS | após `br_ibs_cbs_section`                          |
| `br_default_tax_classification`   | Link (`BR Tax Classification`)  | Classificação Tributária Padrão          | após `br_tax_classification`; oculto               |
| `br_ibs_cbs_cst`                  | Data (3)                        | CST do IBS e da CBS                      | após `br_default_tax_classification`; só leitura   |
| `br_operation_indicator`          | Link (`BR Operation Indicator`) | Indicador da Operação                    | após `br_ibs_cbs_cst`                              |
| `br_default_operation_indicator`  | Link (`BR Operation Indicator`) | Indicador da Operação Padrão             | após `br_operation_indicator`; oculto              |
| `br_ibs_cbs_charged`              | Check                           | IBS e CBS São Cobrados                   | após `br_default_operation_indicator`; só leitura  |
| `br_ibs_cbs_column`               | Column Break                    | —                                        | após `br_ibs_cbs_charged`                          |
| `br_ibs_cbs_base`                 | Currency                        | Base do IBS e da CBS                     | após `br_ibs_cbs_column`; só leitura               |
| `br_cbs_rate`                     | Percent                         | Alíquota da CBS                          | após `br_ibs_cbs_base`; só leitura                 |
| `br_cbs_amount`                   | Currency                        | Valor da CBS                             | após `br_cbs_rate`; só leitura                     |
| `br_ibs_state_rate`               | Percent                         | Alíquota Estadual do IBS                 | após `br_cbs_amount`; só leitura                   |
| `br_ibs_state_amount`             | Currency                        | Valor do IBS Estadual                    | após `br_ibs_state_rate`; só leitura               |
| `br_ibs_municipal_rate`           | Percent                         | Alíquota Municipal do IBS                | após `br_ibs_state_amount`; só leitura             |
| `br_ibs_municipal_amount`         | Currency                        | Valor do IBS Municipal                   | após `br_ibs_municipal_rate`; só leitura           |
| `br_simples_revenue`              | Currency                        | Receita Bruta do Simples Nacional        | após `br_ibs_municipal_amount`; só leitura         |
| `br_simples_cbs_rate`             | Percent                         | Alíquota da CBS no Simples Nacional      | após `br_simples_revenue`; só leitura              |
| `br_simples_cbs_amount`           | Currency                        | Valor da CBS no Simples Nacional         | após `br_simples_cbs_rate`; só leitura             |
| `br_simples_ibs_rate`             | Percent                         | Alíquota do IBS no Simples Nacional      | após `br_simples_cbs_amount`; só leitura           |
| `br_simples_ibs_amount`           | Currency                        | Valor do IBS no Simples Nacional         | após `br_simples_ibs_rate`; só leitura             |
| `br_iss_withheld`                 | Check                           | ISS Retido pelo Cliente                  | após `br_iss_column`                               |
| `br_withholdings_section`         | Section Break                   | Retenções Federais                       | após `br_simples_ibs_amount`                       |
| `br_irrf_waived`                  | Check                           | Não Reter IRRF                           | após `br_withholdings_section`                     |
| `br_social_contributions_waived`  | Check                           | Não Reter PIS, COFINS e CSLL             | após `br_irrf_waived`                              |
| `br_inss_waived`                  | Check                           | Não Reter INSS                           | após `br_social_contributions_waived`              |
| `br_inss_deductions`              | Currency                        | Deduções da Base do INSS                 | após `br_inss_waived`                              |
| `br_withholding_base`             | Currency                        | Base do IRRF, PIS, COFINS e CSLL         | após `br_inss_deductions`; só leitura              |
| `br_inss_base`                    | Currency                        | Base do INSS                             | após `br_withholding_base`; só leitura             |
| `br_withholdings_column`          | Column Break                    | —                                        | após `br_inss_base`                                |
| `br_irrf_withheld_rate`           | Percent                         | Alíquota do IRRF Retido                  | após `br_withholdings_column`; só leitura          |
| `br_irrf_withheld_amount`         | Currency                        | IRRF Retido                              | após `br_irrf_withheld_rate`; só leitura           |
| `br_pis_withheld_rate`            | Percent                         | Alíquota do PIS Retido                   | após `br_irrf_withheld_amount`; só leitura         |
| `br_pis_withheld_amount`          | Currency                        | PIS Retido                               | após `br_pis_withheld_rate`; só leitura            |
| `br_cofins_withheld_rate`         | Percent                         | Alíquota da COFINS Retida                | após `br_pis_withheld_amount`; só leitura          |
| `br_cofins_withheld_amount`       | Currency                        | COFINS Retida                            | após `br_cofins_withheld_rate`; só leitura         |
| `br_csll_withheld_rate`           | Percent                         | Alíquota da CSLL Retida                  | após `br_cofins_withheld_amount`; só leitura       |
| `br_csll_withheld_amount`         | Currency                        | CSLL Retida                              | após `br_csll_withheld_rate`; só leitura           |
| `br_inss_withheld_rate`           | Percent                         | Alíquota do INSS Retido                  | após `br_csll_withheld_amount`; só leitura         |
| `br_inss_withheld_amount`         | Currency                        | INSS Retido                              | após `br_inss_withheld_rate`; só leitura           |
| `br_added_taxes_template`         | Data                            | Modelo de Impostos Incluído pelo App     | após `br_inss_withheld_amount`; oculto             |

A seção Serviços por NFS-e aparece quando a fatura tem mais de uma nota; as linhas têm os campos das seções ISS e IBS e CBS, sem o prefixo `br_`. `br_iss_suspension`, `br_iss_suspension_process` e `br_ibs_cbs_charged` existem só na fatura e valem para todas as notas. Veja [fatura com vários serviços](invoice-services.md). As seções ISS e IBS e CBS aparecem só quando um item tem código de tributação nacional; veja [ISS na fatura](iss.md#na-fatura-de-venda) e [IBS e CBS na fatura](ibs-cbs.md). A seção Retenções Federais aparece quando um item tem o tipo de retenção ou a retenção de INSS; veja [retenções federais](federal-withholdings.md).

## Sales Invoice Item

| Campo                     | Tipo                            | Rótulo                                   | Posição                                                                  |
| ------------------------- | ------------------------------- | ---------------------------------------- | ------------------------------------------------------------------------ |
| `br_national_service`     | Link (`BR National Service`)    | Código de Tributação Nacional            | após `item_tax_template`; vem do Item; só leitura                        |
| `br_nbs`                  | Link (`BR NBS`)                 | NBS                                      | após `br_national_service`; vem do Item; só leitura                      |
| `br_simples_annex`        | Data                            | Anexo do Simples Nacional                | após `br_nbs`; vem do Item; oculto                                       |
| `br_tax_classification`   | Link (`BR Tax Classification`)  | Classificação Tributária do IBS e da CBS | após `br_simples_annex`; vem do Item; só leitura                         |
| `br_operation_indicator`  | Link (`BR Operation Indicator`) | Indicador da Operação                    | após `br_tax_classification`; vem do Item; só leitura                    |
| `br_withholding_type`     | Data                            | Tipo de Retenção Federal                 | após `br_operation_indicator`; vem do Item; só leitura                   |
| `br_has_inss_withholding` | Check                           | Retenção de INSS                         | após `br_withholding_type`; vem do Item; só leitura                      |
| `br_service_number`       | Int                             | Número do Serviço na Fatura              | após `br_has_inss_withholding`; número da linha em `br_services`; oculto |

## Sales Taxes and Charges

| Campo                  | Tipo       | Rótulo                        | Posição                                                                                                        |
| ---------------------- | ---------- | ----------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `br_company_accounts`  | Small Text | Contas de Impostos da Empresa | após `account_head`; campos da Company cujo imposto está na linha, em faturas com várias NFS-e; oculto         |
| `br_calculated_amount` | Float      | Valor Calculado               | após `br_company_accounts`; valor do ISS que o app pôs na linha, em faturas com serviços e mercadorias; oculto |

## Purchase Invoice

A seção Retenções Federais tem os mesmos campos da [Sales Invoice](#sales-invoice), de `br_withholdings_section` a `br_inss_withheld_amount`, após `total_taxes_and_charges`.

## Purchase Taxes and Charges

| Campo                  | Tipo  | Rótulo          | Posição                                                                                                           |
| ---------------------- | ----- | --------------- | ----------------------------------------------------------------------------------------------------------------- |
| `br_calculated_rate`   | Float | Taxa Calculada  | após `account_head`; taxa do ISS retido que gerou o valor da linha, em compras com serviços e mercadorias; oculto |
| `br_calculated_amount` | Float | Valor Calculado | após `br_calculated_rate`; valor que o app pôs na linha; oculto                                                   |

## Purchase Invoice Item

| Campo                     | Tipo                         | Rótulo                        | Posição                                                 |
| ------------------------- | ---------------------------- | ----------------------------- | ------------------------------------------------------- |
| `br_simples_annex`        | Data                         | Anexo do Simples Nacional     | após `item_tax_template`; vem do Item; só leitura       |
| `br_withholding_type`     | Data                         | Tipo de Retenção Federal      | após `br_simples_annex`; vem do Item; só leitura        |
| `br_has_inss_withholding` | Check                        | Retenção de INSS              | após `br_withholding_type`; vem do Item; só leitura     |
| `br_national_service`     | Link (`BR National Service`) | Código de Tributação Nacional | após `br_has_inss_withholding`; vem do Item; só leitura |

## Account

| Campo           | Tipo | Rótulo                   | Posição                       |
| --------------- | ---- | ------------------------ | ----------------------------- |
| `br_chart_code` | Data | Código Original no Plano | após `account_number`; oculto |

Identifica a conta no [plano de contas](chart-of-accounts.md) do app, mesmo que o número e o nome mudem.

## Alterações pela interface

| Onde a alteração é feita                  | Efeito                                                                                                                                                                                          |
| ----------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Personalizar Formulário                   | Grava um Property Setter, que prevalece sobre o Custom Field. O `bench migrate` não o reverte.                                                                                                  |
| Registro Custom Field (formulário ou API) | Atributos declarados no manifesto (rótulo, tipo, opções, posição, condição de exibição, ...) voltam ao valor do manifesto no próximo `bench migrate`. Atributos não declarados são preservados. |

Para ajustar um campo num site, como torná-lo obrigatório, use **Personalizar Formulário**. Para mudar o campo em todos os sites, altere o manifesto.

## Origem dos campos

Os campos são declarados nos manifestos em `brazil_compliance/manifests/`, que também criam o [modelo de endereço](address-rules.md#modelo-de-endereco) `Brazil`. A instalação e todo `bench migrate` os aplicam com a política `managed`; veja [provisionamento](provisioning.md).
