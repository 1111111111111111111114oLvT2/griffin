# Griffin Gateway

A flexible HTTP gateway service for routing requests through privacy-focused proxies.

## Quick Start

### Prerequisites

- **For Mullvad Proxy**: Connect to Mullvad VPN using WireGuard protocol
- **For Tor Proxy**: Install Tor service (`sudo apt install tor` on Debian/Ubuntu)

### Run the Gateway Server

```bash
# Start the server on port 3000
cargo run --bin gateway-server

# With logging enabled
RUST_LOG=info cargo run --bin gateway-server
```

### Use the Gateway

With curl:

```bash
# Get your IP through Mullvad
curl "http://localhost:3000/ip?proxy=mullvad"

# Make a request through Tor
curl -X POST http://localhost:3000/proxy \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://api.iplocation.net/?cmd=get-ip", 
    "method": "GET",
    "proxy_type": "tor"
  }'
```

### Rust Client Example

```rust
use griffin_gateway::prelude::*;

#[tokio::main]
async fn main() -> Result<()> {
    let client = GatewayClient::default();
    
    // Get your IP through Mullvad
    let ip = client.get_current_ip(Some(ProxyType::Mullvad)).await?;
    println!("IP via Mullvad: {}", ip);
    
    // Make a request through Tor
    let response = client.get(
        "https://httpbin.org/get",
        None,
        Some(ProxyType::Tor)
    ).await?;
    
    println!("Response: {}", response.text().await?);
    Ok(())
}
```

## Features

- Route HTTP requests through Mullvad or Tor proxies
- Random Mullvad server selection for enhanced privacy
- RESTful API for easy integration
- Command-line tools for testing and direct usage
- Configurable timeouts, retries, and user-agent settings
- Support for all HTTP methods, custom headers, and request bodies

## Table of Contents

