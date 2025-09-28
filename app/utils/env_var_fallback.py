from typing import Optional, Dict, Any
import os
import json
from dotenv import load_dotenv

load_dotenv()


_env_cache: Dict[str, Any] = {}

_boto3_client = None


def get_env_var_with_fallback(
    secret_name: str = "", default_value: Optional[str | bool | None] = None
) -> Optional[str | bool]:
    """
    Gets environment variable value with fallback to AWS Secrets Manager.
    First checks the cache, then the .env file, and if not found, retrieves it from AWS.
    """
    global _boto3_client, _env_cache

    if secret_name in _env_cache:
        return _env_cache[secret_name]

    env_value = os.getenv(secret_name)
    if env_value is not None and env_value.strip():
        _env_cache[secret_name] = env_value
        return env_value

    if os.environ.get("GRIFFIN_ENVIRONMENT", None) == "local":
        _env_cache[secret_name] = default_value
        return default_value

    try:
        if _boto3_client is None:
            from services.boto3_client import Boto3Client

            _boto3_client = Boto3Client()

        value = json.loads(_boto3_client.get_secret(secret_name=secret_name))
        result = value.get(secret_name, default_value)
        _env_cache[secret_name] = result
        print(f"Retrieved secret {secret_name} from AWS Secrets Manager")
        return result
    except Exception as error:
        print(f"Error retrieving secret {secret_name}: {error}")
        _env_cache[secret_name] = default_value
        return default_value
