"""
================================================================================
FIPE DATA LOADER - API para Carga de Dados FIPE
================================================================================
Módulo Python para carga de dados da tabela FIPE a partir de arquivos Excel.

Funcionalidades:
- Validação completa dos dados de entrada
- Carga incremental/atualização de dados
- Tratamento de erros e logging detalhado
- Notificação por e-mail (Resend) ao finalizar
- Estrutura pronta para AWS Lambda

Autor: Data Engineering Team
Versão: 1.0.0
================================================================================
"""

import os
import sys
import json
import logging
import traceback
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import Optional, Dict, List, Tuple, Any
from contextlib import contextmanager
import hashlib

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
import resend


# =============================================================================
# CONFIGURAÇÃO DE LOGGING
# =============================================================================

def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """Configura o logging com formato padronizado."""
    logger = logging.getLogger("fipe_loader")
    logger.setLevel(getattr(logging, log_level.upper()))
    
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger


logger = setup_logging()


# =============================================================================
# EXCEÇÕES CUSTOMIZADAS
# =============================================================================

class FipeLoaderError(Exception):
    """Exceção base para erros do FipeLoader."""
    pass


class ValidationError(FipeLoaderError):
    """Erro de validação dos dados de entrada."""
    pass


class DatabaseError(FipeLoaderError):
    """Erro de conexão ou operação no banco de dados."""
    pass


class FileProcessingError(FipeLoaderError):
    """Erro no processamento do arquivo."""
    pass


class EmailNotificationError(FipeLoaderError):
    """Erro no envio de notificação por e-mail."""
    pass


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class LoadConfig:
    """Configuração para carga de dados FIPE."""
    file_path: str
    mes_referencia: int
    ano_referencia: int
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    resend_api_key: Optional[str] = None
    email_from: Optional[str] = None
    email_to: Optional[List[str]] = None
    email_subject_prefix: str = "[FIPE Loader]"
    batch_size: int = 1000
    dry_run: bool = False
    
    def validate(self) -> None:
        """Valida os parâmetros de configuração."""
        if not os.path.exists(self.file_path):
            raise ValidationError(f"Arquivo não encontrado: {self.file_path}")
        
        if not self.file_path.endswith(('.xlsx', '.xls')):
            raise ValidationError(f"Formato de arquivo não suportado: {self.file_path}")
        
        if not 1 <= self.mes_referencia <= 12:
            raise ValidationError(f"Mês de referência inválido: {self.mes_referencia}")
        
        if self.ano_referencia < 1980 or self.ano_referencia > 2100:
            raise ValidationError(f"Ano de referência inválido: {self.ano_referencia}")


