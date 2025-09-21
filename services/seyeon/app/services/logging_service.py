"""
Serviço de logging para a aplicação
"""
import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler


class LoggingService:
    """Serviço para configurar logging da aplicação"""
    
    @staticmethod
    def setup_logging(app=None, log_level=logging.INFO):
        """
        Configura o sistema de logging
        
        Args:
            app: Instância da aplicação Flask
            log_level: Nível de logging
        """
        # Criar diretório de logs se não existir
        log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), '..', 'logs')
        os.makedirs(log_dir, exist_ok=True)
        
        # Configurar formato de log
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        date_format = '%Y-%m-%d %H:%M:%S'
        
        # Configurar logging básico
        logging.basicConfig(
            level=log_level,
            format=log_format,
            datefmt=date_format
        )
        
        # Configurar handler para arquivo
        log_file = os.path.join(log_dir, 'trading_strategy.log')
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(logging.Formatter(log_format, date_format))
        
        # Configurar handler para console
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(logging.Formatter(log_format, date_format))
        
        # Aplicar handlers aos loggers
        root_logger = logging.getLogger()
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)
        
        # Configurar loggers específicos
        trading_logger = logging.getLogger('trading_strategy')
        trading_logger.setLevel(log_level)
        
        api_logger = logging.getLogger('api')
        api_logger.setLevel(log_level)
        
        # Se app Flask foi fornecido, configurar logging da aplicação
        if app:
            app.logger.addHandler(file_handler)
            app.logger.addHandler(console_handler)
            app.logger.setLevel(log_level)
        
        logging.info("Sistema de logging configurado")
        return root_logger
