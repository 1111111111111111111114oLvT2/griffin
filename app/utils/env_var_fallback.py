import os
import json
from dotenv import load_dotenv

_ = load_dotenv()


_env_cache: dict[str, str | bool | None] = {}

_boto3_client = None


def get_env_var_with_fallback(
    secret_name: str = "", default_value: str | bool | None = None
) -> str | bool | None:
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

        value = json.loads(_boto3_client.get_secret(secret_name=secret_name))  # pyright: ignore[reportAny]
        result = value.get(secret_name, default_value)  # pyright: ignore[reportAny]
        _env_cache[secret_name] = result
        return result  # pyright: ignore[reportAny]
    except Exception as error:
        print(f"Error retrieving secret {secret_name}: {error}")
        _env_cache[secret_name] = default_value
        return default_value
