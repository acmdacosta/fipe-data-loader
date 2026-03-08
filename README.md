# FIPE Data Loader

API Python para carga de dados da tabela FIPE a partir de arquivos Excel, com validações completas, tratamento de erros e notificações por e-mail.

[![CI](https://github.com/seu-repo/fipe-loader/actions/workflows/ci.yml/badge.svg)](https://github.com/seu-repo/fipe-loader/actions)
[![Python](https://img.shields.io/badge/python-3.11-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## Funcionalidades

- ✅ **Carga de dados** a partir de arquivos Excel (.xlsx, .xls)
- ✅ **Validação completa** dos dados de entrada
- ✅ **UPSERT** (atualiza se existir, insere se não)
- ✅ **Processamento em batches** para grandes volumes
- ✅ **Notificação por e-mail** (Resend) ao finalizar
- ✅ **Pronto para AWS Lambda**
- ✅ **Modo dry-run** para testes

## Estrutura do Projeto

```
fipe-loader/
├── fipe_loader.py              # Código principal
├── test_fipe_loader.py         # Testes unitários
├── requirements.txt            # Dependências Python
├── modelagem_fipe.sql          # Script SQL do banco
├── README.md                   # Este arquivo
├── README_FIPE_LOADER.md       # Documentação detalhada
├── ARCHITECTURE.md             # Documentação técnica
├── CHANGELOG.md                # Histórico de versões
├── Makefile                    # Comandos úteis
├── Dockerfile                  # Containerização
├── serverless.yml              # Config Serverless Framework
├── terraform_lambda.tf         # Infraestrutura Terraform
├── build_lambda.sh             # Script de build
├── invoke_lambda.sh            # Script de invocação
├── example_usage.py            # Exemplos de uso
├── event_example.json          # Exemplo de evento Lambda
├── .env.example                # Exemplo de variáveis de ambiente
├── .github/workflows/ci.yml    # CI/CD GitHub Actions
├── .pre-commit-config.yaml     # Pre-commit hooks
├── pyproject.toml              # Configuração do projeto
└── pytest.ini                  # Configuração dos testes
```

## Instalação Rápida

```bash
# Clone o repositório
git clone https://github.com/seu-repo/fipe-loader.git
cd fipe-loader

# Instale as dependências
pip install -r requirements.txt

# Configure as variáveis de ambiente
cp .env.example .env
# Edite o arquivo .env com suas configurações
```

## Uso

### Local (Linha de Comando)

```bash
# Execução completa
python fipe_loader.py \
  --file "/caminho/Fipe-2025-09.xlsx" \
  --mes 9 \
  --ano 2025

# Modo dry-run (teste sem alterar o banco)
python fipe_loader.py \
  --file "/caminho/Fipe-2025-09.xlsx" \
  --mes 9 \
  --ano 2025 \
  --dry-run
```

### Como Biblioteca Python

```python
from fipe_loader import FipeLoader, LoadConfig

config = LoadConfig(
    file_path="/caminho/Fipe-2025-09.xlsx",
    mes_referencia=9,
    ano_referencia=2025,
    db_host="localhost",
    db_port=5432,
    db_name="fenix",
    db_user="usuario",
    db_password="senha"
)

loader = FipeLoader(config)
resultado = loader.run()

print(f"Processados: {resultado.records_processed}")
print(f"Inseridos: {resultado.records_inserted}")
print(f"Atualizados: {resultado.records_updated}")
```

### AWS Lambda

```json
{
  "file_path": "/tmp/fipe_2025_09.xlsx",
  "mes_referencia": 9,
  "ano_referencia": 2025
}
```

## Deploy

### Opção 1: Serverless Framework

```bash
# Instale o Serverless Framework
npm install -g serverless

# Configure suas credenciais AWS
serverless config credentials --provider aws --key AKIA... --secret ...

# Deploy
serverless deploy
```

### Opção 2: Terraform

```bash
# Build do pacote Lambda
make build

# Deploy com Terraform
cd terraform
terraform init
terraform apply
```

### Opção 3: Docker

```bash
# Build da imagem
make docker-build

# Execução
make docker-run FILE_PATH=/caminho/fipe.xlsx MES=9 ANO=2025
```

## Comandos Make

```bash
make help              # Mostra todos os comandos disponíveis
make install           # Instala dependências
make test              # Executa testes
make test-coverage     # Executa testes com cobertura
make lint              # Executa linting
make build             # Cria pacote Lambda
make run-local         # Executa carga local
make run-dry           # Executa em modo dry-run
make clean             # Limpa arquivos temporários
```

## Configuração

### Variáveis de Ambiente

| Variável | Descrição | Obrigatório |
|----------|-----------|-------------|
| `DB_HOST` | Host do PostgreSQL | Sim |
| `DB_PORT` | Porta do PostgreSQL | Não (padrão: 5432) |
| `DB_NAME` | Nome do banco de dados | Sim |
| `DB_USER` | Usuário do banco | Sim |
| `DB_PASSWORD` | Senha do banco | Sim |
| `RESEND_API_KEY` | API Key do Resend | Não |
| `EMAIL_FROM` | E-mail remetente | Não |
| `EMAIL_TO` | E-mail destinatário | Não |
| `BATCH_SIZE` | Tamanho do batch | Não (padrão: 1000) |

## Validações

O sistema realiza as seguintes validações:

- ✅ Arquivo existe e formato é válido
- ✅ Colunas obrigatórias presentes
- ✅ Código FIPE é número inteiro positivo
- ✅ Combustível está no conjunto válido (G, A, D, F, GN, E, H)
- ✅ Preço é maior que zero
- ✅ Ano de fabricação é válido
- ✅ Integridade referencial com tabelas de domínio

## Banco de Dados

Execute o script SQL para criar as tabelas:

```bash
psql -h seu-host -U usuario -d fenix -f modelagem_fipe.sql
```

### Estrutura

```
tb_fipe                    # Tabela mestre de veículos
tb_fipe_historico          # Histórico de preços
tb_fipe_combustivel        # Domínio de combustíveis
tb_fipe_tipo_veiculo       # Domínio de tipos de veículo
```

## Testes

```bash
# Todos os testes
make test

# Com cobertura
make test-coverage

# Teste específico
python -m pytest test_fipe_loader.py::TestFipeLoader::test_validate_data_valid -v
```

## Documentação

- [README_FIPE_LOADER.md](README_FIPE_LOADER.md) - Documentação completa
- [ARCHITECTURE.md](ARCHITECTURE.md) - Documentação técnica e arquitetura
- [CHANGELOG.md](CHANGELOG.md) - Histórico de versões
- [CONTRIBUTING.md](CONTRIBUTING.md) - Guia de contribuição

## Contribuição

1. Fork o repositório
2. Crie uma branch (`git checkout -b feature/nova-feature`)
3. Commit suas mudanças (`git commit -am 'Adiciona nova feature'`)
4. Push para a branch (`git push origin feature/nova-feature`)
5. Abra um Pull Request

## Licença

Este projeto está licenciado sob a licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## Suporte

- Abra uma [Issue](https://github.com/seu-repo/fipe-loader/issues) para bugs
- Discuta melhorias em [Discussions](https://github.com/seu-repo/fipe-loader/discussions)

---

Desenvolvido com ❤️ pela equipe de Data Engineering
