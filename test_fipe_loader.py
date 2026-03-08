"""
================================================================================
TESTES UNITÁRIOS - FIPE DATA LOADER
================================================================================
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
from datetime import datetime

from fipe_loader import (
    FipeLoader, LoadConfig, LoadResult, ValidationReport,
    ValidationError, DatabaseError, FileProcessingError,
    DatabaseManager, EmailNotifier
)


class TestLoadConfig(unittest.TestCase):
    """Testes para a classe LoadConfig."""
    
    def setUp(self):
        self.valid_config = {
            'file_path': '/tmp/test.xlsx',
            'mes_referencia': 9,
            'ano_referencia': 2025,
            'db_host': 'localhost',
            'db_port': 5432,
            'db_name': 'fenix',
            'db_user': 'user',
            'db_password': 'pass'
        }
    
    def test_valid_config(self):
        """Testa configuração válida."""
        config = LoadConfig(**self.valid_config)
        config.validate()
        self.assertEqual(config.mes_referencia, 9)
        self.assertEqual(config.ano_referencia, 2025)
    
    def test_invalid_file_path(self):
        """Testa arquivo inexistente."""
        config = LoadConfig(**{**self.valid_config, 'file_path': '/nonexistent/file.xlsx'})
        with self.assertRaises(ValidationError):
            config.validate()
    
    def test_invalid_mes(self):
        """Testa mês inválido."""
        config = LoadConfig(**{**self.valid_config, 'mes_referencia': 13})
        with self.assertRaises(ValidationError):
            config.validate()
    
    def test_invalid_ano(self):
        """Testa ano inválido."""
        config = LoadConfig(**{**self.valid_config, 'ano_referencia': 1800})
        with self.assertRaises(ValidationError):
            config.validate()


class TestValidationReport(unittest.TestCase):
    """Testes para a classe ValidationReport."""
    
    def test_to_dict(self):
        """Testa conversão para dicionário."""
        report = ValidationReport(
            total_records=100,
            valid_records=95,
            invalid_records=5,
            validation_errors=[{'field': 'test', 'error': 'error'}]
        )
        result = report.to_dict()
        self.assertEqual(result['total_records'], 100)
        self.assertEqual(result['valid_records'], 95)


class TestDatabaseManager(unittest.TestCase):
    """Testes para a classe DatabaseManager."""
    
    def setUp(self):
        self.config = Mock()
        self.config.db_host = 'localhost'
        self.config.db_port = 5432
        self.config.db_name = 'fenix'
        self.config.db_user = 'user'
        self.config.db_password = 'pass'
    
    @patch('fipe_loader.psycopg2.connect')
    def test_connect_success(self, mock_connect):
        """Testa conexão bem-sucedida."""
        mock_connect.return_value = MagicMock()
        db = DatabaseManager(self.config)
        db.connect()
        self.assertIsNotNone(db.connection)
        mock_connect.assert_called_once()
    
    @patch('fipe_loader.psycopg2.connect')
    def test_connect_failure(self, mock_connect):
        """Testa falha na conexão."""
        from psycopg2 import OperationalError
        mock_connect.side_effect = OperationalError("Connection refused")
        db = DatabaseManager(self.config)
        with self.assertRaises(DatabaseError):
            db.connect()


class TestEmailNotifier(unittest.TestCase):
    """Testes para a classe EmailNotifier."""
    
    def setUp(self):
        self.notifier = EmailNotifier(
            api_key='test_key',
            from_email='from@test.com',
            to_emails=['to@test.com']
        )
    
    def test_is_configured_true(self):
        """Testa se está configurado."""
        self.assertTrue(self.notifier.is_configured())
    
    def test_is_configured_false(self):
        """Testa quando não está configurado."""
        notifier = EmailNotifier(api_key=None, from_email=None, to_emails=None)
        self.assertFalse(notifier.is_configured())
    
    @patch('fipe_loader.Resend')
    def test_send_notification_success(self, mock_resend_class):
        """Testa envio de notificação bem-sucedido."""
        mock_client = MagicMock()
        mock_resend_class.return_value = mock_client
        
        result = Mock()
        result.success = True
        result.records_processed = 100
        result.records_inserted = 50
        result.records_updated = 50
        result.records_failed = 0
        result.errors = []
        result.start_time = datetime.now()
        result.end_time = datetime.now()
        result.duration_seconds = 10.0
        result.file_hash = 'abc123'
        
        config = Mock()
        config.mes_referencia = 9
        config.ano_referencia = 2025
        
        success = self.notifier.send_notification(result, config)
        self.assertTrue(success)


class TestFipeLoader(unittest.TestCase):
    """Testes para a classe FipeLoader."""
    
    def setUp(self):
        self.config = LoadConfig(
            file_path='/tmp/test.xlsx',
            mes_referencia=9,
            ano_referencia=2025,
            db_host='localhost',
            db_port=5432,
            db_name='fenix',
            db_user='user',
            db_password='pass',
            dry_run=True
        )
    
    @patch('fipe_loader.pd.read_excel')
    @patch.object(DatabaseManager, 'connect')
    @patch.object(DatabaseManager, 'disconnect')
    def test_read_excel_file(self, mock_disconnect, mock_connect, mock_read_excel):
        """Testa leitura do arquivo Excel."""
        # Mock do DataFrame
        df = pd.DataFrame({
            'Tipo': ['Automóveis'],
            'Marca': ['Fiat'],
            'Modelo': ['Uno'],
            'Ano': [2020],
            'FipeId': [12345],
            'Combustivel': ['G'],
            'Valor': [50000.00]
        })
        mock_read_excel.return_value = df
        
        loader = FipeLoader(self.config)
        result_df = loader._read_excel_file()
        
        self.assertEqual(len(result_df), 1)
        self.assertIn('fipeid', result_df.columns)
        self.assertIn('marca', result_df.columns)
    
    def test_validate_data_valid(self):
        """Testa validação de dados válidos."""
        df = pd.DataFrame({
            'fipeid': [12345],
            'marca': ['Fiat'],
            'modelo': ['Uno'],
            'ano': [2020],
            'combustivel': ['G'],
            'valor': [50000.00]
        })
        
        loader = FipeLoader(self.config)
        report = loader._validate_data(df)
        
        self.assertEqual(report.total_records, 1)
        self.assertEqual(report.valid_records, 1)
    
    def test_validate_data_invalid_combustivel(self):
        """Testa validação de combustível inválido."""
        df = pd.DataFrame({
            'fipeid': [12345],
            'marca': ['Fiat'],
            'modelo': ['Uno'],
            'ano': [2020],
            'combustivel': ['X'],  # Inválido
            'valor': [50000.00]
        })
        
        loader = FipeLoader(self.config)
        report = loader._validate_data(df)
        
        self.assertGreater(report.invalid_records, 0)
    
    def test_validate_data_null_values(self):
        """Testa validação de valores nulos."""
        df = pd.DataFrame({
            'fipeid': [None],
            'marca': ['Fiat'],
            'modelo': ['Uno'],
            'ano': [2020],
            'combustivel': ['G'],
            'valor': [50000.00]
        })
        
        loader = FipeLoader(self.config)
        report = loader._validate_data(df)
        
        self.assertGreater(report.invalid_records, 0)
    
    def test_prepare_data(self):
        """Testa preparação dos dados."""
        df = pd.DataFrame({
            'fipeid': [12345],
            'marca': [' Fiat '],  # Com espaços
            'modelo': [' Uno '],
            'ano': ['0Km'],  # Formato especial
            'combustivel': ['g'],  # Minúsculo
            'valor': [50000.00]
        })
        
        loader = FipeLoader(self.config)
        result = loader._prepare_data(df)
        
        self.assertEqual(result['marca'].iloc[0], 'Fiat')
        self.assertEqual(result['combustivel'].iloc[0], 'G')
        self.assertEqual(result['ano'].iloc[0], 0)


class TestLambdaHandler(unittest.TestCase):
    """Testes para o handler da Lambda."""
    
    @patch('fipe_loader.FipeLoader')
    @patch('fipe_loader.LoadConfig')
    def test_lambda_handler_success(self, mock_config_class, mock_loader_class):
        """Testa handler com sucesso."""
        mock_result = Mock()
        mock_result.success = True
        mock_result.to_dict.return_value = {'success': True}
        
        mock_loader = Mock()
        mock_loader.run.return_value = mock_result
        mock_loader_class.return_value = mock_loader
        
        event = {
            'file_path': '/tmp/test.xlsx',
            'mes_referencia': 9,
            'ano_referencia': 2025
        }
        
        from fipe_loader import lambda_handler
        response = lambda_handler(event, None)
        
        self.assertEqual(response['statusCode'], 200)
    
    def test_lambda_handler_validation_error(self):
        """Testa handler com erro de validação."""
        event = {
            'file_path': '/nonexistent/file.xlsx',
            'mes_referencia': 9,
            'ano_referencia': 2025
        }
        
        from fipe_loader import lambda_handler
        response = lambda_handler(event, None)
        
        self.assertEqual(response['statusCode'], 400)


class TestColumnMapping(unittest.TestCase):
    """Testes para o mapeamento de colunas."""
    
    def test_column_mapping_complete(self):
        """Testa se todas as colunas necessárias estão mapeadas."""
        from fipe_loader import FipeLoader
        
        required_columns = {'Tipo', 'Marca', 'Modelo', 'Ano', 'FipeId', 'Combustivel', 'Valor'}
        mapped_columns = set(FipeLoader.COLUMN_MAPPING.keys())
        
        self.assertEqual(required_columns, mapped_columns)


class TestValidCombustiveis(unittest.TestCase):
    """Testes para combustíveis válidos."""
    
    def test_valid_combustiveis(self):
        """Testa se todos os combustíveis esperados estão presentes."""
        from fipe_loader import FipeLoader
        
        expected = {'G', 'A', 'D', 'F', 'GN', 'E', 'H'}
        self.assertEqual(FipeLoader.VALID_COMBUSTIVEIS, expected)


if __name__ == '__main__':
    unittest.main()
