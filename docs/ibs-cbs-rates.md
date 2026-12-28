# Alíquotas do IBS e da CBS

As alíquotas padrão do IBS e da CBS por período, e se os tributos são cobrados ou só destacados como teste. Ficam no menu **BR**, em **Cadastros**. A [fatura de venda](ibs-cbs.md) as usa.

## Tabela

| Período                 | CBS   | IBS estadual | IBS municipal | Cobrança | Destaque no Simples Nacional |
| ----------------------- | ----- | ------------ | ------------- | -------- | ---------------------------- |
| 01/01/2026 a 31/12/2026 | 0,9%  | 0,1%         | 0%            | Não      | Não obrigatório              |
| 01/01/2027 a 28/02/2027 | 10,4% | 0,05%        | 0,05%         | Não      | Não obrigatório              |
| 01/03/2027 a 31/12/2027 | 10,4% | 0,05%        | 0,05%         | Sim      | Obrigatório                  |

- **Sem cobrança:** o documento destaca os tributos como teste, sem recolhimento. Em 2026, a dispensa vale para quem cumpre as obrigações acessórias.
- **Início da cobrança:** 01/03/2027, por acordo homologado no STF e sujeito a referendo do Plenário.
- **CBS de 2027:** é a alíquota de referência de 10,5%, menos 0,1 ponto percentual (LC 214/2025, art. 347).
- **Depois de 2027:** não há período na tabela, porque o Senado fixa a alíquota de referência da CBS a cada ano.
- **Simples Nacional:** a coluna trata das empresas que não optaram pelo regime regular do IBS e da CBS. As que optaram seguem o regime normal.
- **Redução:** as alíquotas são as padrão. A redução de cada operação está na [classificação tributária](tax-classification.md#classificacao-tributaria), e as operações de alíquota fixa ou uniforme têm alíquotas próprias, fora da tabela.

A obrigação de emitir cada documento fiscal com o destaque segue o [cronograma da Receita Federal](https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/acoes-e-programas/reforma-tributaria-do-consumo/orientacoes-da-reforma-tributaria/cronograma) e não está na tabela.

## Fontes

- [Lei Complementar 214/2025](https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm), arts. 343 a 349
- [Resolução do Senado 61/2026](https://www2.camara.leg.br/legin/fed/ressen/2026/resolucao-61-10-dezembro-2026-800467-publicacaooriginal-182479-pl.html), alíquota de referência da CBS de 2027
- [Comunicado da Receita Federal e do CGIBS](https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2026/dezembro/comunicado-conjunto-receita-federal-do-brasil-2013-rfb-e-comite-gestor-do-ibs-2013-cgibs), alíquotas do destaque e início da cobrança

## Atualizar a tabela

1. Altere os períodos em `brazil_compliance/data/ibs_cbs_rates.json`, sem intervalo nem sobreposição entre eles, com `snapshot_version` e `reference_date`.
1. Atualize os testes e esta página.
1. Siga o [procedimento de atualização](provisioning.md#atualizar-o-app-e-as-tabelas).

Se só a data da cobrança mudar, basta alterar o fim de um período e o início do seguinte.

## Detalhes técnicos

Código em `brazil_compliance/tables/ibs_cbs_rates.py`. O cálculo lê o arquivo do app, e `BR IBS CBS Rate` o mostra na interface. Outros apps usam [`get_ibs_cbs_rates`](integrations.md#aliquotas-do-ibs-e-da-cbs).
