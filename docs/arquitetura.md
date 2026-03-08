# Arquitetura do FIPE Data Loader

A arquitetura do projeto foi desenhada para processamento rápido (ETL) suportando validações extensivas antes da inserção, tudo encapsulado para possível conteinerização em microsserviço ou FaaS (ex: AWS Lambda).

## Fluxo de Processamento

O pipeline principal segue o formato:

1.  **Leitura do Arquivo**: `pandas` carrega o arquivo `.xlsx` mapeando as colunas originais (`FipeId`, `Combustivel`, etc) para o padrão `snake_case`.
2.  **Preparação e Limpeza**:
    *   Remoção de hífens no `fipeid`.
    *   Mapeamento de strings longas do combustível para as respectivas siglas.
    *   Tratamento de carros 0Km na coluna ano.
3.  **Validação de Regras e Integridade**: Verifica ausência de nulos e se todos os valores estão de acordo com o padrão esperado na base. Além de testar compatibilidade de integridade referencial antes do commit.
4.  **Database Manager (UPSERT)**: Cria conectividade com o PostgreSQL utilizando `psycopg2`. Faz o *upsert* atômico primeiramente na tabela mestre (`tb_fipe`) e depois no detalhe/histórico mensal (`tb_fipe_historico`).
5.  **Notificação**: Chama módulo do Resend para envio de e-mails de sumário.

## Diagrama da Arquitetura FaaS

\`\`\`mermaid
flowchart TD
    File[(Arquivo .xlsx)] --> FipeLoader
    
    subgraph Engine Python
    FipeLoader --> PandasReader
    PandasReader --> Validator
    Validator --> Transformer
    Transformer --> DBManager
    end
    
    DBManager --> PostgreSQL[(PostgreSQL fenix)]
    FipeLoader --> EmailNotifier
    EmailNotifier --> Email(E-mail Resend)
\`\`\`

## Tratamento de Duplicidade

Como a chave primária da tabela mestre é (`cd_fipe`, `sg_fipe_combustivel`), antes da transação de gravação (`_upsert_fipe`), o script retira duplicidades de linhas pelo subset dessa chave, impedindo que flutuações discretas em nomes de marca ou modelo do mesmo veículo e combustível colidam e provoquem erros de `ON CONFLICT DO UPDATE command cannot affect row a second time` na mesma bateria (lote).
