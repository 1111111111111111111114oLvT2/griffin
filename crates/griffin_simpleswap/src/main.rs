use griffin_simpleswap::{
    SimpleSwapClient,
    error::{Error, Result},
    models::request::EstimateParams,
};

#[tokio::main]
async fn main() -> Result<()> {
    // Load environment variables from local development or environment
    #[cfg(feature = "dotenv-support")]
    dotenv::dotenv().ok();

    let api_key = std::env::var("SIMPLESWAP_API_KEY")
        .expect("SIMPLESWAP_API_KEY environment variable not set");
    println!("Using API key: {}", api_key);

    let client = SimpleSwapClient::new(Some(api_key))?;
    println!("Client initialized successfully");

    // Get all currencies
    println!("Attempting to fetch currencies...");
    match client.get_all_currencies().await {
        Ok(currencies) => {
            println!("Successfully fetched currencies!");
            println!("Found {} currencies", currencies.result.len());

            // Print the first few currencies as an example
            if !currencies.result.is_empty() {
                let preview_count = 3.min(currencies.result.len());
                println!("First {} currencies:", preview_count);
                for (i, currency) in currencies.result.iter().take(preview_count).enumerate() {
                    println!("  {}. {} ({})", i + 1, currency.name, currency.ticker);
                }
            }
        }
        Err(e) => {
            println!("Error fetching currencies: {:?}", e);
            if let Error::ApiError(msg) = &e {
                println!("API error details: {}", msg);
            }
            return Err(e);
        }
    }

    // Get specific currency info
    println!("\nFetching ETH info...");
    match client.get_currency("eth", "eth").await {
        Ok(eth_info) => {
            println!("ETH info: {}", eth_info.result.name);
        }
        Err(e) => {
            println!("Error fetching ETH info: {:?}", e);
        }
    }

    // Get exchange pairs for ETH
    println!("\nFetching ETH pairs...");
    match client.get_currency_pairs("eth", "eth", false).await {
        Ok(eth_pairs) => {
            println!("ETH pairs count: {}", eth_pairs.result.len());
            // Print a few pairs as example
            if let Some(pairs) = eth_pairs.result.get("eth") {
                println!("First 3 ETH pairs:");
                for (i, pair) in pairs.iter().take(3).enumerate() {
                    println!("  {}. {}", i + 1, pair);
                }
            }
        }
        Err(e) => {
            println!("Error fetching ETH pairs: {:?}", e);
        }
    }

    // Get estimate for ETH to BTC exchange using the new builder pattern
    println!("\nGetting estimate for ETH to BTC exchange...");

    // Create the estimate parameters
    let mut params = EstimateParams::default();
    params.ticker_from("eth");
    params.ticker_to("btc");
    params.network_from("eth");
    params.network_to("btc");
    params.amount("1.0");
    params.fixed(false);
    params.reverse(false);

    match client.get_estimate(params).await {
        Ok(estimate) => {
            if let Some(amount) = &estimate.result.estimated_amount {
                println!("Estimated amount: {}", amount);
            } else {
                println!("Estimated amount: Not provided");
            }

            if let Some(valid_until) = &estimate.result.valid_until {
                println!("Valid until: {}", valid_until);
            } else {
                println!("Valid until: Not provided");
            }

            if let Some(rate_id) = &estimate.result.rate_id {
                println!("Rate ID: {}", rate_id);
            } else {
                println!("Rate ID: Not provided");
            }
        }
        Err(e) => {
            println!("Error getting estimate: {:?}", e);
        }
    }

    Ok(())
}
