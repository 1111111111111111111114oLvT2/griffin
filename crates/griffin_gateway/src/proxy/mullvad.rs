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

#[derive(Clone)]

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
        tokio::spawn(Self::refresh_server_list_periodically(
            proxy.servers.clone(),
        ));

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

        // If server list is empty, try fetching it
        if servers_read.is_empty() {
            drop(servers_read); // Release the read lock

            info!("Server list empty, fetching new servers...");
            let fetched_servers = Self::fetch_servers().await?;

            let mut servers_write = self.servers.write().await;
            *servers_write = fetched_servers;

            // Choose a random server from the list
            let server_count = servers_write.len();
            if server_count > 0 {
                let index = rand::rng().random_range(0..server_count);
                Ok(servers_write[index].clone())
            } else {
                Err(GatewayError::NoProxyAvailable)
            }
        } else {
            // Choose a random server from the list
            let server_count = servers_read.len();
            if server_count > 0 {
                let index = rand::rng().random_range(0..server_count);
                Ok(servers_read[index].clone())
            } else {
                Err(GatewayError::NoProxyAvailable)
            }
        }
    }

    fn build_proxy_url(&self, server: &str) -> Result<String> {
        // Mullvad SOCKS5 URL format: socks5://server-name:1080
        // This directly uses the server name in the URL, following the Python script approach
        Ok(format!("socks5://{}:{}", server, self.socks_port))
    }
}

#[async_trait]
impl ProxyClient for MullvadProxy {
    async fn get_client_for_server(&self, server: Option<&str>) -> Result<Client> {
        // Build the proxy URL with the specific server if provided
        let proxy_url = if let Some(server_name) = server {
            self.build_proxy_url(server_name)?
        } else {
            // Get a random server if none was provided
            let random_server = self.get_random_server().await?;
            self.build_proxy_url(&random_server)?
        };
        info!("Using Mullvad proxy: {}", proxy_url);

        let proxy =
            Proxy::all(&proxy_url).map_err(|e| GatewayError::ProxyConfigError(e.to_string()))?;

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

        request
            .send()
            .await
            .map_err(|e| GatewayError::RequestError(e))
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

        let json: serde_json::Value = response.json().await?;

        // Check if we're actually using Mullvad
        if let Some(mullvad) = json.get("mullvad_exit_ip") {
            let is_mullvad = mullvad.as_bool().unwrap_or(false);
            if is_mullvad {
                // Log the Mullvad server details if connected
                if let Some(city) = json.get("city").and_then(|v| v.as_str()) {
                    if let Some(country) = json.get("country").and_then(|v| v.as_str()) {
                        info!("Connected via Mullvad: {}, {}", city, country);
                    }
                }
            }
            Ok(is_mullvad)
        } else {
            Ok(false)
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

        let url = proxy.build_proxy_url("test-server-001").unwrap();
        assert_eq!(url, "socks5://test-server-001:1080");
    }
}
