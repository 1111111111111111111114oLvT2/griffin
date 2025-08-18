use std::net::SocketAddr;
use std::sync::Arc;

use reqwest::header::{HeaderMap, HeaderName, HeaderValue};
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::str::FromStr;
use tokio::sync::{Mutex, oneshot};
use tracing::{error, info, warn};
use warp::{Filter, Rejection, Reply, http};

use crate::client::GatewayClient;
use crate::config::ProxyType;
use crate::error::{GatewayError, Result};

#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct ProxyRequest {
    pub url: String,
    pub method: String,
    #[serde(default)]
    pub headers: HashMap<String, String>,
    #[serde(default)]
    pub body: Option<String>,
    #[serde(default)]
    pub proxy_type: Option<String>,
    #[serde(default)]
    pub timeout_seconds: Option<u64>,
}

impl ProxyRequest {
    pub fn get_proxy_type(&self) -> Result<Option<ProxyType>> {
        match self.proxy_type.as_deref() {
            Some("tor") => Ok(Some(ProxyType::Tor)),
            Some("mullvad") => Ok(Some(ProxyType::Mullvad)),
            None => Ok(None),
            Some(other) => Err(GatewayError::ProxyConfigError(format!(
                "Invalid proxy type: {}",
                other
            ))),
        }
    }
}

#[derive(Debug, Serialize)]
pub struct ProxyResponse {
    pub status: u16,
    pub headers: HashMap<String, String>,
    pub body: String,
    pub proxy_type: String,
}

#[derive(Debug, Serialize)]
pub struct ErrorResponse {
    pub error: String,
    pub status: u16,
}

pub struct GatewayServer {
    client: Arc<Mutex<GatewayClient>>,
    port: u16,
    // Default IP is 127.0.0.1 (localhost)
    default_ip: String,
}

impl GatewayServer {
    pub fn new(client: GatewayClient, port: u16) -> Self {
        Self {
            client: Arc::new(Mutex::new(client)),
            port,
            default_ip: "127.0.0.1".to_string(),
        }
    }

    /// Start the gateway server with custom IP and optional shutdown signal
    pub async fn start(
        &self,
        ip: Option<String>,
        shutdown: Option<oneshot::Receiver<()>>,
    ) -> Result<()> {
        let client = self.client.clone();

        // Route for checking if the server is running
        let health = warp::path("health").and(warp::get()).map(|| {
            info!("Health check requested");
            warp::reply::json(&serde_json::json!({"status": "ok"}))
        });

        // Route for proxying requests
        let proxy = warp::path("proxy")
            .and(warp::post())
            .and(warp::body::json())
            .and(with_client(client.clone()))
            .and_then(handle_proxy_request);

        // Route for checking proxy status
        let check = warp::path("check")
            .and(warp::get())
            .and(warp::query::<HashMap<String, String>>())
            .and(with_client(client.clone()))
            .and_then(handle_check_request);

        // Route for getting current IP
        let ip_route = warp::path("ip")
            .and(warp::get())
            .and(warp::query::<HashMap<String, String>>())
            .and(with_client(client))
            .and_then(handle_ip_request);

        // Combined routes
        let routes = health
            .or(proxy)
            .or(check)
            .or(ip_route)
            .with(warp::cors().allow_any_origin())
            .recover(handle_rejection);

        // Parse the IP address
        let ip_addr = ip.unwrap_or_else(|| self.default_ip.clone());
        let socket_addr = match ip_addr.parse() {
            Ok(ip) => SocketAddr::new(ip, self.port),
            Err(e) => {
                error!("Invalid IP address {}: {}", ip_addr, e);
                return Err(GatewayError::ProxyConfigError(format!(
                    "Invalid IP address {}: {}",
                    ip_addr, e
                )));
            }
        };

        info!("Gateway server listening on http://{}", socket_addr);

        // Set up the server
        let (_, server) = warp::serve(routes).bind_with_graceful_shutdown(socket_addr, async {
            if let Some(shutdown_signal) = shutdown {
                let _ = shutdown_signal.await;
                info!("Received shutdown signal");
            } else {
                // If no shutdown signal provided, wait for Ctrl+C
                tokio::signal::ctrl_c()
                    .await
                    .expect("Failed to listen for ctrl+c");
                info!("Received Ctrl+C, shutting down");
            }
        });

        // Run the server
        info!("Server started on http://{}", socket_addr);
        server.await;
        info!("Server shutdown complete");

        Ok(())
    }
}

