# Arquitetura do FIPE Data Loader

## Visão Geral

O FIPE Data Loader é uma aplicação Python projetada para processar arquivos Excel da tabela FIPE e carregá-los em um banco de dados PostgreSQL de forma eficiente e confiável.

## Diagrama de Arquitetura

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              FONTES DE DADOS                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│  Arquivo Excel (.xlsx)                                                       │
│  ├─ Tipo, Marca, Modelo, Ano, FipeId, Combustivel, Valor                    │
│  └─ ~50.000 registros por mês                                               │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           CAMADA DE PROCESSAMENTO                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐          │
│  │  File Reader    │───▶│  Data Validator │───▶│  Data Transformer│         │
│  │  (pandas)       │    │  (regras FIPE)  │    │  (preparação)   │          │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘          │
│         │                      │                      │                      │
│         ▼                      ▼                      ▼                      │
│  ┌─────────────────────────────────────────────────────────────────┐       │
│  │                      FIPE Loader (orquestrador)                  │       │
│  └─────────────────────────────────────────────────────────────────┘       │
│         │                                                                    │
│         ▼                                                                    │
│  ┌─────────────────┐    ┌─────────────────┐                                 │
│  │ Database Manager│    │ Email Notifier  │                                 │
│  │ (psycopg2)      │    │ (Resend API)    │                                 │
│  └─────────────────┘    └─────────────────┘                                 │
│                                                                              │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                    ┌─────────────┴─────────────┐
                    ▼                           ▼
┌─────────────────────────────────┐   ┌─────────────────────────────────────┐
│      BANCO DE DADOS             │   │      NOTIFICAÇÃO                    │
├─────────────────────────────────┤   ├─────────────────────────────────────┤
│  PostgreSQL                     │   │  E-mail (Resend)                    │
│  ├─ tb_fipe                     │   │  ├─ Sucesso/Falha                   │
│  ├─ tb_fipe_historico           │   │  ├─ Estatísticas                    │
│  ├─ tb_fipe_combustivel         │   │  └─ Erros encontrados               │
│  └─ tb_fipe_tipo_veiculo        │   │                                     │
└─────────────────────────────────┘   └─────────────────────────────────────┘
```

## Componentes Principais

### 1. LoadConfig

Responsável por armazenar e validar os parâmetros de configuração.

**Validações:**
- Existência do arquivo
- Formato do arquivo (.xlsx, .xls)
- Mês entre 1 e 12
- Ano entre 1980 e 2100

### 2. DatabaseManager

Gerencia conexões e operações no banco de dados PostgreSQL.

**Funcionalidades:**
- Pool de conexões
- Transações ACID
- Execução em batches
- Rollback automático em caso de erro

### 3. FipeLoader

Orquestrador principal do processo de carga.

**Fluxo:**
1. Ler arquivo Excel
2. Validar estrutura e dados
3. Verificar integridade referencial
4. Preparar dados (limpeza, conversões)
5. Executar UPSERT na tb_fipe
6. Executar UPSERT na tb_fipe_historico
7. Enviar notificação

### 4. EmailNotifier

Envia notificações por e-mail usando a API do Resend.

**Templates:**
- Sucesso (verde)
- Falha (vermelho)
- Estatísticas detalhadas
- Lista de erros (limitada a 10)

## Fluxo de Dados

```
┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐
│  Excel   │────▶│  Pandas  │────▶│ Validate │────▶│ Transform│
│  File    │     │  DF      │     │          │     │          │
└──────────┘     └──────────┘     └──────────┘     └────┬─────┘
                                                         │
                              ┌──────────────────────────┘
                              ▼
                    ┌──────────────────┐
                    │  UPSERT tb_fipe  │
                    │  (INSERT/UPDATE) │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │ UPSERT tb_fipe_  │
                    │    historico     │
                    └────────┬─────────┘
                             │
                             ▼
                    ┌──────────────────┐
                    │  COMMIT/ROLLBACK │
                    └──────────────────┘
