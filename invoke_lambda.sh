#!/bin/bash
# =============================================================================
# SCRIPT DE INVOCAÇÃO DA LAMBDA FIPE LOADER
# =============================================================================
# Este script invoca a função Lambda FIPE Loader via AWS CLI.
#
# Uso: ./invoke_lambda.sh <arquivo_s3> <mes> <ano>
# Exemplo: ./invoke_lambda.sh s3://fipe-bucket/fipe_2025_09.xlsx 9 2025
# =============================================================================

set -e

# Verifica parâmetros
if [ $# -lt 3 ]; then
    echo "Uso: $0 <arquivo_s3> <mes> <ano>"
    echo "Exemplo: $0 s3://fipe-bucket/fipe_2025_09.xlsx 9 2025"
    exit 1
fi

ARQUIVO_S3=$1
MES=$2
ANO=$3
LAMBDA_NAME="fipe-loader"

# Extrai nome do arquivo
FILENAME=$(basename "$ARQUIVO_S3")
LOCAL_FILE="/tmp/$FILENAME"

echo "======================================================================"
echo "INVOCANDO LAMBDA FIPE LOADER"
echo "======================================================================"
echo "Arquivo: $ARQUIVO_S3"
echo "Mês: $MES"
echo "Ano: $ANO"
echo "======================================================================"

# Download do arquivo S3 (se necessário)
if [[ "$ARQUIVO_S3" == s3://* ]]; then
    echo "[1/3] Baixando arquivo do S3..."
    aws s3 cp "$ARQUIVO_S3" "$LOCAL_FILE"
else
    LOCAL_FILE="$ARQUIVO_S3"
fi

# Prepara payload
echo "[2/3] Preparando payload..."
PAYLOAD=$(cat <<EOF
{
    "file_path": "$LOCAL_FILE",
    "mes_referencia": $MES,
    "ano_referencia": $ANO
}
EOF
)

echo "Payload: $PAYLOAD"

# Invoca Lambda
echo "[3/3] Invocando Lambda..."
aws lambda invoke \
    --function-name "$LAMBDA_NAME" \
    --payload "$PAYLOAD" \
    --cli-binary-format raw-in-base64-out \
    response.json

# Exibe resultado
echo ""
echo "======================================================================"
echo "RESULTADO"
echo "======================================================================"
cat response.json | python3 -m json.tool

# Verifica status
STATUS_CODE=$(cat response.json | python3 -c "import sys, json; print(json.load(sys.stdin).get('statusCode', 500))")

if [ "$STATUS_CODE" == "200" ]; then
    echo ""
    echo "✅ Carga concluída com sucesso!"
    rm -f response.json
    exit 0
else
    echo ""
    echo "❌ Erro na carga (status: $STATUS_CODE)"
    rm -f response.json
    exit 1
fi
