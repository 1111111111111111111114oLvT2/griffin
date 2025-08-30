import os
from .config import *
from .logger import Logger

# Get log configuration from the config module
config_obj = config[os.environ.get('FLASK_ENV', 'default')]()
log = Logger(
    lvl=config_obj.LOG_CONFIG["lvl"],
    filepath=config_obj.LOG_CONFIG["filepath"],
    terminal_level=config_obj.LOG_CONFIG["terminal_level"]
)
