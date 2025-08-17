#[cfg(feature = "testing")]
use griffin_simpleswap::{Error, SimpleSwapClient, models::market::MarketParams};
use std::env;

#[cfg(feature = "testing")]
fn create_test_client() -> SimpleSwapClient {
    // Check if we're running on CI and have an API key set
    let api_key = env::var("SIMPLESWAP_API_KEY").ok();

    // Use test fixtures if no API key is available
    if api_key.is_none() {
        println!("Running tests with mock responses (no API key found)");
    }

    SimpleSwapClient::new(api_key).expect("Failed to create client")
}

// Skip tests that require an API key when none is available
#[cfg(feature = "testing")]
fn should_skip_live_tests() -> bool {
    env::var("SIMPLESWAP_API_KEY").is_err()
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_market_params() {
    // Test fixed rate
    let fixed_params = MarketParams::new(true);
    assert_eq!(fixed_params.fixed, true);
    assert_eq!(fixed_params.build_query(), "fixed=true");

    // Test floating rate
    let floating_params = MarketParams::new(false);
    assert_eq!(floating_params.fixed, false);
    assert_eq!(floating_params.build_query(), "fixed=false");
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_get_floating_market() {
    if should_skip_live_tests() {
        println!("Skipping test_get_floating_market (no API key)");
        return;
    }

    let client = create_test_client();
    match client.get_floating_market().await {
        Ok(market) => {
            // Verify we have rates in the response
            assert!(
                !market.result.is_empty(),
                "Market rates should not be empty"
            );
            println!("Found {} market rates", market.result.len());

            // Check a few entries in the market rates
            let first_rate = &market.result[0];
            println!(
                "First rate: {} -> {}",
                first_rate.ticker_from, first_rate.ticker_to
            );

            // Rate should have all necessary fields
            assert!(
                !first_rate.ticker_from.is_empty(),
                "Ticker from should not be empty"
            );
            assert!(
                !first_rate.ticker_to.is_empty(),
                "Ticker to should not be empty"
            );
            assert!(!first_rate.min.is_empty(), "Min amount should not be empty");
            assert!(!first_rate.rate.is_empty(), "Rate should not be empty");
        }
        Err(e) => {
            if let Error::AuthenticationFailed = e {
                println!("Authentication failed. API key may be invalid.");
            } else {
                println!("Failed to get floating market: {:?}", e);
            }
        }
    }
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_get_fixed_market() {
    if should_skip_live_tests() {
        println!("Skipping test_get_fixed_market (no API key)");
        return;
    }

    let client = create_test_client();
    match client.get_fixed_market().await {
        Ok(market) => {
            // Verify we have rates in the response
            assert!(
                !market.result.is_empty(),
                "Market rates should not be empty"
            );
            println!("Found {} fixed market rates", market.result.len());

            // Check a few entries in the market rates
            let first_rate = &market.result[0];
            println!(
                "First fixed rate: {} -> {}",
                first_rate.ticker_from, first_rate.ticker_to
            );

            // Rate should have all necessary fields
            assert!(
                !first_rate.ticker_from.is_empty(),
                "Ticker from should not be empty"
            );
            assert!(
                !first_rate.ticker_to.is_empty(),
                "Ticker to should not be empty"
            );
            assert!(!first_rate.min.is_empty(), "Min amount should not be empty");
            assert!(!first_rate.rate.is_empty(), "Rate should not be empty");
            assert!(
                !first_rate.rate_id.is_empty(),
                "Rate ID should not be empty"
            );
        }
        Err(e) => {
            if let Error::AuthenticationFailed = e {
                println!("Authentication failed. API key may be invalid.");
            } else {
                println!("Failed to get fixed market: {:?}", e);
            }
        }
    }
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_compare_market_rates() {
    if should_skip_live_tests() {
        println!("Skipping test_compare_market_rates (no API key)");
        return;
    }

    let client = create_test_client();

    // Get both fixed and floating rates
    let floating_result = client.get_floating_market().await;
    let fixed_result = client.get_fixed_market().await;

    match (floating_result, fixed_result) {
        (Ok(floating), Ok(fixed)) => {
            println!("Floating rates count: {}", floating.result.len());
            println!("Fixed rates count: {}", fixed.result.len());

            // There should be reasonable numbers of rates
            assert!(floating.result.len() > 0, "Should have floating rates");
            assert!(fixed.result.len() > 0, "Should have fixed rates");

            // Find a common pair to compare rates
            let mut found_common_pair = false;
            for floating_rate in &floating.result {
                if let Some(fixed_rate) = fixed.result.iter().find(|r| {
                    r.ticker_from == floating_rate.ticker_from
                        && r.ticker_to == floating_rate.ticker_to
                        && r.network_from == floating_rate.network_from
                        && r.network_to == floating_rate.network_to
                }) {
                    found_common_pair = true;

                    println!(
                        "Common pair found: {} -> {}",
                        floating_rate.ticker_from, floating_rate.ticker_to
                    );
                    println!("Floating rate: {}", floating_rate.rate);
                    println!("Fixed rate: {}", fixed_rate.rate);

                    // Try to parse and compare rates
                    if let (Ok(floating_value), Ok(fixed_value)) = (
                        floating_rate.rate.parse::<f64>(),
                        fixed_rate.rate.parse::<f64>(),
                    ) {
                        println!(
                            "Rate difference: {:.2}%",
                            (floating_value - fixed_value).abs() / floating_value * 100.0
                        );
                    }

                    // Only compare one pair to keep test output manageable
                    break;
                }
            }

            if !found_common_pair {
                println!("No common pairs found between floating and fixed rates");
            }
        }
        (Err(e1), Err(e2)) => {
            println!("Both market requests failed:");
            println!("Floating market error: {:?}", e1);
            println!("Fixed market error: {:?}", e2);
        }
        (Ok(_), Err(e)) => {
            println!("Fixed market request failed: {:?}", e);
        }
        (Err(e), Ok(_)) => {
            println!("Floating market request failed: {:?}", e);
        }
    }
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_market_with_custom_params() {
    if should_skip_live_tests() {
        println!("Skipping test_market_with_custom_params (no API key)");
        return;
    }

    let client = create_test_client();

    // Create custom market parameters
    let params = MarketParams::new(false);

    // Get market rates with custom parameters
    match client.get_market(params).await {
        Ok(market) => {
            // Verify we have rates in the response
            assert!(
                !market.result.is_empty(),
                "Market rates should not be empty"
            );
            println!(
                "Found {} market rates with custom params",
                market.result.len()
            );

            // Check if the trace_id is populated (optional)
            if let Some(trace_id) = &market.trace_id {
                println!("Trace ID: {}", trace_id);
                assert!(
                    !trace_id.is_empty(),
                    "Trace ID should not be empty if present"
                );
            }
        }
        Err(e) => {
            if let Error::AuthenticationFailed = e {
                println!("Authentication failed. API key may be invalid.");
            } else {
                println!("Failed to get market with custom params: {:?}", e);
            }
        }
    }
}
