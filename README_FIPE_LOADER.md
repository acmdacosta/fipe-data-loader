# FIPE Data Loader

API Python para carga de dados da tabela FIPE a partir de arquivos Excel, com validações completas, tratamento de erros e notificações por e-mail.

## Funcionalidades

- ✅ Validação completa dos dados de entrada
- ✅ Carga incremental com UPSERT (atualiza se existir, insere se não)
- ✅ Processamento em batches para grandes volumes
- ✅ Tratamento de erros e logging detalhado
- ✅ Notificação por e-mail (Resend) ao finalizar
- ✅ Pronto para AWS Lambda
- ✅ Modo dry-run para testes

## Estrutura do Projeto

```
fipe-loader/
├── fipe_loader.py      # Código principal
├── requirements.txt    # Dependências
├── modelagem_fipe.sql  # Script SQL do banco
└── README.md          # Este arquivo
```

## Instalação

```bash
pip install -r requirements.txt
```

## Uso Local

### Com linha de comando

```bash
python fipe_loader.py \
  --file "/caminho/Fipe-2025-09.xlsx" \
  --mes 9 \
  --ano 2025 \
  --db-host "seu-host.rds.amazonaws.com" \
  --db-port 5432 \
  --db-name "fenix" \
  --db-user "usuario" \
  --db-password "senha" \
  --resend-key "re_xxxxxxxx" \
  --email-from "noreply@suaempresa.com" \
  --email-to "admin@suaempresa.com" \
  --batch-size 1000
```

### Com variáveis de ambiente

```bash
export DB_HOST="seu-host.rds.amazonaws.com"
export DB_PORT="5432"
export DB_NAME="fenix"
export DB_USER="usuario"
export DB_PASSWORD="senha"
export RESEND_API_KEY="re_xxxxxxxx"
export EMAIL_FROM="noreply@suaempresa.com"
export EMAIL_TO="admin@suaempresa.com"

python fipe_loader.py \
  --file "/caminho/Fipe-2025-09.xlsx" \
  --mes 9 \
  --ano 2025
```

### Modo dry-run (teste sem alterar o banco)

```bash
python fipe_loader.py \
  --file "/caminho/Fipe-2025-09.xlsx" \
  --mes 9 \
  --ano 2025 \
  --dry-run
```

## Configuração AWS Lambda

### 1. Empacotar para Lambda

```bash
# Criar diretório de build
mkdir lambda_package
cd lambda_package

# Instalar dependências
pip install -r ../requirements.txt -t .

# Copiar código
cp ../fipe_loader.py .

# Criar zip
zip -r ../fipe_loader_lambda.zip .
```

### 2. Configurar variáveis de ambiente no Lambda

```
DB_HOST=seu-host.rds.amazonaws.com
DB_PORT=5432
DB_NAME=fenix
DB_USER=usuario
DB_PASSWORD=senha
RESEND_API_KEY=re_xxxxxxxx
EMAIL_FROM=noreply@suaempresa.com
EMAIL_TO=admin@suaempresa.com
BATCH_SIZE=1000
```

### 3. Handler do Lambda

```python
from fipe_loader import lambda_handler
```

### 4. Exemplo de evento Lambda

```json
{
  "file_path": "/tmp/fipe_2025_09.xlsx",
  "mes_referencia": 9,
  "ano_referencia": 2025
}
```

Ou com todos os parâmetros:

```json
{
  "file_path": "/tmp/fipe_2025_09.xlsx",
  "mes_referencia": 9,
  "ano_referencia": 2025,
  "db_host": "seu-host.rds.amazonaws.com",
  "db_port": 5432,
  "db_name": "fenix",
  "db_user": "usuario",
  "db_password": "senha",
  "resend_api_key": "re_xxxxxxxx",
  "email_from": "noreply@suaempresa.com",
  "email_to": ["admin@suaempresa.com"],
  "batch_size": 1000,
  "dry_run": false
}
```

## Exemplo de Resposta

### Sucesso

```json
{
  "statusCode": 200,
  "body": {
    "success": true,
    "records_processed": 49116,
    "records_inserted": 10955,
    "records_updated": 49116,
    "records_failed": 0,
    "errors": [],
    "start_time": "2025-03-01T10:00:00",
    "end_time": "2025-03-01T10:05:30",
    "duration_seconds": 330.5,
    "file_hash": "a1b2c3d4e5f6..."
  }
}
```

### Erro

