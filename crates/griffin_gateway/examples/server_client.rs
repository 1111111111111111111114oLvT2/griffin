//! Example demonstrating how to run a Gateway server and interact with it.
//!
//! This example starts a server in a background task and then makes
//! requests to it using the test client. Both Mullvad and Tor proxies
//! are demonstrated.
//!
//! To run this example:
//! ```
//! # Make sure you're connected to Mullvad VPN and/or have Tor running
//! RUST_LOG=info cargo run --example server_client
//! ```

use griffin_gateway::prelude::*;
use std::time::Duration;
use tokio::time;

#[tokio::main]
async fn main() -> Result<()> {
    // Initialize logging
    env_logger::init();

    // Configure server port
    let port = 9000;

    // Create default gateway config
    let config = GatewayConfig::default();

    // Create gateway client
    let client = GatewayClient::new(config.clone());

    // Create and start the server in a background task
    let server_handle = tokio::spawn(async move {
        // Create the server
        let server = GatewayServer::new(client, port);
        println!("🚀 Starting Griffin Gateway Server on port {}", port);
        println!("---------------------------------------------------");

        // Start the server (this will block until the server is stopped)
        if let Err(e) = server.start(Some("127.0.0.1".to_string()), None).await {
            eprintln!("Server error: {}", e);
        }
    });

    // Wait for the server to start
    time::sleep(Duration::from_secs(2)).await;
    println!("Server started! Making test requests...\n");

    // Create an HTTP client for communicating with our server
    let http_client = reqwest::Client::new();

    // 1. Check server health
    println!("1️⃣ Checking server health");
    match http_client
        .get(&format!("http://localhost:{}/health", port))
        .send()
        .await
    {
        Ok(response) => {
            println!("  ✅ Server health check: {}", response.status());
            if let Ok(json) = response.json::<serde_json::Value>().await {
                println!("  Response: {}", json);
            }
        }
        Err(e) => println!("  ❌ Health check failed: {}", e),
    }
    println!();

    // 2. Get IP through Mullvad
    println!("2️⃣ Getting IP through Mullvad");
    match http_client
        .get(&format!("http://localhost:{}/ip?proxy=mullvad", port))
        .send()
        .await
    {
        Ok(response) => {
            println!("  ✅ IP request status: {}", response.status());
            if let Ok(json) = response.json::<serde_json::Value>().await {
                println!("  Mullvad IP: {}", json["ip"]);
            }
        }
        Err(e) => println!("  ❌ IP request failed: {}", e),
    }
    println!();

    // 3. Try to get IP through Tor
    println!("3️⃣ Getting IP through Tor");
    match http_client
        .get(&format!("http://localhost:{}/ip?proxy=tor", port))
        .send()
        .await
    {
        Ok(response) => {
            println!("  ✅ IP request status: {}", response.status());
            if let Ok(json) = response.json::<serde_json::Value>().await {
                println!("  Tor IP: {}", json["ip"]);
            }
        }
        Err(e) => println!("  ❌ IP request failed: {}", e),
    }
    println!();

    // 4. Make a proxied request through Mullvad
    println!("4️⃣ Making a proxied request through Mullvad");
    let proxy_request = serde_json::json!({
        "url": "https://httpbin.org/get?param=test",
        "method": "GET",
        "proxy_type": "mullvad"
    });

    match http_client
        .post(&format!("http://localhost:{}/proxy", port))
        .json(&proxy_request)
        .send()
        .await
    {
        Ok(response) => {
            println!("  ✅ Proxied request status: {}", response.status());
            if let Ok(response_data) = response.json::<serde_json::Value>().await {
                // The response is our Gateway's JSON wrapper around the actual response
                let status = response_data["status"].as_u64().unwrap_or(0);
                println!("  Response status code: {}", status);

                // Extract and parse the body (which is JSON from httpbin)
                if let Some(body) = response_data["body"].as_str() {
                    if let Ok(parsed_body) = serde_json::from_str::<serde_json::Value>(body) {
                        println!(
                            "  Request was proxied through IP: {}",
                            parsed_body["origin"]
                        );
                        println!("  URL requested: {}", parsed_body["url"]);
                    }
                }
            }
        }
        Err(e) => println!("  ❌ Proxied request failed: {}", e),
    }
    println!();

    // 5. Check Mullvad connection
    println!("5️⃣ Checking Mullvad connection");
    match http_client
        .get(&format!("http://localhost:{}/check?proxy=mullvad", port))
        .send()
        .await
    {
        Ok(response) => {
            println!("  ✅ Mullvad check status: {}", response.status());
            if let Ok(json) = response.json::<serde_json::Value>().await {
                println!(
                    "  Mullvad working: {}",
                    if json["working"].as_bool().unwrap_or(false) {
                        "Yes"
                    } else {
                        "No"
                    }
                );
            }
        }
        Err(e) => println!("  ❌ Mullvad check failed: {}", e),
    }
    println!();

    // 6. Check Tor connection
    println!("6️⃣ Checking Tor connection");
    match http_client
        .get(&format!("http://localhost:{}/check?proxy=tor", port))
        .send()
        .await
    {
        Ok(response) => {
            println!("  ✅ Tor check status: {}", response.status());
            if let Ok(json) = response.json::<serde_json::Value>().await {
                println!(
                    "  Tor working: {}",
                    if json["working"].as_bool().unwrap_or(false) {
                        "Yes"
                    } else {
                        "No"
                    }
                );
            }
        }
        Err(e) => println!("  ❌ Tor check failed: {}", e),
    }
    println!();

    // 7. POST request with data through Tor
    println!("7️⃣ Making a POST request with data through Tor");
    let post_request = serde_json::json!({
        "url": "https://httpbin.org/post",
        "method": "POST",
        "headers": {
            "Content-Type": "application/json",
            "X-Custom-Header": "Custom Value"
        },
        "body": serde_json::to_string(&serde_json::json!({
            "message": "Hello from Griffin Gateway!",
            "timestamp": chrono::Utc::now().to_rfc3339()
        })).unwrap(),
        "proxy_type": "tor"
    });

    match http_client
        .post(&format!("http://localhost:{}/proxy", port))
        .json(&post_request)
        .send()
        .await
    {
        Ok(response) => {
            println!("  ✅ POST request status: {}", response.status());
            if let Ok(response_data) = response.json::<serde_json::Value>().await {
                if let Some(body) = response_data["body"].as_str() {
                    if let Ok(parsed_body) = serde_json::from_str::<serde_json::Value>(body) {
                        println!("  POST was proxied through IP: {}", parsed_body["origin"]);

                        // Show the JSON data received by the server
                        if let Some(json_data) = parsed_body["json"].as_object() {
                            println!("  JSON data received:");
                            for (key, value) in json_data {
                                println!("    {}: {}", key, value);
                            }
                        }

                        // Show the custom header was received
                        if let Some(headers) = parsed_body["headers"].as_object() {
                            if let Some(custom_header) = headers.get("X-Custom-Header") {
                                println!("  Custom header received: {}", custom_header);
                            }
                        }
                    }
                }
            }
        }
        Err(e) => println!("  ❌ POST request failed: {}", e),
    }

    // Stop the server and example
    println!("\n---------------------------------------------------");
    println!("Example completed! Press Ctrl+C to exit...");

    // Wait indefinitely - the user can Ctrl+C to exit
    tokio::signal::ctrl_c().await.unwrap();
    println!("Stopping server...");

    // Cancel the server task
    server_handle.abort();

    Ok(())
}