@dataclass
class LoadResult:
    """Resultado da carga de dados."""
    success: bool
    records_processed: int
    records_inserted: int
    records_updated: int
    records_failed: int
    errors: List[str]
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    file_hash: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte o resultado para dicionário."""
        result = asdict(self)
        result['start_time'] = self.start_time.isoformat() if self.start_time else None
        result['end_time'] = self.end_time.isoformat() if self.end_time else None
        return result


@dataclass
class ValidationReport:
    """Relatório de validação dos dados."""
    total_records: int
    valid_records: int
    invalid_records: int
    validation_errors: List[Dict[str, Any]]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# =============================================================================
# DATABASE MANAGER
# =============================================================================

class DatabaseManager:
    """Gerenciador de conexão e operações no banco de dados."""
    
    def __init__(self, config: LoadConfig):
        self.config = config
        self.connection = None
    
    def connect(self) -> None:
        """Estabelece conexão com o banco de dados."""
        try:
            self.connection = psycopg2.connect(
                host=self.config.db_host,
                port=self.config.db_port,
                database=self.config.db_name,
                user=self.config.db_user,
                password=self.config.db_password,
                connect_timeout=30
            )
            self.connection.autocommit = False
            logger.info("Conexão com banco de dados estabelecida com sucesso")
        except psycopg2.Error as e:
            raise DatabaseError(f"Erro ao conectar ao banco de dados: {str(e)}")
    
    def disconnect(self) -> None:
        """Fecha a conexão com o banco de dados."""
        if self.connection:
            self.connection.close()
            logger.info("Conexão com banco de dados fechada")
    
    @contextmanager
    def transaction(self):
        """Context manager para transações."""
        if not self.connection:
            raise DatabaseError("Conexão não estabelecida")
        
        try:
            yield self.connection
            self.connection.commit()
            logger.debug("Transação commitada com sucesso")
        except Exception as e:
            self.connection.rollback()
            logger.error(f"Transação rollback devido a erro: {str(e)}")
            raise
    
    def execute_query(self, query: str, params: Tuple = ()) -> List[Tuple]:
        """Executa uma query e retorna os resultados."""
        with self.connection.cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()
    
    def execute_many(self, query: str, params_list: List[Tuple]) -> int:
        """Executa uma query com múltiplos parâmetros."""
        with self.connection.cursor() as cursor:
            execute_values(cursor, query, params_list)
            return cursor.rowcount
    
    def check_referential_integrity(self, df: pd.DataFrame) -> List[str]:
        """Verifica a integridade referencial dos dados."""
        errors = []
        
        # Verificar se todos os combustíveis existem na tabela de domínio
        combustiveis_unicos = df['combustivel'].unique()
        with self.connection.cursor() as cursor:
            for combustivel in combustiveis_unicos:
                cursor.execute(
                    "SELECT 1 FROM fenix.tb_fipe_combustivel WHERE sg_fipe_combustivel = %s",
                    (combustivel,)
                )
                if not cursor.fetchone():
                    errors.append(f"Combustível não cadastrado: {combustivel}")
        
        return errors


# =============================================================================
# EMAIL NOTIFIER
# =============================================================================

class EmailNotifier:
    """Notificador de e-mail usando Resend."""
    
    def __init__(self, api_key: Optional[str], from_email: Optional[str], 
                 to_emails: Optional[List[str]], subject_prefix: str = "[FIPE Loader]"):
        self.api_key = api_key
        self.from_email = from_email
        self.to_emails = to_emails or []
        self.subject_prefix = subject_prefix
        self.client = resend.Resend(api_key=api_key) if api_key else None
    
    def is_configured(self) -> bool:
        """Verifica se o notificador está configurado."""
        return all([self.client, self.from_email, self.to_emails])
    
    def send_notification(self, result: LoadResult, config: LoadConfig) -> bool:
        """Envia notificação por e-mail com o resultado da carga."""
        if not self.is_configured():
            logger.warning("Notificador de e-mail não configurado")
            return False
        
        try:
            status = "✅ SUCESSO" if result.success else "❌ FALHA"
            subject = f"{self.subject_prefix} {status} - Carga FIPE {config.mes_referencia:02d}/{config.ano_referencia}"
            
            html_content = self._build_email_html(result, config)
            
            for to_email in self.to_emails:
                self.client.emails.send({
                    "from": self.from_email,
                    "to": to_email,
                    "subject": subject,
                    "html": html_content
                })
            
            logger.info(f"Notificação enviada para {len(self.to_emails)} destinatário(s)")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao enviar notificação por e-mail: {str(e)}")
            return False
    
    def _build_email_html(self, result: LoadResult, config: LoadConfig) -> str:
        """Constrói o conteúdo HTML do e-mail."""
        status_color = "#28a745" if result.success else "#dc3545"
        status_text = "SUCESSO" if result.success else "FALHA"
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: {status_color}; color: white; padding: 20px; text-align: center; border-radius: 5px 5px 0 0; }}
                .content {{ background-color: #f8f9fa; padding: 20px; border: 1px solid #dee2e6; }}
                .footer {{ text-align: center; padding: 10px; color: #6c757d; font-size: 12px; }}
                table {{ width: 100%; border-collapse: collapse; margin: 15px 0; }}
                th, td {{ padding: 10px; text-align: left; border-bottom: 1px solid #dee2e6; }}
                th {{ background-color: #e9ecef; }}
                .error {{ color: #dc3545; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>{status_text} - Carga FIPE</h1>
                    <p>{config.mes_referencia:02d}/{config.ano_referencia}</p>
                </div>
                <div class="content">
                    <h2>Resumo da Carga</h2>
                    <table>
                        <tr><th>Métrica</th><th>Valor</th></tr>
                        <tr><td>Registros Processados</td><td>{result.records_processed:,}</td></tr>
                        <tr><td>Registros Inseridos</td><td>{result.records_inserted:,}</td></tr>
                        <tr><td>Registros Atualizados</td><td>{result.records_updated:,}</td></tr>
                        <tr><td>Registros com Erro</td><td>{result.records_failed:,}</td></tr>
                        <tr><td>Duração</td><td>{result.duration_seconds:.2f} segundos</td></tr>
                        <tr><td>Hash do Arquivo</td><td>{result.file_hash or 'N/A'}</td></tr>
                    </table>
        """
        
        if result.errors:
            html += "<h2>Erros Encontrados</h2><ul>"
            for error in result.errors[:10]:  # Limita a 10 erros
                html += f'<li class="error">{error}</li>'
            if len(result.errors) > 10:
                html += f'<li class="error">... e mais {len(result.errors) - 10} erro(s)</li>'
            html += "</ul>"
        
        html += f"""
                </div>
                <div class="footer">
                    <p>FIPE Loader - {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return html


# =============================================================================
# FIPE LOADER
# =============================================================================

class FipeLoader:
    """Loader principal para carga de dados FIPE."""
    
    # Mapeamento de colunas do Excel para o banco de dados
    COLUMN_MAPPING = {
        'Tipo': 'tipo',
        'Marca': 'marca',
        'Modelo': 'modelo',
        'Ano': 'ano',
        'FipeId': 'fipeid',
        'Combustivel': 'combustivel',
        'Valor': 'valor'
    }
    
    # Combustíveis válidos
    VALID_COMBUSTIVEIS = {'G', 'A', 'D', 'F', 'GN', 'E', 'H'}
    
    # Mapeamento de nomes de combustíveis para siglas
    COMBUSTIVEL_MAP = {
        'GASOLINA': 'G',
        'DIESEL': 'D',
        'FLEX': 'F',
        'HÍBRIDO': 'H',
        'HIBRIDO': 'H',
        'ELÉTRICO': 'E',
        'ELETRICO': 'E',
        'ÁLCOOL': 'A',
        'ALCOOL': 'A',
        'GÁS NATURAL': 'GN',
        'GAS NATURAL': 'GN'
    }
    
    def __init__(self, config: LoadConfig):
        self.config = config
        self.db_manager = DatabaseManager(config)
        self.email_notifier = EmailNotifier(
            api_key=config.resend_api_key,
            from_email=config.email_from,
            to_emails=config.email_to,
            subject_prefix=config.email_subject_prefix
        )
        self.result = LoadResult(
            success=False,
            records_processed=0,
            records_inserted=0,
            records_updated=0,
            records_failed=0,
            errors=[],
            start_time=datetime.now()
        )
    
    def run(self) -> LoadResult:
        """Executa o processo completo de carga."""
        logger.info(f"Iniciando carga FIPE - {self.config.mes_referencia:02d}/{self.config.ano_referencia}")
        logger.info(f"Arquivo: {self.config.file_path}")
        
        try:
            # Validação dos parâmetros
            self.config.validate()
            
            # Conexão com banco de dados
            self.db_manager.connect()
            
            # Processamento do arquivo
            df = self._read_excel_file()
            
            # Validação dos dados
            validation_report = self._validate_data(df)
            
            if validation_report.invalid_records > 0:
                logger.warning(f"{validation_report.invalid_records} registro(s) com problemas de validação")
            
            # Verificação de integridade referencial
            integrity_errors = self.db_manager.check_referential_integrity(df)
            if integrity_errors:
                for error in integrity_errors:
                    logger.error(f"Erro de integridade: {error}")
                raise ValidationError(f"Erros de integridade referencial: {integrity_errors}")
            
            # Carga dos dados
            if not self.config.dry_run:
                self._load_data(df)
            else:
                logger.info("MODO DRY RUN - Nenhuma alteração será feita no banco")
            
            # Finalização
            self.result.success = True
            logger.info("Carga finalizada com sucesso")
            
        except Exception as e:
            self.result.success = False
            error_msg = f"{type(e).__name__}: {str(e)}"
            self.result.errors.append(error_msg)
            logger.error(f"Erro durante a carga: {error_msg}")
            logger.error(traceback.format_exc())
            
        finally:
            # Fechamento da conexão
            self.db_manager.disconnect()
            
            # Finalização do resultado
            self.result.end_time = datetime.now()
            self.result.duration_seconds = (self.result.end_time - self.result.start_time).total_seconds()
            
            # Envio de notificação
            self.email_notifier.send_notification(self.result, self.config)
        
        return self.result
    
    def _read_excel_file(self) -> pd.DataFrame:
        """Lê e processa o arquivo Excel."""
        logger.info(f"Lendo arquivo Excel: {self.config.file_path}")
        
        try:
            # Calcula o hash do arquivo para auditoria
            with open(self.config.file_path, 'rb') as f:
                self.result.file_hash = hashlib.md5(f.read()).hexdigest()
            
            # Leitura do Excel
            df = pd.read_excel(
                self.config.file_path,
                dtype={
                    'FipeId': 'string',
                    'Ano': 'string',
                    'Valor': 'float64'
                }
            )
            
            logger.info(f"Arquivo lido com sucesso: {len(df)} registros")
            
            # Renomeia colunas para padrão snake_case
            df = df.rename(columns=self.COLUMN_MAPPING)
            
            # Validação de colunas obrigatórias
            required_columns = set(self.COLUMN_MAPPING.values())
            missing_columns = required_columns - set(df.columns)
            if missing_columns:
                raise FileProcessingError(f"Colunas obrigatórias ausentes: {missing_columns}")
            
            # Seleciona apenas colunas necessárias
            df = df[list(self.COLUMN_MAPPING.values())]
            
            # Tratamento de formato da coluna fipeid (remoção de hífen)
            df['fipeid'] = df['fipeid'].str.replace('-', '', regex=False)
            df['fipeid'] = pd.to_numeric(df['fipeid'], errors='coerce').astype('Int64')
            
            # Tratamento da coluna combustivel (mapear nomes para siglas)
            if 'combustivel' in df.columns:
                df['combustivel'] = df['combustivel'].astype(str).str.strip().str.upper()
                df['combustivel'] = df['combustivel'].map(lambda x: self.COMBUSTIVEL_MAP.get(x, x))
            
            # Remove linhas completamente vazias
            df = df.dropna(how='all')
            
            return df
            
        except pd.errors.EmptyDataError:
            raise FileProcessingError("Arquivo Excel está vazio")
        except pd.errors.ParserError as e:
            raise FileProcessingError(f"Erro ao parsear arquivo Excel: {str(e)}")
        except Exception as e:
            raise FileProcessingError(f"Erro ao ler arquivo: {str(e)}")
    
    def _validate_data(self, df: pd.DataFrame) -> ValidationReport:
        """Valida os dados do DataFrame."""
        logger.info("Validando dados...")
        
        validation_errors = []
        
        # Validação de valores nulos em campos obrigatórios
        required_fields = ['fipeid', 'marca', 'modelo', 'combustivel', 'valor']
        for field in required_fields:
            null_count = df[field].isna().sum()
            if null_count > 0:
                validation_errors.append({
                    'field': field,
                    'error': f'{null_count} valor(es) nulo(s)',
                    'type': 'null_value'
                })
        
        # Validação de códigos FIPE
        invalid_fipeids = df[~df['fipeid'].apply(lambda x: isinstance(x, (int, float)) and x > 0)]
        if len(invalid_fipeids) > 0:
            validation_errors.append({
                'field': 'fipeid',
                'error': f'{len(invalid_fipeids)} código(s) FIPE inválido(s)',
                'type': 'invalid_fipeid'
            })
        
        # Validação de combustíveis
        invalid_combustiveis = df[~df['combustivel'].isin(self.VALID_COMBUSTIVEIS)]
        if len(invalid_combustiveis) > 0:
            invalid_values = invalid_combustiveis['combustivel'].unique()
            validation_errors.append({
                'field': 'combustivel',
                'error': f'Valores inválidos: {invalid_values}',
                'type': 'invalid_combustivel'
            })
        
        # Validação de preços
        invalid_precos = df[(df['valor'] <= 0) | (df['valor'].isna())]
        if len(invalid_precos) > 0:
            validation_errors.append({
                'field': 'valor',
                'error': f'{len(invalid_precos)} preço(s) inválido(s)',
                'type': 'invalid_preco'
            })
        
        # Validação de anos
        def validate_ano(ano):
            if pd.isna(ano):
                return False
            val_str = str(ano).strip().upper()
            if val_str in ('0KM', 'ZERO KM'):
                return True
            try:
                ano_int = int(ano)
                return 1900 <= ano_int <= 2100
            except (ValueError, TypeError):
                return False
        
        invalid_anos = df[~df['ano'].apply(validate_ano)]
        if len(invalid_anos) > 0:
            validation_errors.append({
                'field': 'ano',
                'error': f'{len(invalid_anos)} ano(s) de fabricação inválido(s)',
                'type': 'invalid_ano'
            })
        
        # Registra erros no resultado
        for error in validation_errors:
            self.result.errors.append(f"{error['field']}: {error['error']}")
        
        valid_records = len(df) - len(invalid_fipeids) - len(invalid_combustiveis) - len(invalid_precos)
        
        report = ValidationReport(
            total_records=len(df),
            valid_records=max(0, valid_records),
            invalid_records=len(validation_errors),
            validation_errors=validation_errors
        )
        
        logger.info(f"Validação concluída: {report.valid_records}/{report.total_records} registros válidos")
        
        return report
    
    def _load_data(self, df: pd.DataFrame) -> None:
        """Carrega os dados no banco de dados."""
        logger.info("Iniciando carga no banco de dados...")
        
        # Prepara os dados
        df_prepared = self._prepare_data(df)
        
        # Carga em batch
        total_records = len(df_prepared)
        self.result.records_processed = total_records
        
        try:
            with self.db_manager.transaction():
                # UPSERT na tabela tb_fipe
                self._upsert_fipe(df_prepared)
                
                # UPSERT na tabela tb_fipe_historico
                self._upsert_historico(df_prepared)
                
        except Exception as e:
            raise DatabaseError(f"Erro durante a carga no banco: {str(e)}")
        
        logger.info(f"Carga concluída: {self.result.records_inserted} inseridos, {self.result.records_updated} atualizados")
    
    def _prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepara os dados para carga no banco."""
        df = df.copy()
        
        # Converte ano para inteiro (0Km ou Zero KM = 0)
        df['ano'] = df['ano'].apply(lambda x: 0 if str(x).strip().upper() in ('0KM', 'ZERO KM') else int(x))
        
        # Remove espaços em branco
        df['marca'] = df['marca'].str.strip()
        df['modelo'] = df['modelo'].str.strip()
        df['combustivel'] = df['combustivel'].str.strip().str.upper()
        
        # Remove duplicatas (mantém a última ocorrência)
        df = df.drop_duplicates(subset=['fipeid', 'ano', 'combustivel'], keep='last')
        
        return df
    
    def _upsert_fipe(self, df: pd.DataFrame) -> None:
        """Realiza UPSERT na tabela tb_fipe."""
        logger.info("Atualizando tabela tb_fipe...")
        
        # Prepara dados únicos para tb_fipe
        df_fipe = df[['fipeid', 'combustivel', 'marca', 'modelo']].drop_duplicates(subset=['fipeid', 'combustivel'], keep='last')
        
        # Busca tipos de veículo
        tipo_veiculo_map = {}
        try:
            result = self.db_manager.execute_query(
                "SELECT cd_fipe_tipo_veiculo, nm_fipe_tipo_veiculo FROM fenix.tb_fipe_tipo_veiculo"
            )
            tipo_veiculo_map = {row[1]: row[0] for row in result}
        except Exception:
            logger.warning("Não foi possível carregar tipos de veículo")
        
        # Prepara parâmetros para INSERT
        params_list = []
        for _, row in df_fipe.iterrows():
            cd_tipo = tipo_veiculo_map.get('Automóveis')  # Default
            params_list.append((
                int(row['fipeid']),
                row['combustivel'],
                row['marca'],
                row['modelo'],
                cd_tipo
            ))
        
        # Query de UPSERT
        upsert_query = """
            INSERT INTO fenix.tb_fipe 
                (cd_fipe, sg_fipe_combustivel, nm_fipe_marca, nm_fipe_modelo, cd_fipe_tipo_veiculo)
            VALUES %s
            ON CONFLICT (cd_fipe, sg_fipe_combustivel) 
            DO UPDATE SET
                nm_fipe_marca = EXCLUDED.nm_fipe_marca,
                nm_fipe_modelo = EXCLUDED.nm_fipe_modelo,
                dt_atualizacao = CURRENT_TIMESTAMP
        """
        
        # Executa em batches
        batch_size = self.config.batch_size
        total_inserted = 0
        
        for i in range(0, len(params_list), batch_size):
            batch = params_list[i:i + batch_size]
            rowcount = self.db_manager.execute_many(upsert_query, batch)
            total_inserted += rowcount
            logger.debug(f"Batch {i//batch_size + 1}: {rowcount} registros processados")
        
        self.result.records_inserted += total_inserted
        logger.info(f"tb_fipe atualizada: {total_inserted} registros")
    
    def _upsert_historico(self, df: pd.DataFrame) -> None:
        """Realiza UPSERT na tabela tb_fipe_historico."""
        logger.info("Atualizando tabela tb_fipe_historico...")
        
        # Prepara parâmetros para INSERT
        params_list = []
        for _, row in df.iterrows():
            params_list.append((
                int(row['fipeid']),
                row['combustivel'],
                int(row['ano']),
                self.config.mes_referencia,
                self.config.ano_referencia,
                float(row['valor'])
            ))
        
        # Query de UPSERT
        upsert_query = """
            INSERT INTO fenix.tb_fipe_historico 
                (cd_fipe, sg_fipe_combustivel, nr_fipe_ano_fabricacao, 
                 nr_fipe_mes_referencia, nr_fipe_ano_referencia, nr_fipe_preco)
            VALUES %s
            ON CONFLICT (cd_fipe, sg_fipe_combustivel, nr_fipe_ano_fabricacao, 
                         nr_fipe_mes_referencia, nr_fipe_ano_referencia)
            DO UPDATE SET
                nr_fipe_preco = EXCLUDED.nr_fipe_preco,
                dt_fipe_carga = CURRENT_TIMESTAMP
        """
        
        # Executa em batches
        batch_size = self.config.batch_size
        total_inserted = 0
        
        for i in range(0, len(params_list), batch_size):
            batch = params_list[i:i + batch_size]
            rowcount = self.db_manager.execute_many(upsert_query, batch)
            total_inserted += rowcount
            logger.debug(f"Batch {i//batch_size + 1}: {rowcount} registros processados")
        
        self.result.records_updated += total_inserted
        logger.info(f"tb_fipe_historico atualizada: {total_inserted} registros")


