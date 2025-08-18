use clap::Parser;
use griffin_gateway::prelude::*;
use std::process;

#[derive(Parser, Debug)]
#[command(
    name = "tor-test",
    about = "Test the Tor proxy functionality in the Griffin Gateway",
    version
)]
struct Args {
    /// Check if Tor is installed and running
    #[arg(short, long)]
    check: bool,

    /// Try to get IP through Tor
    #[arg(short, long)]
    ip: bool,

    /// Make a test request through Tor
    #[arg(short, long)]
    request: bool,

    /// URL to request (defaults to check.torproject.org)
    #[arg(short, long, default_value = "https://check.torproject.org/api/ip")]
    url: String,

    /// Install Tor if not found
    #[arg(short = 'n', long)]
    install: bool,

    /// Tor SOCKS port
    #[arg(short, long, default_value = "9050")]
    port: u16,
}

#[tokio::main]
async fn main() -> Result<()> {
    // Initialize logging
    env_logger::init();

    let args = Args::parse();

    // Create Tor-specific config
    let config = GatewayConfig {
        proxy: ProxyConfig {
            proxy_type: ProxyType::Tor,
            tor_port: Some(args.port),
            mullvad_socks_port: 1080,
        },
        timeout_seconds: 60, // Tor can be slow, use longer timeout
        max_retries: 2,
        retry_delay_ms: 1000,
        user_agent: Some(String::from("Griffin-Gateway-Tor-Test/1.0")),
    };

    let client = GatewayClient::new(config);

    // If no specific action is requested, run all tests
    let run_all = !args.check && !args.ip && !args.request;

    // Check if Tor is running
    if args.check || run_all {
        println!("🔍 Checking if Tor is installed and running...");

        match client.check_proxy(Some(ProxyType::Tor)).await {
            Ok(true) => {
                println!("✅ Tor is installed and working correctly");
            }
            Ok(false) => {
                println!("⚠️ Tor is installed but not working correctly");
                if args.install {
                    install_tor();
                } else {
                    println!("ℹ️ Run with --install to attempt installing Tor");
                }
            }
            Err(e) => {
                println!("❌ Tor error: {}", e);
                if args.install {
                    install_tor();
                } else {
                    println!("ℹ️ Run with --install to attempt installing Tor");
                }
            }
        }
        println!();
    }

    // Try to get IP through Tor
    if args.ip || run_all {
        println!("🌍 Getting IP address through Tor...");
        match client.get_current_ip(Some(ProxyType::Tor)).await {
            Ok(ip) => {
                println!("✅ Current IP through Tor: {}", ip);
            }
            Err(e) => {
                println!("❌ Failed to get IP through Tor: {}", e);
            }
        }
        println!();
    }

    // Make a test request through Tor
    if args.request || run_all {
        println!("🌐 Making test request to {} through Tor...", args.url);
        match client.get(&args.url, None, Some(ProxyType::Tor)).await {
            Ok(response) => {
                println!("✅ Response status: {}", response.status());

                // Try to parse as JSON
                match response.text().await {
                    Ok(text) => {
                        match serde_json::from_str::<serde_json::Value>(&text) {
                            Ok(json) => {
                                println!("📄 Response (JSON):");
                                println!("{}", serde_json::to_string_pretty(&json).unwrap());
                            }
                            Err(_) => {
                                // If not JSON, just show the text
                                if text.len() > 1000 {
                                    println!("📄 Response (first 1000 chars):");
                                    println!("{}", &text[..1000]);
                                } else {
                                    println!("📄 Response:");
                                    println!("{}", text);
                                }
                            }
                        }
                    }
                    Err(e) => {
                        println!("⚠️ Could not read response text: {}", e);
                    }
                }
            }
            Err(e) => {
                println!("❌ Request failed: {}", e);
            }
        }
    }

    Ok(())
}

