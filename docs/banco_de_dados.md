# Base de Dados e Modelagem

Os scripts DDL da base de dados encontram-se no arquivo `modelagem_fipe.sql` na raiz do projeto. O modelo segue um escopo tipicamente normalizado, compondo 4 tabelas e 1 view principal no schema `fenix`.

## Diagrama do Banco de Dados

\`\`\`mermaid
erDiagram
    tb_fipe_tipo_veiculo ||--o{ tb_fipe : "Possui"
    tb_fipe_combustivel ||--o{ tb_fipe : "Usa"
    tb_fipe ||--o{ tb_fipe_historico : "Contém histórico"

    tb_fipe {
        int cd_fipe PK
        varchar sg_fipe_combustivel PK, FK
        varchar nm_fipe_marca
        varchar nm_fipe_modelo
        int cd_fipe_tipo_veiculo FK
        timestamp dt_criacao
        timestamp dt_atualizacao
    }

    tb_fipe_historico {
        int cd_fipe PK, FK
        varchar sg_fipe_combustivel PK, FK
        int nr_fipe_ano_fabricacao PK
        int nr_fipe_mes_referencia PK
        int nr_fipe_ano_referencia PK
        numeric nr_fipe_preco
        timestamp dt_fipe_carga
    }

    tb_fipe_combustivel {
        varchar sg_fipe_combustivel PK
        varchar nm_fipe_combustivel
        varchar ds_fipe_combustivel
        timestamp dt_criacao
    }

    tb_fipe_tipo_veiculo {
        int cd_fipe_tipo_veiculo PK
        varchar nm_fipe_tipo_veiculo
        varchar ds_fipe_tipo_veiculo
        timestamp dt_criacao
    }
\`\`\`

## View de Consulta

O sistema disponibiliza a view `fenix.vw_fipe_completo` para consultas diárias integradas.

\`\`\`sql
-- Consultar o valor mais recente de um modelo por FIPE (Exemplo: 10014)
SELECT * FROM fenix.vw_fipe_completo
WHERE cd_fipe = 10014
ORDER BY nr_fipe_ano_referencia DESC, nr_fipe_mes_referencia DESC
LIMIT 1;
\`\`\`

## Regras de Banco Relevantes

1.  **Chave Composta na tb_fipe**: A chave primária é composta por `cd_fipe` e `sg_fipe_combustivel`. Um mesmo modelo (fipeid) pode ter um preço para Álcool e outro para Gasolina de anos diferentes, por isso eles são cadastrados em registros diferentes.
2.  **Ano "0KM"**: O "Ano de Fabricação" na FIPE que vier cadastrado como 0KM (ou Zero KM) será inserido como o número inteiro `0` em `nr_fipe_ano_fabricacao`.
3.  **Atualização de Data**: O campo `dt_atualizacao` na tabela mestre se propaga de forma automática no Postgres mediante triggers atreladas à procedure `fenix.fn_fipe_atualizar_timestamp()`.
