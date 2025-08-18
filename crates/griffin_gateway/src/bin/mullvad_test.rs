use clap::Parser;
use griffin_gateway::prelude::*;
use tokio::time::Duration;

#[derive(Parser, Debug)]
#[command(
    name = "mullvad-test",
    about = "Test the Mullvad proxy with random server selection",
    version
)]
struct Args {
    /// Number of requests to make
    #[arg(short, long, default_value = "5")]
    count: usize,

    /// Test URL to request
    #[arg(short, long, default_value = "https://am.i.mullvad.net/json")]
    url: String,

    /// Delay between requests in seconds
    #[arg(short, long, default_value = "2")]
    delay: u64,
}

#[tokio::main]
async fn main() -> Result<()> {
    // Initialize logging
    env_logger::init();

    let args = Args::parse();
    let client = GatewayClient::default();

    println!("Testing Mullvad proxy with random server selection");
    println!("Making {} requests to {}", args.count, args.url);
    println!("---------------------------------------------------");

    for i in 1..=args.count {
        println!("Request {}/{}:", i, args.count);

        // Check if the proxy is working
        match client.check_proxy(Some(ProxyType::Mullvad)).await {
            Ok(true) => println!("✅ Mullvad proxy is working"),
            Ok(false) => println!("❌ Mullvad proxy is not working"),
            Err(e) => println!("❌ Error checking proxy: {}", e),
        }

        // Get current IP
        match client.get_current_ip(Some(ProxyType::Mullvad)).await {
            Ok(ip) => println!("🌍 Current IP via Mullvad: {}", ip),
            Err(e) => println!("❌ Error getting IP: {}", e),
        }

        // Make a request to the test URL
        match client.get(&args.url, None, Some(ProxyType::Mullvad)).await {
            Ok(response) => {
                println!("📋 Status: {}", response.status());

                // Try to parse as JSON for better display
                let response_text = response.text().await.unwrap_or_default();
                match serde_json::from_str::<serde_json::Value>(&response_text) {
                    Ok(json) => println!(
                        "📄 Response: {}",
                        serde_json::to_string_pretty(&json).unwrap_or_default()
                    ),
                    Err(_) => {
                        println!("📄 Response: {}", response_text);
                    }
                }
            }
            Err(e) => println!("❌ Error making request: {}", e),
        }

        println!("---------------------------------------------------");

        // Sleep between requests (except for the last one)
        if i < args.count {
            tokio::time::sleep(Duration::from_secs(args.delay)).await;
        }
    }

    Ok(())
}
