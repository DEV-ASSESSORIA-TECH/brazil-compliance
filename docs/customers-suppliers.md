# Clientes e fornecedores

Com o CNPJ, o app busca e preenche o cadastro. Você confere, salva e confirma o endereço.

## Criar

1. Clique em **Adicionar Cliente** ou **Adicionar Fornecedor** e digite o **CPF/CNPJ**.
1. Para uma empresa, clique em **Buscar CNPJ**. Só os campos vazios são preenchidos.
1. Ajuste o nome, complete o que faltar e salve.
1. Confira o [endereço](address.md) encontrado, informe o número, se faltar, e salve.

![Diálogo Novo Cliente preenchido pela busca do CNPJ](assets/screenshots/customer-creation.png){ .br-shot width="575" }

Para uma pessoa física, escolha o tipo **Pessoa Física**: o diálogo pede só CPF, nome, e-mail e telefone.

<div class="admonition warning" markdown>
<p class="admonition-title">Não pule o endereço</p>

O país e a UF do endereço decidem se o CPF ou CNPJ e a Inscrição Estadual do cliente são validados. **Cancelar** mantém o cadastro, mas o app avisa o que ficou sem validação.

</div>

## Completar os dados fiscais

Os endereços e contatos ficam na aba **Endereço e Contato**. Para o resto, abra o cadastro na aba **Detalhes**. Ela tem o CPF ou CNPJ com **Buscar CNPJ** ao lado, os nomes, a moeda, a lista de preço e os dados fiscais. **Atividades Econômicas** e **Cartão CNPJ** vêm recolhidas.

![Dados de um cliente na aba Detalhes](assets/screenshots/customer-tax-data.png){ .br-shot width="700" }

- **Cliente que é órgão público:** marque [Administração Pública](pgdas-d.md#administracao-publica).
- **Cliente que é filial:** o app procura a matriz entre os clientes; veja [cartão CNPJ](cnpj-registration.md).
- **Simples Nacional:** confira a opção do cliente e do fornecedor. Ela também está no diálogo de criação. Se a busca não a preencher, preencha à mão: vazia, vale como não optante. Ela decide as [retenções federais](federal-withholdings.md#quem-retem).

## O que você precisa saber

- Nos documentos, busque o cliente ou o fornecedor pelo nome, pela Razão Social ou pelo CPF ou CNPJ, com ou sem pontuação e inteiro ou só o começo. As listas têm o filtro **CPF/CNPJ**, que aceita o mesmo; nele, o começo sem pontuação só acha CNPJ.
- No `Ctrl+K`, digite o CPF, o CNPJ ou ao menos oito caracteres do começo: o cadastro aparece no alto das sugestões. **Pesquisar** é a busca por palavras do Frappe, que não serve para CNPJ. Um site que já tinha personalizado os campos de busca ou o filtro mantém os seus.
- Um CPF ou CNPJ repetido é aceito, com um aviso e o link para o outro cadastro. O app compara clientes com clientes e fornecedores com fornecedores, só entre os que você pode ver: a falta do aviso não garante que ele seja único.
- Um CPF num cadastro que não é **Pessoa Física**, ou um CNPJ em um que é, gera um aviso se o país é Brasil ou está vazio. Quem tem CPF não retém impostos federais.
- A moeda de faturamento de um cadastro novo do Brasil vem como `BRL`. A lista de preço fica vazia e segue a padrão.
- A equipe de vendas e os pontos de fidelidade ficam em **Mais Informações**, e os usuários do portal, em **Configurações**.
- O e-mail do CNPJ não é preenchido na criação: costuma ser o do contador.
- A busca também grava os CNAEs e, no cliente, os dados do cartão CNPJ, que não aparecem no diálogo.
- A situação cadastral só aparece no diálogo quando o CNPJ não está ativo. Ela informa e não bloqueia vendas.
- O telefone cria o contato principal. O e-mail também, para pessoa física ou de outro país.
- Um cliente criado a partir de um pedido ou de uma fatura volta para o documento com o endereço preenchido.

Regras de cada dado: [nomes](names.md) · [CPF e CNPJ](tax-id.md) · [Inscrição Estadual](state-registration.md) · [cartão CNPJ](cnpj-registration.md) · [CNAE](cnae.md) · [telefones](phone.md)

## Detalhes técnicos

A ordem dos campos vem dos [manifestos](provisioning.md). Um site que a mudou em **Personalizar Formulário** mantém a sua. A moeda é preenchida em `brazil_compliance/validators/party.py`; sem o endereço do cliente, vale o país informado no diálogo de criação. Sem ele, ou sem o país do fornecedor, vale o do site.

Os campos da [retenção de impostos do ERPNext](federal-withholdings.md#retencao-do-erpnext) só aparecem se estiverem preenchidos.

Campos que o site tornou obrigatórios ou incluiu no cadastro rápido aparecem no fim do diálogo. Código em `brazil_compliance/public/js/party_quick_entry.js`.
