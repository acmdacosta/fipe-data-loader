# Changelog

Todas as alterações notáveis deste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [1.0.0] - 2025-03-01

### Adicionado
- Carga de dados FIPE a partir de arquivos Excel (.xlsx, .xls)
- Validação completa dos dados de entrada
- Processamento em batches configurável
- UPSERT nas tabelas tb_fipe e tb_fipe_historico
- Notificação por e-mail usando Resend API
- Suporte a execução local e AWS Lambda
- Modo dry-run para testes
- Logging detalhado
- Tratamento de erros com rollback automático
- Documentação completa (README, ARCHITECTURE)
- Testes unitários
- CI/CD com GitHub Actions
- Dockerfile para containerização
- Terraform para infraestrutura AWS
- Serverless Framework como alternativa de deploy
- Makefile para comandos comuns

### Segurança
- Credenciais em variáveis de ambiente
- Conexão segura com PostgreSQL
- Sanitização de inputs

## [Próximas Versões]

### [1.1.0] - Planejado
- Suporte a arquivos CSV
- Validação de checksum do arquivo
- Cache de lookups de combustível
- Métricas de performance

### [1.2.0] - Planejado
- Processamento paralelo com multiprocessing
- Integração com Prometheus para métricas
- Dashboard de monitoramento

### [2.0.0] - Planejado
- API REST completa
- Autenticação JWT
- Rate limiting
- Documentação Swagger/OpenAPI
