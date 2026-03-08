# Contribuindo para o FIPE Data Loader

Obrigado por seu interesse em contribuir! Este documento fornece diretrizes para contribuir com o projeto.

## Como Contribuir

### Reportando Bugs

1. Verifique se o bug já foi reportado nas [Issues](https://github.com/seu-repo/fipe-loader/issues)
2. Se não, crie uma nova issue com:
   - Título claro e descritivo
   - Passos para reproduzir
   - Comportamento esperado vs atual
   - Logs e screenshots (se aplicável)
   - Versão do Python e dependências

### Sugerindo Melhorias

1. Abra uma issue descrevendo a melhoria
2. Explique o problema que está tentando resolver
3. Descreva a solução proposta
4. Discuta com os mantenedores antes de implementar

### Enviando Pull Requests

1. Fork o repositório
2. Crie uma branch para sua feature (`git checkout -b feature/nova-feature`)
3. Faça suas alterações
4. Execute os testes (`make test`)
5. Execute o lint (`make lint`)
6. Commit suas mudanças (`git commit -am 'Adiciona nova feature'`)
7. Push para a branch (`git push origin feature/nova-feature`)
8. Abra um Pull Request

## Padrões de Código

### Python

- Siga o PEP 8
- Use type hints quando possível
- Documente funções e classes com docstrings
- Mantenha funções pequenas e focadas

### Commits

- Use mensagens claras e descritivas
- Use o tempo presente ("Adiciona feature" não "Adicionou feature")
- Referencie issues quando aplicável (#123)

### Exemplo de Commit Message

```
Adiciona suporte a arquivos CSV

- Implementa leitor de CSV
- Adiciona validação de encoding
- Atualiza documentação

Fixes #123
```

## Estrutura do Projeto

```
fipe-loader/
├── fipe_loader.py          # Código principal
├── test_fipe_loader.py     # Testes unitários
├── requirements.txt        # Dependências
├── modelagem_fipe.sql      # Script SQL
├── README.md              # Documentação principal
├── ARCHITECTURE.md        # Documentação técnica
├── CHANGELOG.md           # Histórico de versões
└── ...
```

## Testes

### Executando Testes

```bash
# Todos os testes
make test

# Com cobertura
make test-coverage

# Teste específico
python -m pytest test_fipe_loader.py::TestFipeLoader::test_validate_data_valid -v
```

### Adicionando Testes

- Adicione testes para novas funcionalidades
- Mantenha cobertura > 80%
- Use mocks para dependências externas

## Documentação

- Atualize o README.md se necessário
- Documente novas features no ARCHITECTURE.md
- Atualize o CHANGELOG.md

## Processo de Review

1. Todos os PRs precisam de aprovação de pelo menos 1 mantenedor
2. CI deve passar (testes e lint)
3. Conflitos devem ser resolvidos
4. Commits devem ser squashed se necessário

## Código de Conduta

- Seja respeitoso e inclusivo
- Aceite críticas construtivas
- Foque no que é melhor para a comunidade

## Dúvidas?

- Abra uma issue com label "question"
- Entre em contato com os mantenedores

Obrigado por contribuir! 🚀
