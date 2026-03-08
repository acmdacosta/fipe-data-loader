"""
================================================================================
EXEMPLOS DE USO - FIPE DATA LOADER
================================================================================
Este arquivo contém exemplos de como usar o FIPE Loader como biblioteca Python.
================================================================================
"""

from fipe_loader import FipeLoader, LoadConfig, lambda_handler


def exemplo_uso_basico():
    """
    Exemplo básico de uso do FIPE Loader.
    """
    # Cria configuração
    config = LoadConfig(
        file_path="/caminho/Fipe-2025-09.xlsx",
        mes_referencia=9,
        ano_referencia=2025,
        db_host="localhost",
        db_port=5432,
        db_name="fenix",
        db_user="usuario",
        db_password="senha",
        resend_api_key="re_sua_chave",
        email_from="noreply@empresa.com",
        email_to=["admin@empresa.com"],
        batch_size=1000,
        dry_run=False  # True para testar sem alterar o banco
    )
    
    # Executa a carga
    loader = FipeLoader(config)
    resultado = loader.run()
    
    # Verifica resultado
    if resultado.success:
        print(f"✅ Carga concluída!")
        print(f"   Registros processados: {resultado.records_processed}")
        print(f"   Registros inseridos: {resultado.records_inserted}")
        print(f"   Registros atualizados: {resultado.records_updated}")
        print(f"   Duração: {resultado.duration_seconds:.2f} segundos")
    else:
        print(f"❌ Carga falhou!")
        for erro in resultado.errors:
            print(f"   Erro: {erro}")
    
    return resultado


def exemplo_uso_lambda():
    """
    Exemplo de como invocar via handler da Lambda.
    """
    event = {
        "file_path": "/tmp/fipe_2025_09.xlsx",
        "mes_referencia": 9,
        "ano_referencia": 2025
    }
    
    context = None  # Contexto da Lambda (não usado neste exemplo)
    
    response = lambda_handler(event, context)
    
    print(f"Status: {response['statusCode']}")
    print(f"Resposta: {response['body']}")
    
    return response


def exemplo_dry_run():
    """
    Exemplo de execução em modo dry-run (sem alterar o banco).
    Útil para validar o arquivo antes da carga real.
    """
    config = LoadConfig(
        file_path="/caminho/Fipe-2025-09.xlsx",
        mes_referencia=9,
        ano_referencia=2025,
        db_host="localhost",
        db_port=5432,
        db_name="fenix",
        db_user="usuario",
        db_password="senha",
        dry_run=True  # Modo de teste
    )
    
    loader = FipeLoader(config)
    resultado = loader.run()
    
    print("Modo DRY-RUN - Nenhuma alteração foi feita no banco")
    print(f"Registros que seriam processados: {resultado.records_processed}")
    
    return resultado


def exemplo_variaveis_ambiente():
    """
    Exemplo usando variáveis de ambiente para configuração.
    """
    import os
    
    # Configura variáveis de ambiente
    os.environ['DB_HOST'] = 'localhost'
    os.environ['DB_PORT'] = '5432'
    os.environ['DB_NAME'] = 'fenix'
    os.environ['DB_USER'] = 'usuario'
    os.environ['DB_PASSWORD'] = 'senha'
    os.environ['RESEND_API_KEY'] = 're_sua_chave'
    os.environ['EMAIL_FROM'] = 'noreply@empresa.com'
    os.environ['EMAIL_TO'] = 'admin@empresa.com'
    os.environ['BATCH_SIZE'] = '1000'
    
    # Cria configuração (apenas parâmetros obrigatórios)
    config = LoadConfig(
        file_path="/caminho/Fipe-2025-09.xlsx",
        mes_referencia=9,
        ano_referencia=2025
        # Outros parâmetros vêm das variáveis de ambiente
    )
    
    loader = FipeLoader(config)
    resultado = loader.run()
    
    return resultado


def exemplo_processamento_multiplo():
    """
    Exemplo de processamento de múltiplos arquivos.
    """
    arquivos = [
        ("/caminho/Fipe-2025-07.xlsx", 7, 2025),
        ("/caminho/Fipe-2025-08.xlsx", 8, 2025),
        ("/caminho/Fipe-2025-09.xlsx", 9, 2025),
    ]
    
    resultados = []
    
    for arquivo, mes, ano in arquivos:
        print(f"\nProcessando: {arquivo}")
        
        config = LoadConfig(
            file_path=arquivo,
            mes_referencia=mes,
            ano_referencia=ano,
            db_host="localhost",
            db_port=5432,
            db_name="fenix",
            db_user="usuario",
            db_password="senha"
        )
        
        loader = FipeLoader(config)
        resultado = loader.run()
        resultados.append(resultado)
        
        if not resultado.success:
            print(f"⚠️ Erro no arquivo {arquivo}: {resultado.errors}")
    
    # Resumo
    total_processado = sum(r.records_processed for r in resultados)
    total_sucesso = sum(1 for r in resultados if r.success)
    
    print(f"\n{'='*60}")
    print(f"RESUMO DO PROCESSAMENTO")
    print(f"{'='*60}")
    print(f"Arquivos processados: {len(arquivos)}")
    print(f"Sucessos: {total_sucesso}")
    print(f"Falhas: {len(arquivos) - total_sucesso}")
    print(f"Total de registros: {total_processado}")
    
    return resultados


def exemplo_tratamento_erro():
    """
    Exemplo de tratamento de erros.
    """
    from fipe_loader import ValidationError, DatabaseError, FileProcessingError
    
    try:
        config = LoadConfig(
            file_path="/caminho/arquivo_inexistente.xlsx",  # Arquivo que não existe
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
        
    except ValidationError as e:
        print(f"Erro de validação: {e}")
        # Trata erro de validação
        
    except DatabaseError as e:
        print(f"Erro de banco de dados: {e}")
        # Trata erro de conexão/operacao no banco
        
    except FileProcessingError as e:
        print(f"Erro no processamento do arquivo: {e}")
        # Trata erro de leitura do arquivo
        
    except Exception as e:
        print(f"Erro inesperado: {e}")
        # Trata qualquer outro erro


if __name__ == "__main__":
    print("Escolha um exemplo para executar:")
    print("1. Uso básico")
    print("2. Uso via Lambda")
    print("3. Modo dry-run")
    print("4. Variáveis de ambiente")
    print("5. Processamento múltiplo")
    print("6. Tratamento de erro")
    
    escolha = input("\nOpção (1-6): ")
    
    exemplos = {
        '1': exemplo_uso_basico,
        '2': exemplo_uso_lambda,
        '3': exemplo_dry_run,
        '4': exemplo_variaveis_ambiente,
        '5': exemplo_processamento_multiplo,
        '6': exemplo_tratamento_erro
    }
    
    if escolha in exemplos:
        exemplos[escolha]()
    else:
        print("Opção inválida!")
