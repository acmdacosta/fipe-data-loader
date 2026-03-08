#!/bin/bash
# =============================================================================
# SCRIPT DE BUILD PARA AWS LAMBDA
# =============================================================================
# Este script empacota o código Python e suas dependências para deploy
# na AWS Lambda.
#
# Uso: ./build_lambda.sh
# =============================================================================

set -e

echo "======================================================================"
echo "BUILD DO PACOTE LAMBDA - FIPE LOADER"
echo "======================================================================"

# Diretórios
BUILD_DIR="lambda_build"
OUTPUT_FILE="fipe_loader_lambda.zip"

# Limpa build anterior
echo "[1/5] Limpando build anterior..."
rm -rf $BUILD_DIR
rm -f $OUTPUT_FILE
mkdir -p $BUILD_DIR

# Instala dependências
echo "[2/5] Instalando dependências..."
pip install -r requirements.txt -t $BUILD_DIR --quiet

# Copia código fonte
echo "[3/5] Copiando código fonte..."
cp fipe_loader.py $BUILD_DIR/

# Remove arquivos desnecessários para reduzir tamanho
echo "[4/5] Otimizando pacote..."
cd $BUILD_DIR
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type d -name "*.dist-info" -exec rm -rf {} + 2>/dev/null || true
find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
find . -name "*.pyc" -delete 2>/dev/null || true
find . -name "*.pyo" -delete 2>/dev/null || true

# Cria o zip
echo "[5/5] Criando pacote lambda..."
zip -r ../$OUTPUT_FILE . -q

cd ..

# Informações do pacote
echo ""
echo "======================================================================"
echo "BUILD CONCLUÍDO!"
echo "======================================================================"
echo "Arquivo: $OUTPUT_FILE"
echo "Tamanho: $(du -h $OUTPUT_FILE | cut -f1)"
echo ""
echo "Próximos passos:"
echo "1. Faça upload do arquivo $OUTPUT_FILE na AWS Lambda"
echo "2. Configure as variáveis de ambiente"
echo "3. Defina o handler como: fipe_loader.lambda_handler"
echo "======================================================================"
