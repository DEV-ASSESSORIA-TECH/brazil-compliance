# Classificação do IBS e da CBS

As tabelas oficiais que classificam uma operação para o IBS e a CBS (Lei Complementar 214/2025). Ficam no menu **BR**, em **Cadastros**. O Item e a fatura de venda as usam; veja [IBS e CBS na fatura](ibs-cbs.md).

## Tabelas

| Tabela                   | Conteúdo                                                                                 | Registros |
| ------------------------ | ---------------------------------------------------------------------------------------- | --------- |
| `BR Tax Classification`  | Código de classificação tributária (cClassTrib), com o CST e a redução das alíquotas     | 173       |
| `BR Operation Indicator` | Indicador da operação (cIndOp), que define o local do fornecimento e onde o IBS é devido | 40        |

As tabelas são somente leitura na interface. A instalação e todo `bench migrate` as igualam aos arquivos em `brazil_compliance/data/`. O app não consulta os portais em runtime.

## Classificação tributária

Os três primeiros dígitos do código são o CST. São 18 CSTs; os 73 códigos marcados com **Usado na NFS-e** servem para serviços.

| Código   | CST | Situação                                    | Redução do IBS | Redução da CBS |
| -------- | --- | ------------------------------------------- | -------------- | -------------- |
| `000001` | 000 | Tributação integral                         | 0%             | 0%             |
| `200052` | 200 | Serviços de profissões intelectuais         | 30%            | 30%            |
| `200029` | 200 | Serviços de saúde humana (Anexo III da lei) | 60%            | 60%            |
| `200025` | 200 | Educação relacionada ao Prouni              | 60%            | 100%           |

- **Redução:** é aplicada sobre a alíquota, não sobre o valor. As alíquotas não estão na tabela.
- **Exige Valores de IBS e CBS:** o documento fiscal traz a base, as alíquotas e os valores.
- **Exige Dados da Tributação Regular:** o documento informa também como a operação seria tributada sem o benefício.
- **Receita no Simples Nacional:** diz se a operação conta como receita bruta e se tem IBS e CBS dentro do DAS.
- **Vigência:** um código com **Válido Até** não serve para operações depois dessa data.
- **Legislação:** o link abre o artigo da lei.

A escolha do código depende da operação e é decisão do contador.

## Indicador da operação

| Código   | Operação                                      | IBS devido em, na NFS-e           |
| -------- | --------------------------------------------- | --------------------------------- |
| `100301` | Demais serviços, em operações onerosas        | Endereço do tomador ou adquirente |
| `020201` | Serviço prestado fisicamente sobre bem imóvel | Localidade do imóvel              |
| `050101` | Serviço sobre bem móvel, no estabelecimento   | Estabelecimento do prestador      |

As marcações de documento fiscal são as da planilha oficial, que deixa alguns indicadores sem nenhuma.

## Fontes

| Dado                     | Fonte                                                                                                                         | Versão     |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------- | ---------- |
| Classificação tributária | [Portal da Conformidade Fácil](https://dfe-portal.svrs.rs.gov.br/CFF/ClassificacaoTributaria), da SVRS                        | 30/10/2026 |
| Indicador da operação    | Anexo VII, na seção RTC da [documentação técnica da NFS-e](https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica/rtc) | 1.03.00    |

A versão da classificação é a data da publicação mais recente entre os códigos.

## Atualizar as tabelas

1. No Portal da Conformidade Fácil, exporte a tabela em JSON; na página da NFS-e, baixe o Anexo VII.
1. Gere `tax_classifications.json` e `operation_indicators.json` com os mesmos campos, atualizando `snapshot_version` e `reference_date`.
1. Atualize as contagens nos testes e nesta página.
1. Siga o [procedimento de atualização](provisioning.md#atualizar-o-app-e-as-tabelas).

## Detalhes técnicos

Código em `brazil_compliance/tables/tax_classification.py`.
