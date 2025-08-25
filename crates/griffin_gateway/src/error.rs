use thiserror::Error;

#[derive(Error, Debug)]
pub enum GatewayError {
    #[error("HTTP request error: {0}")]
    RequestError(#[from] reqwest::Error),

    #[error("No proxy servers available")]
    NoProxyAvailable,

    #[error("Proxy configuration error: {0}")]
    ProxyConfigError(String),

    #[error("Invalid URL: {0}")]
    InvalidUrl(String),

    #[error("Network error: {0}")]
    NetworkError(String),

    #[error("Tor error: {0}")]
    TorError(String),

    #[error("Response error: {0}")]
    ResponseError(String),

    #[error("JSON serialization error: {0}")]
    JsonError(#[from] serde_json::Error),
}

pub type Result<T> = std::result::Result<T, GatewayError>;
