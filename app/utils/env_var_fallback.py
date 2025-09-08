from typing import Optional, Dict, Any
import os
import json
from dotenv import load_dotenv

load_dotenv()


_env_cache: Dict[str, Any] = {}

_boto3_client = None

def get_env_var_with_fallback(
    secret_name: str = "",
    default_value: Optional[
        str | bool | None
    ] = None
) -> Optional[str | bool | None]:
    """
    Obtém valor de variável de ambiente com fallback para AWS Secrets Manager.
    Primeiro verifica no cache, depois no .env e, se não encontrar, busca no AWS.
    """
    global _boto3_client, _env_cache

    if secret_name in _env_cache:
        return _env_cache[secret_name]

    env_value = os.getenv(secret_name)
    if env_value is not None and env_value.strip():
        _env_cache[secret_name] = env_value
        return env_value

    if os.environ.get('ENVIRONMENT', None) == 'local':
        _env_cache[secret_name] = default_value
        return default_value

    try:
        if _boto3_client is None:
            from services import Boto3Client
            _boto3_client = Boto3Client()

        value = json.loads(_boto3_client.get_secret(secret_name=secret_name))
        result = value.get(secret_name, default_value)
        _env_cache[secret_name] = result
        return result
    except Exception:
        _env_cache[secret_name] = default_value
        return default_value
