# Setup e Instalação

Guia rápido para começar a rodar a ferramenta.

## Pré-requisitos
- Python 3.11+
- Banco de dados PostgreSQL rodando

## Passos para uso local

1. Instale as bibliotecas necessárias declaradas no `requirements.txt`:
\`\`\`bash
pip install -r requirements.txt
\`\`\`

2. Verifique se o arquivo `.env` está populado corretamente, caso não exista, pode criar um local baseado no exemplo abaixo:
\`\`\`properties
# Banco de Dados
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=seu_banco
DB_USER=seu_user
DB_PASSWORD=sua_senha

# Opções de Processamento
BATCH_SIZE=1000

# API Email Opcional (Resend)
RESEND_API_KEY=re_xxxxxxxxxxxx
EMAIL_FROM=avisos@empresa.com
EMAIL_TO=admin@empresa.com
\`\`\`

3. Você pode usar a interface de linha de comando ou utilizar o script fornecido `test_local.py` preenchendo as variáveis dentro dele de mês, ano e caminho do arquivo:

\`\`\`bash
python test_local.py
\`\`\`

## Uso por Linha de Comando Direta

\`\`\`bash
python fipe_loader.py \
  --file "source/2025/fipe-2025-01.xlsx" \
  --mes 1 \
  --ano 2025
\`\`\`

Você também pode passar um `dry-run` para validar e mapear todo o arquivo Excel mas **pular a inserção no banco de dados**, garantindo que não há problemas de formatação prévios:

\`\`\`bash
python fipe_loader.py --file "source/fipe.xlsx" --mes 1 --ano 2025 --dry-run
\`\`\`
