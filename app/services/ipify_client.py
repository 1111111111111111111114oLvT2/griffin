import requests
import json
from griffin.logger import setup_logger
from utils.env_var_fallback import get_env_var_with_fallback

logger = setup_logger(__name__)


class PublicIPFetcher:
    def __init__(self) -> None:
        self.gateway_url: str = str(
            get_env_var_with_fallback(
                secret_name="GRIFFIN_GATEWAY_URL", default_value=""
            )
        )
        self.ipify_base_url: str = "https://api.ipify.org?format=json"

    def get_public_ip(self) -> str | None:
        try:
            payload = {
                "url": self.ipify_base_url,
                "method": "GET",
                "proxy_type": "mullvad",
            }
            response = requests.post(self.gateway_url, json=payload)

            if response.ok:
                return (json.loads(response.json().get("body", None))).get("ip", None)
            else:
                logger.error(
                    f"Error getting IP: {response.status_code} {response.text}"
                )
        except requests.RequestException as e:
            logger.error(f"Error getting IP: {e}")


if __name__ == "__main__":
    # RUST_LOG=info ./crates/griffin_gateway/release/griffin-gateway

    ip_fetcher = PublicIPFetcher()
    client_ip = ip_fetcher.get_public_ip()

    logger.info(f"Your public IP is: {client_ip}")
