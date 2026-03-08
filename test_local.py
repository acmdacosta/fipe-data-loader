import os
import sys
from fipe_loader import LoadConfig, FipeLoader

def carregar_env():
    """Lê manualmente o arquivo .env sem necessidade do pacote python-dotenv"""
    env_path = '.env'
    if os.path.exists(env_path):
        with open(env_path, 'r', encoding='utf-8') as f:
            for linha in f:
                linha = linha.strip()
                if linha and not linha.startswith('#') and '=' in linha:
                    key, value = linha.split('=', 1)
                    os.environ[key.strip()] = value.strip()

if __name__ == "__main__":
    # Carrega variáveis do arquivo .env
    carregar_env()
    
    arquivo_planilha = "source/2025/fipe-2025-12.xlsx"
    
    if not os.path.exists(arquivo_planilha):
        print(f"❌ ERRO: Arquivo não encontrado no caminho: {arquivo_planilha}")
        sys.exit(1)
        
    print(f"🚀 Iniciando teste local com o arquivo: {arquivo_planilha}")
    
    config = LoadConfig(
        file_path=arquivo_planilha,
        mes_referencia=12,    # Mês base
        ano_referencia=2025, # Ano base
        db_host=os.environ.get('DB_HOST', 'localhost'),
        db_port=int(os.environ.get('DB_PORT', 5432)),
        db_name=os.environ.get('DB_NAME', 'postgres'),
        db_user=os.environ.get('DB_USER', 'postgres'),
        db_password=os.environ.get('DB_PASSWORD', ''),
        resend_api_key=os.environ.get('RESEND_API_KEY'),
        email_from=os.environ.get('EMAIL_FROM'),
        email_to=os.environ.get('EMAIL_TO', '').split(',') if os.environ.get('EMAIL_TO') else None,
        batch_size=int(os.environ.get('BATCH_SIZE', 1000)),
        dry_run=False # 💡 Deixe True agora para apenas ler e validar (não altera o banco) 
                      # 💡 Mude para False caso queira realmente popular as tabelas
    )
    
    loader = FipeLoader(config)
    resultado = loader.run()
    
    print("\n=== RESUMO ===")
    print(f"✅ Sucesso da Operação: {resultado.success}")
    print(f"📊 Registros processados: {resultado.records_processed}")
    
    if resultado.errors:
        print("\n⚠️ Erros relatados:")
        for idx, erro in enumerate(resultado.errors, 1):
            print(f" {idx}. {erro}")