- [Installation](#installation)
- [Server Usage](#server-usage)
- [API Endpoints](#api-endpoints)
- [Client Usage](#client-usage)
- [Command-Line Tools](#command-line-tools)
- [Configuration](#configuration)
- [Prerequisites](#prerequisites)
- [Development](#development)
- [Testing](#testing)

## Installation

To build the Griffin Gateway from source:

```bash
# Clone the repository
git clone https://github.com/yourusername/griffin.git
cd griffin/crates/griffin_gateway

# Build the project
cargo build --release
```

## Server Usage

Start the Griffin Gateway server:

```bash
# Run with default settings (Mullvad proxy, port 3000)
cargo run --bin gateway-server

# Specify a different port
cargo run --bin gateway-server -- -p 8080

# Use Tor as the default proxy
cargo run --bin gateway-server -- -x tor

# Enable detailed logging
RUST_LOG=info cargo run --bin gateway-server

# Run as a background service (Linux with systemd)
sudo cp target/release/gateway-server /usr/local/bin/
sudo cp contrib/griffin-gateway.service /etc/systemd/system/
sudo systemctl enable --now griffin-gateway.service
```

### Server Options

```
USAGE:
    gateway-server [OPTIONS]

OPTIONS:
    -p, --port <PORT>                   Port to listen on [default: 3000]
    -x, --proxy <PROXY>                 Default proxy type to use [default: mullvad]
    --mullvad-port <MULLVAD_PORT>       Mullvad SOCKS port [default: 1080]
    --tor-port <TOR_PORT>               Tor SOCKS port [default: 9050]
    -t, --timeout <TIMEOUT>             Request timeout in seconds [default: 30]
    -r, --retries <RETRIES>             Maximum retry attempts [default: 3]
    -h, --help                          Print help information
    -V, --version                       Print version information
```

## API Endpoints

The server exposes the following endpoints:

### `/proxy` (POST)

Proxies an HTTP request through the configured proxy service.

Request body:
```json
{
  "url": "https://api.example.com/endpoint",
  "method": "GET",
  "headers": {
    "User-Agent": "Custom User Agent",
    "Authorization": "Bearer token123"
  },
  "body": "request body content or JSON string",
  "proxy_type": "mullvad" // or "tor"
}
```

Response:
```json
{
  "status": 200,
  "headers": {
    "content-type": "application/json",
    "server": "nginx"
  },
  "body": "response content"
}
```

### `/ip` (GET)

Gets your current IP address through the proxy.

Query parameters:
- `proxy`: Which proxy to use (`mullvad` or `tor`)

Example: `GET /ip?proxy=mullvad`

Response:
```json
{
  "ip": "194.127.167.68",
  "proxy": "mullvad"
}
```

### `/check` (GET)

Checks if the proxy connection is working.

Query parameters:
- `proxy`: Which proxy to check (`mullvad` or `tor`)

Example: `GET /check?proxy=tor`

Response:
```json
{
  "working": true,
  "proxy": "tor"
}
```

### `/health` (GET)

Checks if the server is running.

Response:
```json
{
  "status": "ok"
}
```

## Client Usage

The Griffin Gateway provides a Rust client for programmatic access:

```rust
use griffin_gateway::prelude::*;

#[tokio::main]
async fn main() -> Result<()> {
    // Create a default client (uses Mullvad)
    let client = GatewayClient::default();
    
    // Make a request through Mullvad
    let response = client.get(
        "https://api.example.com/endpoint",
        None,
        Some(ProxyType::Mullvad)
    ).await?;
    
    println!("Status: {}", response.status());
    println!("Body: {}", response.text().await?);
    
    // Get your current IP through Tor
    let ip = client.get_current_ip(Some(ProxyType::Tor)).await?;
    println!("Current IP via Tor: {}", ip);
    
    Ok(())
}
```

For more detailed examples, see:
- [Simple Client](examples/simple.rs) - Basic client usage with both Mullvad and Tor
- [Server and Client](examples/server_client.rs) - Running a server and making requests to it

## Command-Line Tools

The crate includes several command-line tools:

### Gateway CLI

A command-line client for making individual requests:

```bash
# Make a GET request through Mullvad
cargo run --bin gateway-cli -- -u https://api.iplocation.net/?cmd=get-ip -m GET -p mullvad

# Check if the Mullvad proxy is working
cargo run --bin gateway-cli -- --check -p mullvad

# Get your current IP through Tor
cargo run --bin gateway-cli -- --ip -p tor
```

### Test Client

A client for testing the gateway server:

```bash
# Make a request through the gateway server using Mullvad
cargo run --bin gateway-test-client -- -u https://api.example.com/endpoint -p mullvad -s http://localhost:3000

# Get your IP through the gateway server using Tor
cargo run --bin gateway-test-client -- --ip --proxy tor
```

### Mullvad Test

A tool for testing Mullvad server selection:

```bash
# Test multiple requests to see different IPs
cargo run --bin mullvad-test -- -c 5 -d 2
```

### Tor Test

A tool for testing Tor connectivity and installation:

```bash
# Check if Tor is working
cargo run --bin tor-test -- --check

# Install Tor if not already installed
cargo run --bin tor-test -- --check --install

# Test making requests through Tor
cargo run --bin tor-test -- --request
```

## Configuration

The Griffin Gateway is configurable through the `GatewayConfig` struct:

```rust
let config = GatewayConfig {
    proxy: ProxyConfig {
        proxy_type: ProxyType::Mullvad,  // Default proxy type
        tor_port: Some(9050),            // Tor SOCKS port
        mullvad_socks_port: 1080,        // Mullvad SOCKS port
    },
    timeout_seconds: 30,                 // Request timeout
    max_retries: 3,                      // Max retry attempts
    retry_delay_ms: 1000,                // Delay between retries
    user_agent: Some("Custom-Agent/1.0".to_string()), // User agent
};

let client = GatewayClient::new(config);
```

## Prerequisites

### Mullvad VPN

To use the Mullvad proxy:

1. Sign up for a [Mullvad VPN](https://mullvad.net/) account
2. Install the Mullvad VPN client on your system
3. Connect to Mullvad VPN using the WireGuard protocol

The Mullvad SOCKS5 proxy becomes available at `10.64.0.1:1080` when connected.

You can check if Mullvad is properly configured with:
```bash
cargo run --bin mullvad-test -- --check
```

### Tor

To use the Tor proxy:

1. Install the Tor service on your system:
   ```bash
   # Debian/Ubuntu
   sudo apt update && sudo apt install -y tor
   
   # Fedora/RHEL
   sudo dnf install -y tor
   
   # macOS (using Homebrew)
   brew install tor
   ```

2. Start the Tor service:
   ```bash
   # Using systemd
   sudo systemctl start tor
   
   # macOS
   brew services start tor
   ```

The Tor SOCKS5 proxy becomes available at `127.0.0.1:9050` when running.

You can automatically install and check Tor with:
```bash
cargo run --bin tor-test -- --check --install
```

## Development

To work on the Griffin Gateway:

```bash
# Clone the repository
git clone https://github.com/yourusername/griffin.git
cd griffin/crates/griffin_gateway

# Run tests
cargo test

# Run with development features
cargo run --bin gateway-server --features dev
```

## Testing

Run the test suite:

```bash
# Run all tests
cargo test

# Run only Mullvad tests
cargo test mullvad

# Run only Tor tests
cargo test tor
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Troubleshooting

### Common Issues

#### "Failed to connect to Mullvad"
- Make sure Mullvad VPN is connected using WireGuard protocol
- Verify that the SOCKS5 proxy is enabled in Mullvad settings
- Check connection with `cargo run --bin mullvad-test -- --check`

#### "Tor SOCKS proxy is not running"
- Install Tor with `sudo apt install tor` on Debian/Ubuntu
- Start the Tor service with `sudo systemctl start tor`
- Check Tor is working with `cargo run --bin tor-test -- --check`

#### "Address already in use" when starting the server
- Another process is using the port
- Change the port with `cargo run --bin gateway-server -- -p 8080`

#### Slow Tor connections
- Tor is inherently slower than direct connections
- Increase timeout with `--timeout 60` when starting the server