fn install_tor() {
    println!("📦 Attempting to install Tor...");

    // Detect OS
    #[cfg(target_os = "linux")]
    {
        // Check if we're on Debian/Ubuntu or Fedora/RHEL
        if std::path::Path::new("/etc/debian_version").exists() {
            println!("🐧 Detected Debian/Ubuntu system");
            if let Err(e) = std::process::Command::new("sudo")
                .args(["apt", "update"])
                .status()
            {
                println!("⚠️ Failed to update package lists: {}", e);
                return;
            }

            match std::process::Command::new("sudo")
                .args(["apt", "install", "-y", "tor"])
                .status()
            {
                Ok(status) => {
                    if status.success() {
                        println!("✅ Tor installed successfully");
                        println!("🔄 Starting Tor service...");
                        match std::process::Command::new("sudo")
                            .args(["systemctl", "start", "tor"])
                            .status()
                        {
                            Ok(status) => {
                                if status.success() {
                                    println!("✅ Tor service started");
                                } else {
                                    println!("❌ Failed to start Tor service");
                                }
                            }
                            Err(e) => println!("❌ Failed to start Tor service: {}", e),
                        }
                    } else {
                        println!("❌ Failed to install Tor");
                    }
                }
                Err(e) => println!("❌ Failed to install Tor: {}", e),
            }
        } else if std::path::Path::new("/etc/fedora-release").exists()
            || std::path::Path::new("/etc/redhat-release").exists()
        {
            println!("🐧 Detected Fedora/RHEL system");
            match std::process::Command::new("sudo")
                .args(["dnf", "install", "-y", "tor"])
                .status()
            {
                Ok(status) => {
                    if status.success() {
                        println!("✅ Tor installed successfully");
                        println!("🔄 Starting Tor service...");
                        match std::process::Command::new("sudo")
                            .args(["systemctl", "start", "tor"])
                            .status()
                        {
                            Ok(status) => {
                                if status.success() {
                                    println!("✅ Tor service started");
                                } else {
                                    println!("❌ Failed to start Tor service");
                                }
                            }
                            Err(e) => println!("❌ Failed to start Tor service: {}", e),
                        }
                    } else {
                        println!("❌ Failed to install Tor");
                    }
                }
                Err(e) => println!("❌ Failed to install Tor: {}", e),
            }
        } else {
            println!("❓ Unknown Linux distribution");
            println!("ℹ️ Please install Tor manually using your package manager");
        }
    }

    #[cfg(target_os = "macos")]
    {
        println!("🍎 Detected macOS");
        // Check if brew is installed
        match std::process::Command::new("which").arg("brew").output() {
            Ok(output) => {
                if output.status.success() {
                    println!("🔄 Installing Tor using Homebrew...");
                    match std::process::Command::new("brew")
                        .args(["install", "tor"])
                        .status()
                    {
                        Ok(status) => {
                            if status.success() {
                                println!("✅ Tor installed successfully");
                                println!("🔄 Starting Tor service...");
                                match std::process::Command::new("brew")
                                    .args(["services", "start", "tor"])
                                    .status()
                                {
                                    Ok(status) => {
                                        if status.success() {
                                            println!("✅ Tor service started");
                                        } else {
                                            println!("❌ Failed to start Tor service");
                                        }
                                    }
                                    Err(e) => println!("❌ Failed to start Tor service: {}", e),
                                }
                            } else {
                                println!("❌ Failed to install Tor");
                            }
                        }
                        Err(e) => println!("❌ Failed to install Tor: {}", e),
                    }
                } else {
                    println!("❌ Homebrew not found");
                    println!("ℹ️ Please install Homebrew from https://brew.sh/");
                }
            }
            Err(_) => {
                println!("❌ Homebrew not found");
                println!("ℹ️ Please install Homebrew from https://brew.sh/");
            }
        }
    }

    #[cfg(target_os = "windows")]
    {
        println!("🪟 Detected Windows");
        println!(
            "ℹ️ Please download and install Tor Browser from https://www.torproject.org/download/"
        );
        println!("ℹ️ After installation, Tor will run as a service on port 9050");
    }

    #[cfg(not(any(target_os = "linux", target_os = "macos", target_os = "windows")))]
    {
        println!("❓ Unknown operating system");
        println!("ℹ️ Please install Tor manually for your system");
    }
}
