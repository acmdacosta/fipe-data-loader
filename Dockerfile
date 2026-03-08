# =============================================================================
# DOCKERFILE - FIPE DATA LOADER
# =============================================================================
# Imagem Docker para execução local ou em containers
#
# Build:
#   docker build -t fipe-loader .
#
# Run:
#   docker run -e DB_HOST=host -e DB_PORT=5432 ... fipe-loader
#
# Run com arquivo local:
#   docker run -v /caminho/local:/data -e FILE_PATH=/data/fipe.xlsx fipe-loader
# =============================================================================

FROM python:3.11-slim

# Instala dependências do sistema
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Define diretório de trabalho
WORKDIR /app

# Copia requirements primeiro (para cache de layers)
COPY requirements.txt .

# Instala dependências Python
RUN pip install --no-cache-dir -r requirements.txt

# Copia código fonte
COPY fipe_loader.py .
COPY test_fipe_loader.py .

# Cria diretório para arquivos
RUN mkdir -p /data

# Variáveis de ambiente padrão
ENV PYTHONUNBUFFERED=1
ENV BATCH_SIZE=1000

# Entry point para execução
ENTRYPOINT ["python", "fipe_loader.py"]

# Comando padrão (pode ser sobrescrito)
CMD ["--help"]
