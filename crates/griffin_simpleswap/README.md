# Griffin SimpleSwap API Client

A Rust client for the SimpleSwap API, providing a clean and idiomatic interface for cryptocurrency exchanges.

## Features

- Full coverage of the SimpleSwap API v3
- Strongly typed requests and responses
- Builder pattern for constructing API requests
- Async/await support with tokio
- Comprehensive error handling
- USDT to SOL exchange utility
- Fluent and idiomatic Rust interface

## Installation

Add this to your `Cargo.toml`:

```toml
[dependencies]
griffin_simpleswap = "0.1.0"
```

## Quick Start

```rust
use griffin_simpleswap::{SimpleSwapClient, error::Result, models::request::{EstimateParams, RequestBuilder}};

#[tokio::main]
async fn main() -> Result<()> {
    // Initialize the client with your API key
    let client = SimpleSwapClient::new(Some("your_api_key".to_string()))?;

    // Get all supported currencies
    let currencies = client.get_all_currencies().await?;
    println!("Supported currencies: {} currencies", currencies.result.len());

    // Build parameters for exchange estimate
    // Create estimate parameters
    let mut params = EstimateParams::default();
    params.ticker_from("btc");
    params.ticker_to("eth");
    params.network_from("btc");
    params.network_to("eth");
    params.amount("0.1");
    params.fixed(false);

    let estimate = client.get_estimate(params).await?;
    println!("Estimated ETH: {}", estimate.result.estimated_amount.unwrap_or_default());

    Ok(())
}
```

## USDT-SOL Exchange Utility

The library includes a specialized utility for exchanging USDT on Solana to native SOL:

```rust
use griffin_simpleswap::{SimpleSwapClient, UsdtSolExt, error::Result};

#[tokio::main]
async fn main() -> Result<()> {
    // Initialize the client
    let client = SimpleSwapClient::new(Some("your_api_key".to_string()))?;

    // Create a USDT-SOL exchanger
    let exchanger = client.usdt_sol_exchanger();

    // Get minimum amount for exchange
    let min_amount = exchanger.get_min_amount().await?;
    println!("Minimum USDT amount: {}", min_amount);

    // Get estimated SOL for 10 USDT
    let estimated_sol = exchanger.get_estimate("10.0").await?;
    println!("Estimated SOL for 10 USDT: {}", estimated_sol);

    // Create an exchange (uncomment to execute)
    // let exchange = exchanger.exchange_usdt_to_sol("10.0", "your_sol_address").await?;
    // println!("Exchange created! ID: {}", exchange.exchange_id);
    // println!("Send USDT to: {}", exchange.deposit_address.unwrap_or_default());

    Ok(())
}
```

## API Documentation

### Client Initialization

```rust
// Initialize with API key
let client = SimpleSwapClient::new(Some("your_api_key".to_string()))?;

// Or initialize without API key (limited functionality)
let client = SimpleSwapClient::new(None)?;

// Use a different base URL
let client = SimpleSwapClient::new(Some("your_api_key".to_string()))?
    .with_base_url("https://custom-api-url.com")?;

// Configure rate limiting
let client = SimpleSwapClient::new(Some("your_api_key".to_string()))?
    .with_rate_limit(100);
```

### Currencies

```rust
// Get all currencies
let currencies = client.get_all_currencies().await?;

// Get specific currency info
let eth_info = client.get_currency("eth", "eth").await?;
```

### Exchange Pairs

```rust
// Get all exchange pairs
let pairs = client.get_all_pairs(false).await?;

// Get pairs for a specific currency
let eth_pairs = client.get_currency_pairs("eth", "eth", false).await?;
```

### Exchange Estimates

```rust
// Create estimate parameters
let mut params = EstimateParams::default();
params.ticker_from("btc");
params.ticker_to("eth");
params.network_from("btc");
params.network_to("eth");
params.amount("0.1");
params.fixed(false);

let estimate = client.get_estimate(params).await?;
```

### Creating Exchanges

```rust
// Create an exchange request
let request = CreateExchangeRequest::new(
    "btc", "eth", "btc", "eth", "0.1", "your_eth_address"
);

// Create the exchange
let exchange = client.create_exchange(&request).await?;

// Get exchange status
let status = client.get_exchange(&exchange.result.public_id).await?;
```

### Market Rates

```rust
// Get market rates for floating exchanges
let market_params = MarketParams::new(false);
let market_info = client.get_market(market_params).await?;

// Or use the convenience methods
let floating_market = client.get_floating_market().await?;
let fixed_market = client.get_fixed_market().await?;
```

## Error Handling

The library provides a comprehensive error type hierarchy:

```rust
match result {
    Ok(data) => println!("Success: {:?}", data),
    Err(Error::ValidationError(msg)) => println!("Validation error: {}", msg),
    Err(Error::ApiError(msg)) => println!("API error: {}", msg),
    Err(Error::AuthenticationFailed) => println!("Authentication failed"),
    Err(Error::RateLimitExceeded) => println!("Rate limit exceeded"),
    Err(Error::NotFound) => println!("Resource not found"),
    Err(err) => println!("Other error: {}", err),
}
```

## Testing

When running tests for this library, you must enable the `testing` feature:

```bash
cargo test --features testing
```

This feature enables access to internal methods that are used by the test suite.