# =============================================================================
# API HANDLER (Para AWS Lambda)
# =============================================================================

def create_config_from_event(event: Dict[str, Any]) -> LoadConfig:
    """Cria configuração a partir do evento Lambda."""
    
    # Suporta tanto eventos diretos quanto eventos do API Gateway
    body = event.get('body', event)
    if isinstance(body, str):
        body = json.loads(body)
    
    # Parâmetros obrigatórios
    file_path = body.get('file_path') or os.environ.get('FIPE_FILE_PATH')
    mes_referencia = body.get('mes_referencia') or os.environ.get('FIPE_MES_REFERENCIA')
    ano_referencia = body.get('ano_referencia') or os.environ.get('FIPE_ANO_REFERENCIA')
    
    if not all([file_path, mes_referencia, ano_referencia]):
        raise ValidationError("Parâmetros obrigatórios: file_path, mes_referencia, ano_referencia")
    
    return LoadConfig(
        file_path=file_path,
        mes_referencia=int(mes_referencia),
        ano_referencia=int(ano_referencia),
        db_host=body.get('db_host') or os.environ.get('DB_HOST'),
        db_port=int(body.get('db_port') or os.environ.get('DB_PORT', 5432)),
        db_name=body.get('db_name') or os.environ.get('DB_NAME'),
        db_user=body.get('db_user') or os.environ.get('DB_USER'),
        db_password=body.get('db_password') or os.environ.get('DB_PASSWORD'),
        resend_api_key=body.get('resend_api_key') or os.environ.get('RESEND_API_KEY'),
        email_from=body.get('email_from') or os.environ.get('EMAIL_FROM'),
        email_to=body.get('email_to') or os.environ.get('EMAIL_TO', '').split(',') if os.environ.get('EMAIL_TO') else None,
        batch_size=int(body.get('batch_size') or os.environ.get('BATCH_SIZE', 1000)),
        dry_run=body.get('dry_run', False)
    )


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handler para AWS Lambda.
    
    Exemplo de evento:
    {
        "file_path": "/tmp/fipe_2025_09.xlsx",
        "mes_referencia": 9,
        "ano_referencia": 2025,
        "db_host": "seu-host.rds.amazonaws.com",
        "db_port": 5432,
        "db_name": "fenix",
        "db_user": "usuario",
        "db_password": "senha",
        "resend_api_key": "re_xxxxxxxx",
        "email_from": "noreply@suaempresa.com",
        "email_to": ["admin@suaempresa.com"],
        "batch_size": 1000,
        "dry_run": false
    }
    
    Ou usando variáveis de ambiente:
    {
        "file_path": "/tmp/fipe_2025_09.xlsx",
        "mes_referencia": 9,
        "ano_referencia": 2025
    }
    """
    try:
        # Cria configuração
        config = create_config_from_event(event)
        
        # Executa a carga
        loader = FipeLoader(config)
        result = loader.run()
        
        # Retorna resposta
        status_code = 200 if result.success else 500
        
        return {
            'statusCode': status_code,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps(result.to_dict(), default=str)
        }
        
    except ValidationError as e:
        logger.error(f"Erro de validação: {str(e)}")
        return {
            'statusCode': 400,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'error': 'ValidationError', 'message': str(e)})
        }
        
    except Exception as e:
        logger.error(f"Erro inesperado: {str(e)}")
        logger.error(traceback.format_exc())
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'error': 'InternalError', 'message': str(e)})
        }


# =============================================================================
# EXECUÇÃO LOCAL (Para testes)
# =============================================================================

if __name__ == "__main__":
    """Execução local para testes."""
    import argparse
    
    parser = argparse.ArgumentParser(description='FIPE Data Loader')
    parser.add_argument('--file', required=True, help='Caminho do arquivo Excel')
    parser.add_argument('--mes', type=int, required=True, help='Mês de referência (1-12)')
    parser.add_argument('--ano', type=int, required=True, help='Ano de referência')
    parser.add_argument('--db-host', default=os.environ.get('DB_HOST'), help='Host do banco de dados')
    parser.add_argument('--db-port', type=int, default=int(os.environ.get('DB_PORT', 5432)), help='Porta do banco')
    parser.add_argument('--db-name', default=os.environ.get('DB_NAME'), help='Nome do banco')
    parser.add_argument('--db-user', default=os.environ.get('DB_USER'), help='Usuário do banco')
    parser.add_argument('--db-password', default=os.environ.get('DB_PASSWORD'), help='Senha do banco')
    parser.add_argument('--resend-key', default=os.environ.get('RESEND_API_KEY'), help='API Key do Resend')
    parser.add_argument('--email-from', default=os.environ.get('EMAIL_FROM'), help='E-mail remetente')
    parser.add_argument('--email-to', default=os.environ.get('EMAIL_TO'), help='E-mail destinatário (separado por vírgula)')
    parser.add_argument('--batch-size', type=int, default=1000, help='Tamanho do batch')
    parser.add_argument('--dry-run', action='store_true', help='Executa sem fazer alterações')
    
    args = parser.parse_args()
    
    config = LoadConfig(
        file_path=args.file,
        mes_referencia=args.mes,
        ano_referencia=args.ano,
        db_host=args.db_host,
        db_port=args.db_port,
        db_name=args.db_name,
        db_user=args.db_user,
        db_password=args.db_password,
        resend_api_key=args.resend_key,
        email_from=args.email_from,
        email_to=args.email_to.split(',') if args.email_to else None,
        batch_size=args.batch_size,
        dry_run=args.dry_run
    )
    
    loader = FipeLoader(config)
    result = loader.run()
    
    print("\n" + "="*60)
    print("RESULTADO DA CARGA")
    print("="*60)
    print(json.dumps(result.to_dict(), indent=2, default=str))
    
    sys.exit(0 if result.success else 1)