```json
{
  "statusCode": 500,
  "body": {
    "success": false,
    "records_processed": 0,
    "records_inserted": 0,
    "records_updated": 0,
    "records_failed": 0,
    "errors": ["DatabaseError: Erro ao conectar ao banco de dados"],
    "start_time": "2025-03-01T10:00:00",
    "end_time": "2025-03-01T10:00:05",
    "duration_seconds": 5.0,
    "file_hash": null
  }
}
```

## Validações Implementadas

| Validação | Descrição |
|-----------|-----------|
| Arquivo existe | Verifica se o arquivo Excel existe |
| Formato do arquivo | Aceita apenas `.xlsx` e `.xls` |
| Colunas obrigatórias | Verifica se todas as colunas necessárias estão presentes |
| Código FIPE | Valida se é um número inteiro positivo |
| Combustível | Verifica se está no conjunto válido (G, A, D, F, GN, E, H) |
| Preço | Valida se é maior que zero |
| Ano de fabricação | Valida formato (0Km ou ano entre 1900-2100) |
| Integridade referencial | Verifica se combustível existe na tabela de domínio |
| Mês de referência | Valida se está entre 1 e 12 |
| Ano de referência | Valida se está entre 1980 e 2100 |

## Tratamento de Erros

O código trata os seguintes cenários:

- **Arquivo não encontrado**: Retorna erro 400
- **Arquivo vazio**: Retorna erro 400
- **Colunas ausentes**: Retorna erro 400
- **Erro de conexão com banco**: Retorna erro 500
- **Erro de integridade referencial**: Retorna erro 400
- **Erro durante a carga**: Faz rollback da transação
- **Erro no envio de e-mail**: Loga o erro mas não falha a carga

## Arquitetura

```
┌─────────────────┐
│   Arquivo Excel │
│   (Fipe-YYYY-MM │
│      .xlsx)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  FipeLoader     │
│  - Ler arquivo  │
│  - Validar      │
│  - Transformar  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│  DatabaseManager│────▶│  PostgreSQL     │
│  - Conectar     │     │  - tb_fipe      │
│  - Transação    │     │  - tb_fipe_hist │
│  - UPSERT       │     │  - etc          │
└────────┬────────┘     └─────────────────┘
         │
         ▼
┌─────────────────┐
│ EmailNotifier   │────▶ Resend API
│ - Notificação   │
└─────────────────┘
```

## Performance

- Processamento em **batches** configurável (padrão: 1000 registros)
- **UPSERT** para evitar duplicatas
- **Transações** para garantir consistência
- Índices otimizados no banco de dados

Exemplo de performance:
- 50.000 registros: ~5 minutos (depende da infraestrutura)

## Monitoramento

O código gera logs detalhados em todos os níveis:

```
2025-03-01 10:00:00 - INFO - Iniciando carga FIPE - 09/2025
2025-03-01 10:00:01 - INFO - Lendo arquivo Excel: /tmp/fipe_2025_09.xlsx
2025-03-01 10:00:05 - INFO - Arquivo lido com sucesso: 49116 registros
2025-03-01 10:00:06 - INFO - Validando dados...
2025-03-01 10:00:08 - INFO - Validação concluída: 49116/49116 registros válidos
2025-03-01 10:00:09 - INFO - Conexão com banco de dados estabelecida
2025-03-01 10:00:10 - INFO - Atualizando tabela tb_fipe...
2025-03-01 10:02:30 - INFO - tb_fipe atualizada: 10955 registros
2025-03-01 10:02:31 - INFO - Atualizando tabela tb_fipe_historico...
2025-03-01 10:05:25 - INFO - tb_fipe_historico atualizada: 49116 registros
2025-03-01 10:05:28 - INFO - Carga finalizada com sucesso
2025-03-01 10:05:29 - INFO - Notificação enviada para 1 destinatário(s)
```

## Troubleshooting

### Erro: "Arquivo não encontrado"

Verifique se o caminho do arquivo está correto e se o Lambda tem permissão de acesso.

### Erro: "Erro ao conectar ao banco de dados"

- Verifique as credenciais do banco
- Verifique se o security group permite conexão do Lambda
- Verifique se a VPC está configurada corretamente no Lambda

### Erro: "Combustível não cadastrado"

Execute o script SQL para popular a tabela `tb_fipe_combustivel` com os combustíveis válidos.

### E-mail não enviado

- Verifique se a API Key do Resend está correta
- Verifique se o domínio do e-mail remetente está verificado no Resend

## Contribuição

Para adicionar novas validações ou funcionalidades:

1. Adicione a validação no método `_validate_data()`
2. Atualize os testes
3. Documente no README

## Licença

MIT License
