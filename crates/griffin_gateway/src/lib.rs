pub mod client;
pub mod config;
pub mod error;
pub mod proxy;
pub mod server;

pub use client::GatewayClient;
pub use config::{GatewayConfig, ProxyConfig, ProxyType};
pub use error::{GatewayError, Result};
pub use server::GatewayServer;

// Re-export main types for convenience
pub mod prelude {
    pub use crate::client::GatewayClient;
    pub use crate::config::{GatewayConfig, ProxyConfig, ProxyType};
    pub use crate::error::{GatewayError, Result};
    pub use crate::server::GatewayServer;
}
