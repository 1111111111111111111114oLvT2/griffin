use reqwest::Method;
use reqwest::header::HeaderMap;
use serde::de::DeserializeOwned;

use crate::config::{GatewayConfig, ProxyType};
use crate::error::{GatewayError, Result};
use crate::proxy::{ProxyClient, mullvad::MullvadProxy, tor::TorProxy};

#[derive(Clone)]
pub struct GatewayClient {
    config: GatewayConfig,
    mullvad_proxy: MullvadProxy,
    tor_proxy: TorProxy,
}

impl GatewayClient {
    pub fn new(config: GatewayConfig) -> Self {
        let mullvad_proxy = MullvadProxy::new(
            config.proxy.mullvad_socks_port,
            config.timeout_seconds,
            config.user_agent.clone(),
        );

        let tor_proxy = TorProxy::new(
            config.proxy.tor_port.unwrap_or(9050),
            config.timeout_seconds,
            config.user_agent.clone(),
        );

        Self {
            config,
            mullvad_proxy,
            tor_proxy,
        }
    }

    // Create a new client with default configuration
    pub fn with_default_config() -> Self {
        Self::new(GatewayConfig::default())
    }

    fn get_proxy(&self, proxy_type: Option<ProxyType>) -> &dyn ProxyClient {
        match proxy_type.unwrap_or(self.config.proxy.proxy_type.clone()) {
            ProxyType::Mullvad => &self.mullvad_proxy,
            ProxyType::Tor => &self.tor_proxy,
        }
    }

    pub async fn request(
        &self,
        method: Method,
        url: &str,
        headers: Option<HeaderMap>,
        body: Option<Vec<u8>>,
        proxy_type: Option<ProxyType>,
    ) -> Result<reqwest::Response> {
        let proxy = self.get_proxy(proxy_type);

        let mut attempts = 0;
        let mut last_error = None;

        while attempts < self.config.max_retries {
            match proxy
                .make_request(method.clone(), url, headers.clone(), body.clone())
                .await
            {
                Ok(response) => return Ok(response),
                Err(e) => {
                    last_error = Some(e);
                    attempts += 1;
                    if attempts < self.config.max_retries {
                        tokio::time::sleep(tokio::time::Duration::from_millis(
                            self.config.retry_delay_ms,
                        ))
                        .await;
                    }
                }
            }
        }

        Err(last_error.unwrap())
    }

    // Convenience methods for common HTTP methods
    pub async fn get(
        &self,
        url: &str,
        headers: Option<HeaderMap>,
        proxy_type: Option<ProxyType>,
    ) -> Result<reqwest::Response> {
        self.request(Method::GET, url, headers, None, proxy_type)
            .await
    }

    pub async fn get_json<T>(
        &self,
        url: &str,
        headers: Option<HeaderMap>,
        proxy_type: Option<ProxyType>,
    ) -> Result<T>
    where
        T: DeserializeOwned,
    {
        let response = self.get(url, headers, proxy_type).await?;

        if !response.status().is_success() {
            return Err(GatewayError::ResponseError(format!(
                "HTTP {} - {}",
                response.status(),
                response
                    .text()
                    .await
                    .unwrap_or_else(|_| "No response text".to_string())
            )));
        }

        response.json::<T>().await.map_err(GatewayError::from)
    }

    pub async fn post(
        &self,
        url: &str,
        headers: Option<HeaderMap>,
        body: Option<Vec<u8>>,
        proxy_type: Option<ProxyType>,
    ) -> Result<reqwest::Response> {
        self.request(Method::POST, url, headers, body, proxy_type)
            .await
    }

    pub async fn post_json<T, U>(
        &self,
        url: &str,
        headers: Option<HeaderMap>,
        body: &T,
        proxy_type: Option<ProxyType>,
    ) -> Result<U>
    where
        T: serde::Serialize,
        U: DeserializeOwned,
    {
        let body = serde_json::to_vec(body).map_err(GatewayError::from)?;
        let mut headers = headers.unwrap_or_default();
        headers.insert(
            reqwest::header::CONTENT_TYPE,
            "application/json".parse().unwrap(),
        );

        let response = self
            .post(url, Some(headers), Some(body), proxy_type)
            .await?;

        if !response.status().is_success() {
            return Err(GatewayError::ResponseError(format!(
                "HTTP {} - {}",
                response.status(),
                response
                    .text()
                    .await
                    .unwrap_or_else(|_| "No response text".to_string())
            )));
        }

        response.json::<U>().await.map_err(GatewayError::from)
    }

    // Proxy-specific methods
    pub async fn check_proxy(&self, proxy_type: Option<ProxyType>) -> Result<bool> {
        self.get_proxy(proxy_type).check_connection().await
    }

    pub async fn get_current_ip(&self, proxy_type: Option<ProxyType>) -> Result<String> {
        self.get_proxy(proxy_type).get_ip().await
    }
}

// Implement Default trait properly
impl Default for GatewayClient {
    fn default() -> Self {
        Self::new(GatewayConfig::default())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_client_creation() {
        let client = GatewayClient::default();
        assert!(client.config.timeout_seconds > 0);
    }

    #[tokio::test]
    async fn test_proxy_selection() {
        let client = GatewayClient::default();

        let mullvad = client.get_proxy(Some(ProxyType::Mullvad));
        let tor = client.get_proxy(Some(ProxyType::Tor));

        // Just verify we get different types - actual proxy testing requires live servers
        assert!(!std::ptr::eq(mullvad as *const _, tor as *const _));
    }
}