// Utility function to share the client with route handlers
fn with_client(
    client: Arc<Mutex<GatewayClient>>,
) -> impl Filter<Extract = (Arc<Mutex<GatewayClient>>,), Error = std::convert::Infallible> + Clone {
    warp::any().map(move || client.clone())
}

// Handler for proxy requests
async fn handle_proxy_request(
    req: ProxyRequest,
    client: Arc<Mutex<GatewayClient>>,
) -> std::result::Result<impl Reply, Rejection> {
    let result = process_proxy_request(req, client).await;
    match result {
        Ok(response) => Ok(warp::reply::with_status(
            warp::reply::json(&response),
            http::StatusCode::OK,
        )),
        Err(e) => {
            let error = ErrorResponse {
                error: e.to_string(),
                status: 500,
            };
            Ok(warp::reply::with_status(
                warp::reply::json(&error),
                http::StatusCode::INTERNAL_SERVER_ERROR,
            ))
        }
    }
}

// Process the proxy request
async fn process_proxy_request(
    req: ProxyRequest,
    client: Arc<Mutex<GatewayClient>>,
) -> Result<ProxyResponse> {
    info!("Processing proxy request to: {}", req.url);

    // Parse HTTP method
    let method = reqwest::Method::from_str(&req.method.to_uppercase())
        .map_err(|_| GatewayError::InvalidUrl(format!("Invalid HTTP method: {}", req.method)))?;

    // Convert headers
    let mut headers = HeaderMap::new();
    for (name, value) in &req.headers {
        match (HeaderName::from_str(name), HeaderValue::from_str(value)) {
            (Ok(header_name), Ok(header_value)) => {
                headers.insert(header_name, header_value);
            }
            (Err(e), _) => {
                warn!("Invalid header name '{}': {}", name, e);
            }
            (_, Err(e)) => {
                warn!("Invalid header value for '{}': {}", name, e);
            }
        }
    }

    // Determine proxy type
    let proxy_type = req.get_proxy_type()?;
    let proxy_name = match &proxy_type {
        Some(ProxyType::Tor) => "tor",
        Some(ProxyType::Mullvad) => "mullvad",
        None => "default",
    };

    // Get body as bytes if provided
    let body = req.body.map(|b| b.into_bytes());

    // Make the request
    let client_guard = client.lock().await;
    info!(
        "Making {} request to {} via {}",
        req.method, req.url, proxy_name
    );
    let response = client_guard
        .request(method, &req.url, Some(headers), body, proxy_type)
        .await?;

    // Convert response
    let status = response.status().as_u16();
    info!("Received response with status: {}", status);

    // Convert response headers
    let mut response_headers = HashMap::new();
    for (name, value) in response.headers() {
        if let Ok(value_str) = value.to_str() {
            response_headers.insert(name.to_string(), value_str.to_string());
        } else {
            warn!("Skipping binary header: {}", name);
        }
    }

    // Get response body
    let body = response.text().await?;

    Ok(ProxyResponse {
        status,
        headers: response_headers,
        body,
        proxy_type: proxy_name.to_string(),
    })
}

// Handler for check requests
async fn handle_check_request(
    params: HashMap<String, String>,
    client: Arc<Mutex<GatewayClient>>,
) -> std::result::Result<impl Reply, Rejection> {
    let proxy_type = match params.get("proxy").map(|s| s.as_str()) {
        Some("tor") => Some(ProxyType::Tor),
        Some("mullvad") => Some(ProxyType::Mullvad),
        None => None,
        Some(other) => {
            error!("Invalid proxy type requested: {}", other);
            let error = ErrorResponse {
                error: format!(
                    "Invalid proxy type: {}. Valid options are 'tor' or 'mullvad'",
                    other
                ),
                status: 400,
            };
            return Ok(warp::reply::with_status(
                warp::reply::json(&error),
                http::StatusCode::BAD_REQUEST,
            ));
        }
    };

    info!("Check request for proxy: {:?}", proxy_type);

    let client_guard = client.lock().await;
    match client_guard.check_proxy(proxy_type.clone()).await {
        Ok(is_working) => {
            let response = serde_json::json!({
                "working": is_working,
                "proxy": match proxy_type {
                    Some(ProxyType::Tor) => "tor",
                    Some(ProxyType::Mullvad) => "mullvad",
                    None => "default",
                }
            });
            Ok(warp::reply::with_status(
                warp::reply::json(&response),
                http::StatusCode::OK,
            ))
        }
        Err(e) => {
            let error = ErrorResponse {
                error: e.to_string(),
                status: 500,
            };
            Ok(warp::reply::with_status(
                warp::reply::json(&error),
                http::StatusCode::INTERNAL_SERVER_ERROR,
            ))
        }
    }
}

