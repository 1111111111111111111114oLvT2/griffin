use clap::Parser;
use griffin_gateway::prelude::*;
use griffin_gateway::server::GatewayServer;
use std::process;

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
    // Initialize logging
    env_logger::init();

    // Parse command line arguments
    let args = Args::parse();

    // Configure the proxy type
    let proxy_type = match args.proxy.to_lowercase().as_str() {
        "tor" => ProxyType::Tor,
        "mullvad" => ProxyType::Mullvad,
        _ => {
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

    // Create and start the server
    let server = GatewayServer::new(client, args.port);

    println!("Starting Griffin Gateway Server on port {}", args.port);
    println!("Default proxy: {}", args.proxy);
    println!("Press Ctrl+C to stop the server");

    if let Err(e) = server.start().await {
        eprintln!("Server error: {}", e);
        process::exit(1);
    }
}
