use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub enum ProxyType {
    Mullvad,
    Tor,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProxyConfig {
    pub proxy_type: ProxyType,
    pub tor_port: Option<u16>,   // For Tor proxy
    pub mullvad_socks_port: u16, // For Mullvad proxy
}

impl Default for ProxyConfig {
    fn default() -> Self {
        Self {
            proxy_type: ProxyType::Mullvad,
            tor_port: Some(9050),
            mullvad_socks_port: 1080, // Default Mullvad SOCKS5 port
        }
    }
}

#[derive(Debug, Clone)]
pub struct GatewayConfig {
    pub proxy: ProxyConfig,
    pub timeout_seconds: u64,
    pub max_retries: u32,
    pub retry_delay_ms: u64,
    pub user_agent: Option<String>,
}

impl Default for GatewayConfig {
    fn default() -> Self {
        Self {
            proxy: ProxyConfig::default(),
            timeout_seconds: 30,
            max_retries: 3,
            retry_delay_ms: 1000,
            user_agent: Some(String::from("Griffin-Gateway/1.0")),
        }
    }
}