```

## Estratégia de Carga

### UPSERT (INSERT ... ON CONFLICT)

A estratégia de UPSERT garante:
- **Idempotência**: Executar múltiplas vezes não cria duplicatas
- **Atualização**: Registros existentes são atualizados
- **Performance**: Operação única no banco

### Processamento em Batches

```python
batch_size = 1000  # Configurável

for i in range(0, total_records, batch_size):
    batch = records[i:i + batch_size]
    execute_upsert(batch)
```

**Benefícios:**
- Reduz uso de memória
- Permite recuperação parcial
- Melhor performance em grandes volumes

## Validações

### Nível 1: Arquivo
- [x] Arquivo existe
- [x] Formato válido
- [x] Não está vazio
- [x] Colunas obrigatórias presentes

### Nível 2: Estrutura
- [x] Tipos de dados corretos
- [x] Valores não nulos em campos obrigatórios

### Nível 3: Conteúdo
- [x] Código FIPE válido (inteiro positivo)
- [x] Combustível no conjunto válido
- [x] Preço maior que zero
- [x] Ano de fabricação válido

### Nível 4: Integridade
- [x] Combustível existe na tabela de domínio
- [x] Mês de referência válido
- [x] Ano de referência válido

## Tratamento de Erros

### Hierarquia de Exceções

```
FipeLoaderError (base)
├── ValidationError
│   ├── FileProcessingError
│   └── DatabaseError
└── EmailNotificationError
```

### Estratégia de Recuperação

| Erro | Ação | Notificação |
|------|------|-------------|
| Validação | Retorna erro 400 | Sim |
| Conexão DB | Retorna erro 500 | Sim |
| Integridade | Retorna erro 400 | Sim |
| Carga parcial | Rollback | Sim |
| E-mail | Log apenas | Não |

## Performance

### Benchmarks Esperados

| Volume | Tempo Estimado | Memória |
|--------|----------------|---------|
| 10.000 | ~1 minuto | 256 MB |
| 50.000 | ~5 minutos | 512 MB |
| 100.000 | ~10 minutos | 1 GB |

### Otimizações

1. **Índices no Banco**
   - PK em todas as tabelas
   - Índices em colunas de busca frequente
   - Índice composto para consultas por período

2. **Processamento**
   - Batches configuráveis
   - Remoção de duplicatas antes da carga
   - Uso de COPY quando possível

3. **Conexão**
   - Connection pooling
   - Timeout configurável
   - Retry automático

## Segurança

### Proteção de Dados
- Senhas em variáveis de ambiente
- Conexão SSL/TLS com banco
- Sanitização de inputs

### Acesso
- IAM roles mínimas necessárias
- Security groups restritivos
- VPC isolation

## Monitoramento

### Métricas
- Registros processados/segundo
- Tempo de processamento
- Taxa de erro
- Uso de memória

### Logs
- INFO: Início/fim de operações
- DEBUG: Detalhes de processamento
- ERROR: Falhas e exceções

### Alertas
- Falha na carga
- Taxa de erro > 5%
- Tempo de execução anormal

## Escalabilidade

### Horizontal
- Múltiplas instâncias Lambda
- Fila SQS para processamento assíncrono
- Sharding por ano/mês

### Vertical
- Aumento de memória da Lambda
- Otimização de queries
- Cache de lookups

## Decisões de Design

### Por que UPSERT em vez de DELETE + INSERT?
- Preserva histórico de atualizações
- Permite auditoria
- Melhor performance

### Por que batches em vez de uma única transação?
- Recuperação parcial em caso de falha
- Menor uso de memória
- Progresso visível

### Por que Resend para e-mails?
- API simples
- Preço competitivo
- Boa taxa de entrega

## Roadmap

### v1.1
- [ ] Suporte a arquivos CSV
- [ ] Validação de checksum
- [ ] Cache de combustíveis

### v1.2
- [ ] Processamento paralelo
- [ ] Métricas Prometheus
- [ ] Dashboard Grafana

### v2.0
- [ ] API REST completa
- [ ] Autenticação JWT
- [ ] Rate limiting
