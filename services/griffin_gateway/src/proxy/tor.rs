use async_trait::async_trait;
use reqwest::{Client, Proxy, Response, header::HeaderMap};
use std::time::Duration;

use super::ProxyClient;
use crate::error::{GatewayError, Result};

#[derive(Clone, Debug)]
pub struct TorProxy {
    port: u16,
    timeout_seconds: u64,
    user_agent: Option<String>,
}

impl TorProxy {
    pub fn new(port: u16, timeout_seconds: u64, user_agent: Option<String>) -> Self {
        Self {
            port,
            timeout_seconds,
            user_agent,
        }
    }

    fn build_proxy_url(&self) -> String {
        format!("socks5h://127.0.0.1:{}", self.port)
    }

    /// Check if Tor SOCKS proxy is listening on the configured port
    async fn check_tor_running(&self) -> Result<bool> {
        use std::time::Duration;
        use tokio::net::TcpStream;
        use tokio::time::timeout;

        // Try to connect to the Tor SOCKS proxy port
        match timeout(
            Duration::from_secs(2),
            TcpStream::connect(format!("127.0.0.1:{}", self.port)),
        )
        .await
        {
            Ok(Ok(_)) => {
                tracing::info!("Tor SOCKS proxy is available on port {}", self.port);
                Ok(true)
            }
            Ok(Err(e)) => {
                tracing::warn!(
                    "Failed to connect to Tor SOCKS proxy on port {}: {}",
                    self.port,
                    e
                );
                Ok(false)
            }
            Err(_) => {
                tracing::warn!(
                    "Connection to Tor SOCKS proxy on port {} timed out",
                    self.port
                );
                Ok(false)
            }
        }
    }
}

#[async_trait]
impl ProxyClient for TorProxy {
    async fn get_client_for_server(&self, _server: Option<&str>) -> Result<Client> {
        // First check if Tor is running
        if !self.check_tor_running().await? {
            return Err(GatewayError::TorError(
                "Tor SOCKS proxy is not running. Make sure Tor is installed and active."
                    .to_string(),
            ));
        }

        let proxy_url = self.build_proxy_url();
        tracing::info!("Using Tor proxy: {}", proxy_url);

        let proxy = Proxy::all(&proxy_url).map_err(|e| {
            GatewayError::ProxyConfigError(format!("Failed to create Tor proxy: {}", e))
        })?;

        let mut builder = Client::builder()
            .proxy(proxy)
            .timeout(Duration::from_secs(self.timeout_seconds));

        // Add user agent if specified
        if let Some(user_agent) = &self.user_agent {
            builder = builder.user_agent(user_agent);
        }

        builder.build().map_err(GatewayError::from)
    }

    async fn make_request(
        &self,
        method: reqwest::Method,
        url: &str,
        headers: Option<HeaderMap>,
        body: Option<Vec<u8>>,
    ) -> Result<Response> {
        let client = self.get_client().await?;
        let mut request = client.request(method, url);

        if let Some(headers) = headers {
            request = request.headers(headers);
        }

        if let Some(body) = body {
            request = request.body(body);
        }

        request.send().await.map_err(GatewayError::RequestError)
    }

    async fn check_connection(&self) -> Result<bool> {
        // First check if Tor is running locally
        if !self.check_tor_running().await? {
            return Err(GatewayError::TorError(
                "Tor SOCKS proxy is not running. Please install Tor and start the service."
                    .to_string(),
            ));
        }

        tracing::info!("Checking Tor connection...");

        // Create client and check if Tor is working properly
        let client = match self.get_client().await {
            Ok(client) => client,
            Err(e) => {
                tracing::error!("Failed to create Tor client: {}", e);
                return Err(GatewayError::TorError(format!(
                    "Failed to create Tor client: {}",
                    e
                )));
            }
        };

        // Try to connect to Tor Project's check service
        let response = match client
            .get("https://check.torproject.org/api/ip")
            .timeout(Duration::from_secs(self.timeout_seconds))
            .send()
            .await
        {
            Ok(response) => response,
            Err(e) => {
                tracing::warn!("Failed to connect to Tor check service: {}", e);
                return Ok(false);
            }
        };

        // Check if response is successful
        if !response.status().is_success() {
            tracing::warn!("Tor check service returned error: {}", response.status());
            return Ok(false);
        }

        // Parse response JSON
        match response.json::<serde_json::Value>().await {
            Ok(json) => {
                if let Some(is_tor) = json.get("IsTor").and_then(|v| v.as_bool()) {
                    if is_tor {
                        tracing::info!("Successfully connected through Tor");
                    } else {
                        tracing::warn!("Connected to Tor check service, but not using Tor");
                    }
                    Ok(is_tor)
                } else {
                    tracing::warn!("Invalid response from Tor check service");
                    Ok(false)
                }
            }
            Err(e) => {
                tracing::warn!("Failed to parse Tor check response: {}", e);
                Ok(false)
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_proxy_url_building() {
        let proxy = TorProxy::new(9050, 30, None);
        let url = proxy.build_proxy_url();
        assert_eq!(url, "socks5h://127.0.0.1:9050");
    }

    #[tokio::test]
    #[ignore] // Ignore by default since it requires a live Tor SOCKS proxy on port 9050
    async fn test_client_creation() {
        let proxy = TorProxy::new(9050, 30, Some("Test-Agent".to_string()));
        let client = proxy.get_client().await;
        assert!(client.is_ok());
    }
}
