# FIPE Data Loader - Documentação

Bem-vindo à documentação oficial do projeto **FIPE Data Loader**!

Este projeto consiste em uma API/script em Python desenvolvido para automatizar a carga de dados da tabela FIPE a partir de arquivos Excel fornecidos periodicamente. O sistema valida os dados recebidos, transforma nomenclaturas fora do padrão e realiza as inserções/atualizações de forma otimizada num banco de dados PostgreSQL.

## Índice

- [1. Arquitetura do Sistema](arquitetura.md)
- [2. Modelagem de Banco de Dados](banco_de_dados.md)
- [3. Instalação e Uso Automático](setup_e_uso.md)
- [4. Tratamento de Erros e Troubleshooting](erros_e_troubleshooting.md)

## Destaques da Solução

*   **Validação Completa**: Consistência de tipos, códigos FIPE, combustíveis e anos de fabricação.
*   **Rotina Inteligente (UPSERT)**: Atualiza registros previamente inseridos ou adiciona novos de forma atômica.
*   **Alta Performance**: Processamento em blocos (*batches*), preparado para lidar com dezenas de milhares de registros mensais em poucos minutos.
*   **Tratamentos Customizados**: Normalização on-the-fly para nomes de combustíveis fora do padrão (ex: `Gasolina` -> `G`) e formatações atípicas de ano de fabricação (ex: `Zero KM` -> `0`).
*   **Notificações Automáticas**: Integração com a Resend API para emitir relatórios de sucesso ou falha após a execução por e-mail.
*   **Deploy**: Pronto para rodar localmente ou ser conteinerizado (Docker, AWS Lambda).
