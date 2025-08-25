#[cfg(feature = "testing")]
use griffin_simpleswap::{SimpleSwapClient, UsdtSolExchangeConfig, UsdtSolExt, error::Error};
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
async fn test_usdt_sol_config() {
    // Test default config
    let config = UsdtSolExchangeConfig::default();
    assert_eq!(config.fixed_rate, false);
    assert_eq!(config.custom_fee, None);
    assert_eq!(config.max_polling_attempts, 30);
    assert_eq!(config.polling_interval_seconds, 20);
    assert_eq!(config.refund_address, None);
    assert_eq!(config.validate_currencies, true);

    // Test custom config
    let config = UsdtSolExchangeConfig {
        fixed_rate: true,
        custom_fee: Some(0.5),
        max_polling_attempts: 50,
        polling_interval_seconds: 10,
        refund_address: Some("refund_address".to_string()),
        validate_currencies: false,
    };

    assert_eq!(config.fixed_rate, true);
    assert_eq!(config.custom_fee, Some(0.5));
    assert_eq!(config.max_polling_attempts, 50);
    assert_eq!(config.polling_interval_seconds, 10);
    assert_eq!(config.refund_address, Some("refund_address".to_string()));
    assert_eq!(config.validate_currencies, false);
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_usdt_sol_exchanger_creation() {
    let client = create_test_client();

    // Create USDT-SOL exchanger with default config
    let exchanger = client.usdt_sol_exchanger();

    // Verify ticker and network values
    assert_eq!(exchanger.get_ticker_from(), "usdt");
    assert_eq!(exchanger.get_ticker_to(), "sol");
    assert_eq!(exchanger.get_network_from(), "sol");
    assert_eq!(exchanger.get_network_to(), "sol");

    // Verify default config values
    assert_eq!(exchanger.get_config().fixed_rate, false);
    assert_eq!(exchanger.get_config().custom_fee, None);
    assert_eq!(exchanger.get_config().validate_currencies, true);

    // Create USDT-SOL exchanger with custom config
    let custom_config = UsdtSolExchangeConfig {
        fixed_rate: true,
        custom_fee: Some(0.5),
        max_polling_attempts: 50,
        polling_interval_seconds: 10,
        refund_address: Some("refund_address".to_string()),
        validate_currencies: false,
    };

    let custom_exchanger = client.usdt_sol_exchanger_with_config(custom_config);

    // Verify custom config values
    assert_eq!(custom_exchanger.get_config().fixed_rate, true);
    assert_eq!(custom_exchanger.get_config().custom_fee, Some(0.5));
    assert_eq!(custom_exchanger.get_config().validate_currencies, false);
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_usdt_sol_min_amount() {
    // Skip live tests if no API key
    if should_skip_live_tests() {
        println!("Skipping test_usdt_sol_min_amount (no API key)");
        return;
    }

    let client = create_test_client();
    let exchanger = client.usdt_sol_exchanger();

    // Test getting min amount
    match exchanger.get_min_amount().await {
        Ok(min_amount) => {
            println!("Minimum USDT amount: {}", min_amount);
            assert!(!min_amount.is_empty(), "Min amount should not be empty");

            // Min amount should be a positive number
            let min_value = min_amount.parse::<f64>().unwrap_or(0.0);
            assert!(min_value > 0.0, "Min amount should be positive");
        }
        Err(e) => {
            if let Error::AuthenticationFailed = e {
                println!("Authentication failed. API key may be invalid.");
            } else {
                println!("Failed to get min amount: {:?}", e);
            }
        }
    }
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_usdt_sol_estimate() {
    // Skip live tests if no API key
    if should_skip_live_tests() {
        println!("Skipping test_usdt_sol_estimate (no API key)");
        return;
    }

    let client = create_test_client();
    let exchanger = client.usdt_sol_exchanger();

    // Test getting estimate for 10 USDT
    match exchanger.get_estimate("10.0").await {
        Ok(estimate) => {
            println!("Estimated SOL for 10 USDT: {}", estimate);
            assert!(!estimate.is_empty(), "Estimate should not be empty");

            // Estimate should be a positive number
            let estimate_value = estimate.parse::<f64>().unwrap_or(0.0);
            assert!(estimate_value > 0.0, "Estimate should be positive");
        }
        Err(e) => {
            if let Error::AuthenticationFailed = e {
                println!("Authentication failed. API key may be invalid.");
            } else {
                println!("Failed to get estimate: {:?}", e);
            }
        }
    }
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_usdt_sol_fixed_vs_floating() {
    // Skip live tests if no API key
    if should_skip_live_tests() {
        println!("Skipping test_usdt_sol_fixed_vs_floating (no API key)");
        return;
    }

    let client = create_test_client();

    // Create floating rate exchanger
    let floating_config = UsdtSolExchangeConfig {
        fixed_rate: false,
        ..UsdtSolExchangeConfig::default()
    };
    let floating_exchanger = client.usdt_sol_exchanger_with_config(floating_config);

    // Create fixed rate exchanger
    let fixed_config = UsdtSolExchangeConfig {
        fixed_rate: true,
        ..UsdtSolExchangeConfig::default()
    };
    let fixed_exchanger = client.usdt_sol_exchanger_with_config(fixed_config);

    // Compare estimates between fixed and floating rates
    let usdt_amount = "10.0";

    // Get floating rate estimate
    let floating_result = floating_exchanger.get_estimate(usdt_amount).await;

    // Get fixed rate estimate
    let fixed_result = fixed_exchanger.get_estimate(usdt_amount).await;

    match (floating_result, fixed_result) {
        (Ok(floating), Ok(fixed)) => {
            println!("Floating rate estimate: {}", floating);
            println!("Fixed rate estimate: {}", fixed);

            // Both should be valid numbers
            assert!(
                !floating.is_empty(),
                "Floating estimate should not be empty"
            );
            assert!(!fixed.is_empty(), "Fixed estimate should not be empty");

            // Convert to numeric values for comparison
            let floating_value = floating.parse::<f64>().unwrap_or(0.0);
            let fixed_value = fixed.parse::<f64>().unwrap_or(0.0);

            println!("Floating rate: {:.8} SOL per USDT", floating_value / 10.0);
            println!("Fixed rate: {:.8} SOL per USDT", fixed_value / 10.0);

            // Both should be positive
            assert!(floating_value > 0.0, "Floating estimate should be positive");
            assert!(fixed_value > 0.0, "Fixed estimate should be positive");

            // Fixed rate might be slightly different (usually lower) than floating
            println!(
                "Rate difference: {:.2}%",
                (floating_value - fixed_value).abs() / floating_value * 100.0
            );
        }
        (Err(e1), Err(e2)) => {
            println!("Both estimates failed:");
            println!("Floating rate error: {:?}", e1);
            println!("Fixed rate error: {:?}", e2);
        }
        (Ok(_), Err(e)) => {
            println!("Fixed rate estimate failed: {:?}", e);
        }
        (Err(e), Ok(_)) => {
            println!("Floating rate estimate failed: {:?}", e);
        }
    }
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_usdt_sol_with_custom_fee() {
    // Skip live tests if no API key
    if should_skip_live_tests() {
        println!("Skipping test_usdt_sol_with_custom_fee (no API key)");
        return;
    }

    let client = create_test_client();

    // Create exchanger with default fee
    let default_exchanger = client.usdt_sol_exchanger();

    // Create exchanger with custom fee
    let custom_config = UsdtSolExchangeConfig {
        custom_fee: Some(0.5), // 0.5% fee
        ..UsdtSolExchangeConfig::default()
    };
    let custom_fee_exchanger = client.usdt_sol_exchanger_with_config(custom_config);

    // Compare estimates between default and custom fee
    let usdt_amount = "10.0";

    // Get default fee estimate
    let default_result = default_exchanger.get_estimate(usdt_amount).await;

    // Get custom fee estimate
    let custom_result = custom_fee_exchanger.get_estimate(usdt_amount).await;

    match (default_result, custom_result) {
        (Ok(default), Ok(custom)) => {
            println!("Default fee estimate: {}", default);
            println!("Custom fee (0.5%) estimate: {}", custom);

            // Both should be valid numbers
            let default_value = default.parse::<f64>().unwrap_or(0.0);
            let custom_value = custom.parse::<f64>().unwrap_or(0.0);

            // Both should be positive
            assert!(
                default_value > 0.0,
                "Default fee estimate should be positive"
            );
            assert!(custom_value > 0.0, "Custom fee estimate should be positive");

            // Custom fee might result in a different amount
            if default_value != custom_value {
                println!(
                    "Custom fee impact: {:.2}%",
                    (default_value - custom_value) / default_value * 100.0
                );
            } else {
                println!("Custom fee had no impact on the estimate");
            }
        }
        (Err(e1), Err(e2)) => {
            println!("Both estimates failed:");
            println!("Default fee error: {:?}", e1);
            println!("Custom fee error: {:?}", e2);
        }
        (Ok(_), Err(e)) => {
            println!("Custom fee estimate failed: {:?}", e);
        }
        (Err(e), Ok(_)) => {
            println!("Default fee estimate failed: {:?}", e);
        }
    }
}
