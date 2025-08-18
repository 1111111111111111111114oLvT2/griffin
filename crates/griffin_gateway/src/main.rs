use clap::Parser;
use griffin_gateway::prelude::*;
use griffin_gateway::server::GatewayServer;
use std::process;
use std::sync::Arc;
use tracing::{error, info, warn};

#[derive(Parser, Debug)]
#[command(
    name = "gateway-server",
    about = "HTTP proxy gateway server that routes traffic through Mullvad or Tor",
    version
)]
struct Args {
    /// Port to listen on
    #[arg(short, long, default_value = "3000")]
    port: u16,

    /// IP address to bind to (default: 127.0.0.1)
    #[arg(short = 'i', long, default_value = "127.0.0.1")]
    ip: String,

    /// Default proxy type to use
    #[arg(short = 'x', long, default_value = "mullvad")]
    proxy: String,

    /// Mullvad SOCKS port
    #[arg(long, default_value = "1080")]
    mullvad_port: u16,

    /// Tor SOCKS port
    #[arg(long, default_value = "9050")]
    tor_port: u16,

    /// Request timeout in seconds
    #[arg(short, long, default_value = "30")]
    timeout: u64,

    /// Maximum retry attempts
    #[arg(short, long, default_value = "3")]
    retries: u32,
}

#[tokio::main]
async fn main() {
    // Initialize logging with timestamp
    env_logger::builder().format_timestamp_millis().init();

    // Parse command line arguments
    let args = Args::parse();

    // Configure the proxy type
    let proxy_type = match args.proxy.to_lowercase().as_str() {
        "tor" => {
            info!("Using Tor as the default proxy");
            ProxyType::Tor
        }
        "mullvad" => {
            info!("Using Mullvad as the default proxy");
            ProxyType::Mullvad
        }
        _ => {
            error!(
                "Invalid proxy type '{}'. Valid options are 'mullvad' or 'tor'",
                args.proxy
            );
            eprintln!(
                "Error: Invalid proxy type '{}'. Valid options are 'mullvad' or 'tor'",
                args.proxy
            );
            process::exit(1);
        }
    };

    // Create proxy configuration
    let proxy_config = ProxyConfig {
        proxy_type,
        tor_port: Some(args.tor_port),
        mullvad_socks_port: args.mullvad_port,
    };

    // Create gateway configuration
    let config = GatewayConfig {
        proxy: proxy_config,
        timeout_seconds: args.timeout,
        max_retries: args.retries,
        retry_delay_ms: 1000,
        user_agent: Some(String::from("Griffin-Gateway-Server/1.0")),
    };

    // Create the gateway client
    let client = GatewayClient::new(config);

    // Create the server
    let server = GatewayServer::new(client, args.port);
    let server_ip = args.ip.clone();

    // Set up graceful shutdown
    let (shutdown_tx, shutdown_rx) = tokio::sync::oneshot::channel::<()>();
    let server_handle = Arc::new(server);
    let server_handle_clone = server_handle.clone();

    // Set up signal handlers for graceful shutdown
    tokio::spawn(async move {
        let ctrl_c = tokio::signal::ctrl_c();

        #[cfg(unix)]
        let mut term_signal =
            tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate())
                .unwrap_or_else(|_| {
                    warn!("Failed to set up SIGTERM handler");
                    tokio::signal::unix::signal(tokio::signal::unix::SignalKind::interrupt())
                        .expect("Failed to set up signal handlers")
                });

        #[cfg(unix)]
        tokio::select! {
            _ = ctrl_c => info!("Received Ctrl+C signal"),
            _ = term_signal.recv() => info!("Received termination signal"),
        }

        #[cfg(not(unix))]
        tokio::select! {
            _ = ctrl_c => info!("Received Ctrl+C signal"),
        }

        info!("Shutting down server gracefully...");
        let _ = shutdown_tx.send(());
    });

    // Print startup information
    info!(
        "Starting Griffin Gateway Server on {}:{}",
        server_ip, args.port
    );
    info!("Default proxy: {}", args.proxy);
    info!("Mullvad SOCKS port: {}", args.mullvad_port);
    info!("Tor SOCKS port: {}", args.tor_port);
    info!("Request timeout: {} seconds", args.timeout);
    info!("Max retries: {}", args.retries);

    println!(
        "\nGriffin Gateway Server is running on {}:{}",
        server_ip, args.port
    );
    println!("Default proxy: {}", args.proxy);
    println!("Press Ctrl+C to stop the server");

    // Start the server
    if let Err(e) = server_handle_clone
        .start(Some(server_ip), Some(shutdown_rx))
        .await
    {
        let err_msg = format!("Server error: {}", e);
        error!("{}", err_msg);
        eprintln!("Error: {}", err_msg);
        process::exit(1);
    }

    info!("Server shutdown complete");
}
