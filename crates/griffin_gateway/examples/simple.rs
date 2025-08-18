//! A simple example showing how to use the Griffin Gateway client.
//!
//! To run this example:
//! ```
//! # Connect to Mullvad VPN first for Mullvad proxy
//! cargo run --example simple mullvad
//!
//! # Or, ensure Tor is installed and running for Tor proxy
//! cargo run --example simple tor
//! ```

use griffin_gateway::prelude::*;
use std::env;

#[tokio::main]
async fn main() -> Result<()> {
    // Initialize logging
    env_logger::init();

    // Determine which proxy to use from command line arguments
    let args: Vec<String> = env::args().collect();
    let proxy_type = if args.len() > 1 && args[1].to_lowercase() == "tor" {
        println!("Using Tor proxy");
        ProxyType::Tor
    } else {
        println!("Using Mullvad proxy");
        ProxyType::Mullvad
    };

    // Create the client
    let client = GatewayClient::default();

    // Step 1: Check if the proxy is working
    println!("\n1. Checking proxy connection...");
    match client.check_proxy(Some(proxy_type.clone())).await {
        Ok(true) => println!("✅ Proxy is working"),
        Ok(false) => {
            println!("❌ Proxy is not working");
            if proxy_type == ProxyType::Mullvad {
                println!("   Make sure you're connected to Mullvad VPN");
            } else {
                println!("   Make sure Tor is installed and running");
            }
            return Ok(());
        }
        Err(e) => {
            println!("❌ Error checking proxy: {}", e);
            return Ok(());
        }
    }

    // Step 2: Get current IP
    println!("\n2. Getting current IP address...");
    match client.get_current_ip(Some(proxy_type.clone())).await {
        Ok(ip) => println!("✅ Current IP: {}", ip),
        Err(e) => println!("❌ Error getting IP: {}", e),
    }

    // Step 3: Make a simple GET request
    println!("\n3. Making a GET request to httpbin.org...");
    let response = match client
        .get(
            "https://httpbin.org/get?param=value",
            None,
            Some(proxy_type.clone()),
        )
        .await
    {
        Ok(res) => {
            println!("✅ Request successful! Status: {}", res.status());
            res
        }
        Err(e) => {
            println!("❌ Request failed: {}", e);
            return Ok(());
        }
    };

    // Parse and display the response
    match response.json::<serde_json::Value>().await {
        Ok(json) => {
            println!("\nResponse from httpbin.org:");
            println!("URL: {}", json["url"]);
            println!("Origin IP: {}", json["origin"]);
            println!("Args: {:?}", json["args"]);
            println!("Headers:");
            if let Some(headers) = json["headers"].as_object() {
                for (name, value) in headers {
                    println!("  {}: {}", name, value);
                }
            }
        }
        Err(e) => println!("❌ Failed to parse JSON response: {}", e),
    }

    // Step 4: Make a POST request with a JSON body
    println!("\n4. Making a POST request with JSON body...");

    // Create headers with content type
    let mut headers = reqwest::header::HeaderMap::new();
    headers.insert(
        reqwest::header::CONTENT_TYPE,
        "application/json".parse().unwrap(),
    );

    // Create JSON body
    let body = serde_json::json!({
        "name": "Griffin Gateway",
        "purpose": "Privacy-focused HTTP gateway",
        "proxies": ["mullvad", "tor"]
    });

    // Make the POST request
    match client
        .post(
            "https://httpbin.org/post",
            Some(headers),
            Some(body.to_string().into_bytes()),
            Some(proxy_type),
        )
        .await
    {
        Ok(response) => {
            println!("✅ POST request successful! Status: {}", response.status());

            // Parse and display the response
            if let Ok(json) = response.json::<serde_json::Value>().await {
                println!("\nPOST Response data:");
                println!("Origin IP: {}", json["origin"]);

                println!("\nJSON data received by server:");
                if let Some(data) = json["json"].as_object() {
                    for (key, value) in data {
                        println!("  {}: {}", key, value);
                    }
                }
            }
        }
        Err(e) => println!("❌ POST request failed: {}", e),
    }

    println!("\nExample completed successfully!");
    Ok(())
}
