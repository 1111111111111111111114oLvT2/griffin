import requests

class PublicIPFetcher:
    def __init__(
        self,
        api_url: str = "https://api.ipify.org?format=json"
    ) -> None:
        self.api_url = api_url

    def get_public_ip(self) -> str | None:
        try:
            response = requests.get(self.api_url)
            response.raise_for_status()
            return response.json().get("ip")
        except requests.RequestException as e:
            print(f"Error getting IP: {e}")


if __name__ == "__main__":
    ip_fetcher = PublicIPFetcher()
    client_ip = ip_fetcher.get_public_ip()

    if client_ip:
        print(f"Your public IP is: {client_ip}")
