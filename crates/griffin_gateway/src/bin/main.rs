use clap::{Parser, ValueEnum};
use griffin_gateway::prelude::*;
use std::str::FromStr;

#[derive(Debug, Copy, Clone, PartialEq, Eq, ValueEnum)]
enum ProxyArg {
    Mullvad,
    Tor,
}

impl From<ProxyArg> for ProxyType {
    fn from(arg: ProxyArg) -> Self {
        match arg {
            ProxyArg::Mullvad => ProxyType::Mullvad,
            ProxyArg::Tor => ProxyType::Tor,
        }
    }
}

#[derive(Parser, Debug)]
#[command(author, version, about, long_about = None)]
struct Args {
    /// URL to request
    #[arg(short, long)]
    url: String,

    /// HTTP method (GET, POST, etc)
    #[arg(short, long, default_value = "GET")]
    method: String,

    /// Which proxy to use
    #[arg(short, long, value_enum, default_value = "mullvad")]
    proxy: ProxyArg,

    /// HTTP headers in format "Key: Value"
    #[arg(short = 'H', long)]
    headers: Vec<String>,

    /// Request body
    #[arg(short, long)]
    body: Option<String>,

    /// Just check the proxy connection
    #[arg(short, long)]
    check: bool,

    /// Get current IP address
    #[arg(short = 'i', long)]
    ip: bool,
}

#[tokio::main]
async fn main() -> Result<()> {
    let args = Args::parse();
    let client = GatewayClient::default();

    // Convert ProxyArg to ProxyType
    let proxy_type = Some(ProxyType::from(args.proxy));

    // If --check flag is used, just check the proxy
    if args.check {
        let is_working = client.check_proxy(proxy_type).await?;
        println!(
            "{} proxy is {}",
            match args.proxy {
                ProxyArg::Mullvad => "Mullvad",
                ProxyArg::Tor => "Tor",
            },
            if is_working { "working" } else { "not working" }
        );
        return Ok(());
    }

    // If --ip flag is used, just get the current IP
    if args.ip {
        let ip = client.get_current_ip(proxy_type).await?;
        println!("Current IP: {}", ip);
        return Ok(());
    }

    // Parse headers
    let mut headers = reqwest::header::HeaderMap::new();
    for header in args.headers {
        if let Some((key, value)) = header.split_once(':') {
            if let (Ok(name), Ok(val)) = (
                reqwest::header::HeaderName::from_str(key.trim()),
                reqwest::header::HeaderValue::from_str(value.trim()),
            ) {
                headers.insert(name, val);
            }
        }
    }

    // Make the request
    let method = reqwest::Method::from_str(&args.method.to_uppercase())
        .map_err(|_| GatewayError::InvalidUrl("Invalid HTTP method".to_string()))?;

    let response = client
        .request(
            method,
            &args.url,
            if headers.is_empty() {
                None
            } else {
                Some(headers)
            },
            args.body.map(|b| b.into_bytes()),
            proxy_type,
        )
        .await?;

    // Print response
    println!("Status: {}", response.status());
    println!("Headers:");
    for (name, value) in response.headers() {
        println!("  {}: {}", name, value.to_str().unwrap_or("<binary>"));
    }
    println!("\nBody:");
    println!("{}", response.text().await?);

    Ok(())
}
