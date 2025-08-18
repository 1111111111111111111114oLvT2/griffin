// Common utilities for integration tests

use griffin_gateway::prelude::*;
use std::sync::Once;
use tokio::sync::oneshot;
use tokio::time::Duration;

// Initialize logging once for all tests
static INIT: Once = Once::new();

pub fn setup_logging() {
    INIT.call_once(|| {
        env_logger::builder()
            .filter_level(log::LevelFilter::Debug)
            .is_test(true)
            .init();
    });
}

pub struct TestServer {
    pub port: u16,
    pub client: reqwest::Client,
    shutdown_tx: Option<oneshot::Sender<()>>,
    server_handle: Option<tokio::task::JoinHandle<Result<()>>>,
}

impl TestServer {
    pub async fn start(proxy_type: ProxyType) -> Self {
        setup_logging();

        // Find a free port
        let listener =
            std::net::TcpListener::bind("127.0.0.1:0").expect("Failed to bind to random port");
        let port = listener
            .local_addr()
            .expect("Failed to get local addr")
            .port();
        drop(listener);

        // Configure the gateway
        let config = GatewayConfig {
            proxy: ProxyConfig {
                proxy_type,
                tor_port: Some(9050),
                mullvad_socks_port: 1080,
            },
            timeout_seconds: 30,
            max_retries: 2,
            retry_delay_ms: 500,
            user_agent: Some(String::from("Griffin-Gateway-Test/1.0")),
        };

        // Create gateway client and server
        let client = GatewayClient::new(config);
        let server = GatewayServer::new(client, port);

        // Create shutdown channel
        let (shutdown_tx, shutdown_rx) = oneshot::channel::<()>();

        // Start the server in a background task
        let server_handle = tokio::spawn(async move {
            server
                .start(Some("127.0.0.1".to_string()), Some(shutdown_rx))
                .await
        });

        // Create HTTP client for tests
        let client = reqwest::Client::builder()
            .timeout(Duration::from_secs(5))
            .build()
            .expect("Failed to create HTTP client");

        // Wait a bit for the server to start
        tokio::time::sleep(Duration::from_millis(100)).await;

        Self {
            port,
            client,
            shutdown_tx: Some(shutdown_tx),
            server_handle: Some(server_handle),
        }
    }

    pub fn base_url(&self) -> String {
        format!("http://127.0.0.1:{}", self.port)
    }

    pub async fn stop(mut self) {
        if let Some(tx) = self.shutdown_tx.take() {
            let _ = tx.send(());
        }

        if let Some(handle) = self.server_handle.take() {
            let _ = tokio::time::timeout(Duration::from_secs(5), handle).await;
        }
    }
}

impl Drop for TestServer {
    fn drop(&mut self) {
        if let Some(tx) = self.shutdown_tx.take() {
            let _ = tx.send(());
        }
    }
}

// Helper to check if proxies are available for tests
pub async fn check_mullvad_available() -> bool {
    let client = GatewayClient::default();
    match client.check_proxy(Some(ProxyType::Mullvad)).await {
        Ok(available) => available,
        Err(_) => false,
    }
}

pub async fn check_tor_available() -> bool {
    let config = GatewayConfig {
        proxy: ProxyConfig {
            proxy_type: ProxyType::Tor,
            ..Default::default()
        },
        ..Default::default()
    };

    let client = GatewayClient::new(config);
    match client.check_proxy(Some(ProxyType::Tor)).await {
        Ok(available) => available,
        Err(_) => false,
    }
}

// Helper to run a test only if a proxy is available
#[macro_export]
macro_rules! skip_if_proxy_unavailable {
    ($proxy:expr) => {
        match $proxy {
            ProxyType::Mullvad => {
                if !check_mullvad_available().await {
                    println!("Skipping test: Mullvad proxy not available");
                    return;
                }
            }
            ProxyType::Tor => {
                if !check_tor_available().await {
                    println!("Skipping test: Tor proxy not available");
                    return;
                }
            }
        }
    };
}
