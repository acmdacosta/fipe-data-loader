# =============================================================================
# MAKEFILE - FIPE DATA LOADER
# =============================================================================
# Comandos úteis para desenvolvimento e deploy
#
# Uso: make <comando>
# =============================================================================

.PHONY: help install test lint build deploy clean docker-build docker-run

# Cores para output
BLUE := \033[36m
GREEN := \033[32m
YELLOW := \033[33m
RED := \033[31m
NC := \033[0m # No Color

help: ## Mostra esta ajuda
	@echo "$(BLUE)FIPE Loader - Comandos disponíveis:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-20s$(NC) %s\n", $$1, $$2}'

install: ## Instala dependências
	@echo "$(BLUE)Instalando dependências...$(NC)"
	pip install -r requirements.txt

test: ## Executa testes unitários
	@echo "$(BLUE)Executando testes...$(NC)"
	python -m pytest test_fipe_loader.py -v

test-coverage: ## Executa testes com cobertura
	@echo "$(BLUE)Executando testes com cobertura...$(NC)"
	python -m pytest test_fipe_loader.py -v --cov=fipe_loader --cov-report=html
	@echo "$(GREEN)Relatório de cobertura em: htmlcov/index.html$(NC)"

lint: ## Executa linting do código
	@echo "$(BLUE)Executando lint...$(NC)"
	flake8 fipe_loader.py --count --show-source --statistics

format: ## Formata o código com black
	@echo "$(BLUE)Formatando código...$(NC)"
	black fipe_loader.py test_fipe_loader.py

build: ## Cria pacote para Lambda
	@echo "$(BLUE)Criando pacote Lambda...$(NC)"
	chmod +x build_lambda.sh
	./build_lambda.sh

deploy-terraform: build ## Deploy usando Terraform
	@echo "$(BLUE)Deploy com Terraform...$(NC)"
	cd terraform && terraform init && terraform apply

deploy-serverless: ## Deploy usando Serverless Framework
	@echo "$(BLUE)Deploy com Serverless...$(NC)"
	serverless deploy

run-local: ## Executa carga local (requer variáveis de ambiente)
	@echo "$(BLUE)Executando carga local...$(NC)"
	python fipe_loader.py \
		--file $(FILE_PATH) \
		--mes $(MES) \
		--ano $(ANO)

run-dry: ## Executa carga em modo dry-run
	@echo "$(YELLOW)Executando em modo DRY-RUN...$(NC)"
	python fipe_loader.py \
		--file $(FILE_PATH) \
		--mes $(MES) \
		--ano $(ANO) \
		--dry-run

docker-build: ## Build da imagem Docker
	@echo "$(BLUE)Build da imagem Docker...$(NC)"
	docker build -t fipe-loader:latest .

docker-run: ## Executa container Docker
	@echo "$(BLUE)Executando container Docker...$(NC)"
	docker run --rm \
		-e DB_HOST=$(DB_HOST) \
		-e DB_PORT=$(DB_PORT) \
		-e DB_NAME=$(DB_NAME) \
		-e DB_USER=$(DB_USER) \
		-e DB_PASSWORD=$(DB_PASSWORD) \
		-v $(shell dirname $(FILE_PATH)):/data \
		fipe-loader:latest \
		--file /data/$(shell basename $(FILE_PATH)) \
		--mes $(MES) \
		--ano $(ANO)

clean: ## Limpa arquivos temporários
	@echo "$(BLUE)Limpando arquivos temporários...$(NC)"
	rm -rf lambda_build/
	rm -f fipe_loader_lambda.zip
	rm -rf __pycache__/
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -f .coverage
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	@echo "$(GREEN)Limpeza concluída!$(NC)"

setup-db: ## Executa script SQL de criação das tabelas
	@echo "$(BLUE)Criando tabelas no banco de dados...$(NC)"
	psql -h $(DB_HOST) -U $(DB_USER) -d $(DB_NAME) -f modelagem_fipe.sql

validate-env: ## Valida variáveis de ambiente necessárias
	@echo "$(BLUE)Validando variáveis de ambiente...$(NC)"
	@test -n "$(DB_HOST)" || (echo "$(RED)DB_HOST não definido$(NC)" && exit 1)
	@test -n "$(DB_NAME)" || (echo "$(RED)DB_NAME não definido$(NC)" && exit 1)
	@test -n "$(DB_USER)" || (echo "$(RED)DB_USER não definido$(NC)" && exit 1)
	@test -n "$(DB_PASSWORD)" || (echo "$(RED)DB_PASSWORD não definido$(NC)" && exit 1)
	@echo "$(GREEN)Todas as variáveis estão definidas!$(NC)"

# Comandos de exemplo
example-run: ## Exemplo de execução local
	@echo "$(BLUE)Exemplo de execução:$(NC)"
	@echo "make run-local FILE_PATH=/tmp/fipe_2025_09.xlsx MES=9 ANO=2025"

example-docker: ## Exemplo de execução com Docker
	@echo "$(BLUE)Exemplo com Docker:$(NC)"
	@echo "make docker-run FILE_PATH=/tmp/fipe_2025_09.xlsx MES=9 ANO=2025"
