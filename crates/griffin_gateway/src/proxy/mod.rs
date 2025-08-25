use async_trait::async_trait;
use reqwest::{Client, Response, header::HeaderMap};

use crate::error::Result;

pub mod mullvad;
pub mod tor;

#[async_trait]
pub trait ProxyClient: Send + Sync {
    /// Get a configured HTTP client
    async fn get_client(&self) -> Result<Client> {
        self.get_client_for_server(None).await
    }

    /// Get a configured HTTP client for a specific server
    async fn get_client_for_server(&self, server: Option<&str>) -> Result<Client>;

    /// Make a proxied HTTP request
    async fn make_request(
        &self,
        method: reqwest::Method,
        url: &str,
        headers: Option<HeaderMap>,
        body: Option<Vec<u8>>,
    ) -> Result<Response>;

    /// Check if the proxy is available
    async fn check_connection(&self) -> Result<bool>;

    /// Get current IP address through the proxy
    async fn get_ip(&self) -> Result<String> {
        let response = self
            .make_request(
                reqwest::Method::GET,
                "https://api.iplocation.net/?cmd=get-ip",
                None,
                None,
            )
            .await?;

        if !response.status().is_success() {
            return Err(crate::error::GatewayError::ResponseError(format!(
                "Failed to get IP: {}",
                response.status()
            )));
        }

        let json: serde_json::Value = response.json().await?;
        json.get("ip")
            .and_then(|ip| ip.as_str())
            .map(String::from)
            .ok_or_else(|| {
                crate::error::GatewayError::ResponseError("IP not found in response".to_string())
            })
    }
}