// Handler for IP requests
async fn handle_ip_request(
    params: HashMap<String, String>,
    client: Arc<Mutex<GatewayClient>>,
) -> std::result::Result<impl Reply, Rejection> {
    let proxy_type = match params.get("proxy").map(|s| s.as_str()) {
        Some("tor") => Some(ProxyType::Tor),
        Some("mullvad") => Some(ProxyType::Mullvad),
        None => None,
        Some(other) => {
            error!("Invalid proxy type requested for IP: {}", other);
            let error = ErrorResponse {
                error: format!(
                    "Invalid proxy type: {}. Valid options are 'tor' or 'mullvad'",
                    other
                ),
                status: 400,
            };
            return Ok(warp::reply::with_status(
                warp::reply::json(&error),
                http::StatusCode::BAD_REQUEST,
            ));
        }
    };

    info!("IP request for proxy: {:?}", proxy_type);

    let client_guard = client.lock().await;
    match client_guard.get_current_ip(proxy_type.clone()).await {
        Ok(ip) => {
            let response = serde_json::json!({
                "ip": ip,
                "proxy": match proxy_type {
                    Some(ProxyType::Tor) => "tor",
                    Some(ProxyType::Mullvad) => "mullvad",
                    None => "default",
                }
            });
            Ok(warp::reply::with_status(
                warp::reply::json(&response),
                http::StatusCode::OK,
            ))
        }
        Err(e) => {
            let error = ErrorResponse {
                error: e.to_string(),
                status: 500,
            };
            Ok(warp::reply::with_status(
                warp::reply::json(&error),
                http::StatusCode::INTERNAL_SERVER_ERROR,
            ))
        }
    }
}

// Handle rejections (errors)
async fn handle_rejection(
    err: Rejection,
) -> std::result::Result<impl Reply, std::convert::Infallible> {
    let code;
    let message;

    if err.is_not_found() {
        code = http::StatusCode::NOT_FOUND;
        message = "Not Found";
        warn!("Route not found: {:?}", err);
    } else if err.find::<warp::reject::PayloadTooLarge>().is_some() {
        code = http::StatusCode::BAD_REQUEST;
        message = "Payload too large";
        warn!("Payload too large: {:?}", err);
    } else if err.find::<warp::reject::UnsupportedMediaType>().is_some() {
        code = http::StatusCode::UNSUPPORTED_MEDIA_TYPE;
        message = "Unsupported Media Type";
        warn!("Unsupported media type: {:?}", err);
    } else if err.find::<warp::reject::MethodNotAllowed>().is_some() {
        code = http::StatusCode::METHOD_NOT_ALLOWED;
        message = "Method Not Allowed";
        warn!("Method not allowed: {:?}", err);
    } else if err.find::<warp::reject::InvalidHeader>().is_some() {
        code = http::StatusCode::BAD_REQUEST;
        message = "Invalid Header";
        warn!("Invalid header: {:?}", err);
    } else if err.find::<warp::reject::MissingHeader>().is_some() {
        code = http::StatusCode::BAD_REQUEST;
        message = "Missing Required Header";
        warn!("Missing header: {:?}", err);
    } else if err.find::<warp::body::BodyDeserializeError>().is_some() {
        code = http::StatusCode::BAD_REQUEST;
        message = "Invalid JSON request body";
        warn!("Invalid request body: {:?}", err);
    } else {
        // Unhandled rejection
        error!("Unhandled rejection: {:?}", err);
        code = http::StatusCode::INTERNAL_SERVER_ERROR;
        message = "Internal Server Error";
    }

    let json = warp::reply::json(&ErrorResponse {
        error: message.into(),
        status: code.as_u16(),
    });

    Ok(warp::reply::with_status(json, code))
}
