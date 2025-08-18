use clap::Parser;
use reqwest::{Client, Method};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::HashMap;
use std::time::Duration;

/// Test client for the Griffin Gateway Server
#[derive(Parser, Debug)]
#[command(
    name = "gateway-test-client",
    about = "Test client for the Griffin Gateway Server",
    version
)]
struct Args {
    /// The URL to request
    #[arg(short, long)]
    url: String,

    /// HTTP method (GET, POST, etc.)
    #[arg(short, long, default_value = "GET")]
    method: String,

    /// Which proxy to use (mullvad or tor)
    #[arg(short, long, default_value = "mullvad")]
    proxy: String,

    /// The gateway server URL
    #[arg(short = 's', long, default_value = "http://127.0.0.1:3000")]
    server: String,

    /// Just check if the proxy is working
    #[arg(long)]
    check: bool,

    /// Get your current IP through the proxy
    #[arg(long)]
    ip: bool,

    /// Body for POST requests (JSON string)
    #[arg(short, long)]
    body: Option<String>,

    /// Add a header in the format "Key: Value"
    #[arg(short = 'H', long)]
    header: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct ProxyRequest {
    url: String,
    method: String,
    headers: HashMap<String, String>,
    body: Option<String>,
    proxy_type: Option<String>,
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args = Args::parse();

    // Create HTTP client
    let client = Client::builder()
        .timeout(Duration::from_secs(30))
        .build()?;

    // Process proxy type
    let proxy_type = match args.proxy.to_lowercase().as_str() {
        "mullvad" => "mullvad",
        "tor" => "tor",
        _ => {
            eprintln!("Invalid proxy type: {}. Using mullvad as default.", args.proxy);
            "mullvad"
        }
    };

    // Check proxy
    if args.check {
        let url = format!("{}/check?proxy={}", args.server, proxy_type);
        let response = client.get(&url).send().await?;

        if response.status().is_success() {
            let result: Value = response.json().await?;
            println!("Proxy check result: {}", result);
        } else {
            let error = response.text().await?;
            eprintln!("Error checking proxy: {}", error);
        }
        return Ok(());
    }

    // Get IP
    if args.ip {
        let url = format!("{}/ip?proxy={}", args.server, proxy_type);
        let response = client.get(&url).send().await?;

        if response.status().is_success() {
            let result: Value = response.json().await?;
            println!("Current IP: {}", result);
        } else {
            let error = response.text().await?;
            eprintln!("Error getting IP: {}", error);
        }
        return Ok(());
    }

    // Parse headers
    let mut headers = HashMap::new();
    for header in args.header {
        if let Some((key, value)) = header.split_once(':') {
            headers.insert(key.trim().to_string(), value.trim().to_string());
        } else {
            eprintln!("Warning: Ignoring malformed header '{}'", header);
        }
    }

    // Create proxy request
    let request = ProxyRequest {
        url: args.url,
        method: args.method.to_uppercase(),
        headers,
        body: args.body,
        proxy_type: Some(proxy_type.to_string()),
    };

    // Send request
    let proxy_url = format!("{}/proxy", args.server);
    let response = client.post(&proxy_url).json(&request).send().await?;

    // Process response
    if response.status().is_success() {
        let result: Value = response.json().await?;
        println!("Response:");
        println!("Status: {}", result["status"]);
        println!("Headers:");
        if let Some(headers) = result["headers"].as_object() {
            for (name, value) in headers {
                println!("  {}: {}", name, value);
            }
        }
        println!("\nBody:");
        if let Some(body) = result["body"].as_str() {
            // Try to pretty-print if it's JSON
            if let Ok(json_value) = serde_json::from_str::<Value>(body) {
                println!("{}", serde_json::to_string_pretty(&json_value)?);
            } else {
                println!("{}", body);
            }
        }
    } else {
        let error = response.text().await?;
        eprintln!("Error: {}", error);
    }

    Ok(())
}
