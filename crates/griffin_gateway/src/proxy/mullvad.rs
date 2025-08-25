use async_trait::async_trait;
use rand::prelude::*;
use reqwest::{Client, Proxy, Response, header::HeaderMap};
use std::collections::HashSet;
use std::sync::Arc;
use std::time::Duration;
use tokio::sync::RwLock;
use tracing::{error, info};

use super::ProxyClient;
use crate::error::{GatewayError, Result};

#[derive(Clone, Debug)]
pub struct MullvadProxy {
    socks_port: u16,
    timeout_seconds: u64,
    user_agent: Option<String>,
    servers: Arc<RwLock<Vec<String>>>,
}

impl MullvadProxy {
    pub fn new(socks_port: u16, timeout_seconds: u64, user_agent: Option<String>) -> Self {
        let proxy = Self {
            socks_port,
            timeout_seconds,
            user_agent,
            servers: Arc::new(RwLock::new(Vec::new())),
        };

        // Start a background task to refresh server list
        let servers_clone = proxy.servers.clone();
        tokio::spawn(async move {
            Self::refresh_server_list_periodically(servers_clone).await;
        });

        proxy
    }

    /// Fetch Mullvad servers from API
    async fn fetch_servers() -> Result<Vec<String>> {
        let client = Client::builder()
            .timeout(Duration::from_secs(10))
            .build()
            .map_err(GatewayError::from)?;

        let response = client
            .get("https://api.mullvad.net/www/relays/wireguard/")
            .send()
            .await
            .map_err(|e| {
                GatewayError::NetworkError(format!("Failed to fetch Mullvad servers: {}", e))
            })?;

        if !response.status().is_success() {
            return Err(GatewayError::NetworkError(format!(
                "Failed to fetch Mullvad servers: HTTP {}",
                response.status()
            )));
        }

        let data: serde_json::Value = response.json().await.map_err(GatewayError::from)?;

        let mut servers = HashSet::new();

        if let Some(array) = data.as_array() {
            for server in array {
                if let Some(socks_name) = server.get("socks_name").and_then(|n| n.as_str()) {
                    servers.insert(socks_name.to_string());
                }
            }
        }

        if servers.is_empty() {
            return Err(GatewayError::NoProxyAvailable);
        }

        info!("Fetched {} Mullvad SOCKS5 servers", servers.len());
        Ok(servers.into_iter().collect())
    }

    /// Periodically refresh the server list
    async fn refresh_server_list_periodically(servers: Arc<RwLock<Vec<String>>>) {
        loop {
            match Self::fetch_servers().await {
                Ok(fetched_servers) => {
                    let mut servers_write = servers.write().await;
                    *servers_write = fetched_servers;
                    info!(
                        "Updated Mullvad server list: {} servers available",
                        servers_write.len()
                    );
                }
                Err(e) => {
                    error!("Failed to refresh Mullvad server list: {}", e);
                }
            }

            // Refresh every hour
            tokio::time::sleep(Duration::from_secs(3600)).await;
        }
    }

    async fn get_random_server(&self) -> Result<String> {
        let servers_read = self.servers.read().await;

        if servers_read.is_empty() {
            // If server list is empty, try fetching it
            drop(servers_read); // Release the read lock

            info!("Server list empty, fetching new servers...");
            let fetched_servers = Self::fetch_servers().await?;

            let mut servers_write = self.servers.write().await;
            *servers_write = fetched_servers;

            // Get random server from the newly fetched list
            let server_count = servers_write.len();
            if server_count == 0 {
                return Err(GatewayError::NoProxyAvailable);
            }

            let index = rand::rng().random_range(0..server_count);
            return Ok(servers_write[index].clone());
        }

        // Choose a random server from the existing list
        let server_count = servers_read.len();
        if server_count == 0 {
            return Err(GatewayError::NoProxyAvailable);
        }

        let index = rand::rng().random_range(0..server_count);
        Ok(servers_read[index].clone())
    }

    fn build_proxy_url(&self, server: &str) -> String {
        // Mullvad SOCKS5 URL format: socks5://server-name:1080
        format!("socks5://{}:{}", server, self.socks_port)
    }
}

#[async_trait]
impl ProxyClient for MullvadProxy {
    async fn get_client_for_server(&self, server: Option<&str>) -> Result<Client> {
        // Build the proxy URL with the specific server if provided
        let server_name = match server {
            Some(name) => name.to_string(),
            None => self.get_random_server().await?,
        };

        let proxy_url = self.build_proxy_url(&server_name);
        info!("Using Mullvad proxy: {}", proxy_url);

        let proxy = Proxy::all(&proxy_url).map_err(|e| {
            GatewayError::ProxyConfigError(format!("Failed to create proxy: {}", e))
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
        // Get random server for this request
        let server = self.get_random_server().await?;
        info!("Using Mullvad server: {}", server);

        // Get a new client specifically configured for this server
        let client = self.get_client_for_server(Some(&server)).await?;

        // Prepare the request
        let mut request = client.request(method, url);

        // Add headers if provided
        if let Some(headers) = headers {
            request = request.headers(headers);
        }

        // Add body if provided
        if let Some(body) = body {
            request = request.body(body);
        }

        request.send().await.map_err(GatewayError::RequestError)
    }

    async fn check_connection(&self) -> Result<bool> {
        let response = self
            .make_request(
                reqwest::Method::GET,
                "https://am.i.mullvad.net/json",
                None,
                None,
            )
            .await?;

        // Parse the response to check if we're using Mullvad
        match response.json::<serde_json::Value>().await {
            Ok(json) => {
                // Check if we're actually using Mullvad
                let is_mullvad = json
                    .get("mullvad_exit_ip")
                    .and_then(|v| v.as_bool())
                    .unwrap_or(false);

                if is_mullvad {
                    // Log the Mullvad server details if connected
                    if let (Some(city), Some(country)) = (
                        json.get("city").and_then(|v| v.as_str()),
                        json.get("country").and_then(|v| v.as_str()),
                    ) {
                        info!("Connected via Mullvad: {}, {}", city, country);
                    }
                }

                Ok(is_mullvad)
            }
            Err(e) => {
                tracing::warn!("Failed to parse Mullvad check response: {}", e);
                Ok(false)
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_fetch_servers() {
        // This test requires internet connection
        match MullvadProxy::fetch_servers().await {
            Ok(servers) => {
                assert!(!servers.is_empty(), "Server list should not be empty");
                // Servers should be in format like "se-got-wg-001"
                let first_server = &servers[0];
                assert!(
                    first_server.contains("-"),
                    "Server name should contain hyphens"
                );
            }
            Err(e) => {
                println!("Skipping test, couldn't fetch servers: {}", e);
            }
        }
    }

    #[tokio::test]
    async fn test_proxy_url_building() {
        let proxy = MullvadProxy::new(1080, 30, None);

        // Manual server list for testing
        {
            let mut servers = proxy.servers.write().await;
            servers.push("test-server-001".to_string());
        }

        let url = proxy.build_proxy_url("test-server-001");
        assert_eq!(url, "socks5://test-server-001:1080");
    }
}
