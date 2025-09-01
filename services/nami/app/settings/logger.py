import logging
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Any, Callable, Optional, Union, cast


def create_folder_if_not_exists(filepath):
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    if not path.exists():
        path.touch()


class Logger:

    CRITICAL = 50
    FATAL = CRITICAL
    ERROR = 40
    WARNING = 30
    WARN = WARNING
    INFO = 20   
    DEBUG = 10
    NOTSET = 0

    DEFAULT_LOG_PATH = './logs/log.log'

    def __init__(
        self,
        lvl: Union[int, str] = INFO,
        filepath: str = DEFAULT_LOG_PATH,
        encoding: str = 'utf-8',
        terminal_level: Optional[Union[int, str]] = None,
    ):
        self.logging = logging
        terminal_level = terminal_level if terminal_level else lvl
        create_folder_if_not_exists(filepath)
        file_handler = TimedRotatingFileHandler(
            filename=filepath,
            backupCount=3365,
            encoding=encoding,
            when='midnight',
        )
        file_handler.setLevel(cast(Union[int, str], lvl))
        file_handler.setFormatter(
            logging.Formatter(
                '%(asctime)s - [%(filename)s:%(lineno)d] - %(levelname)s - %(message)s'
            )
        )
        terminal_handler = logging.StreamHandler()
        terminal_handler.setLevel(cast(Union[int, str], terminal_level or lvl))
        self.logging.basicConfig(
            level=cast(Union[int, str], terminal_level or lvl),
            format='* %(levelname)-8s :%(message)s',
            encoding=encoding,
            handlers=[file_handler, terminal_handler],
        )

    def log(self, msg, lvl: Union[int, str] = INFO):
        level = (
            lvl if isinstance(lvl, int) else getattr(logging, lvl)
            if isinstance(lvl, str) and hasattr(logging, lvl) else self.INFO
        )
        return self.logging.log(level, msg)

    def debug(self, msg: str, *args):
        return self.logging.debug(msg, *args)

    def warn(self, msg: str, *args):
        return self.logging.warning(msg, *args)

    def warning(self, msg: str, *args):
        return self.logging.warning(msg, *args)

    def info(self, msg: str, *args):
        return self.logging.info(msg, *args)

    def critical(self, msg: str, *args):
        return self.logging.critical(msg, *args)

    def error(self, msg: str, *args):
        return self.logging.error(msg, *args)

    def log_func(self, arg: str = ''):
        def decorator(func: Callable) -> Any:
            def wrapper(*args, **kwargs):
                base_msg = (
                    f'[{arg}.{func.__name__}]'
                    if isinstance(arg, str)
                    else f'[{func.__name__}]'
                )
                try:
                    self.info(f'{base_msg} Started at: "{datetime.now()}"')
                    self.info(
                        f'{base_msg} Function arguments: {args=} {kwargs=}'
                    )
                    res = func(*args, **kwargs)
                    self.info(f'{base_msg} Function result: {res!r}')
                    self.info(f'{base_msg} Finished at: "{datetime.now()}"')
                    return res
                except Exception as er:
                    self.error(f'{base_msg} Error details: {er}')
                    raise er
            return wrapper

        if callable(arg):
            return decorator(arg)
        return decorator
