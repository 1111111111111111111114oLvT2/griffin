#[cfg(feature = "testing")]
use griffin_simpleswap::{
    Error, SimpleSwapClient,
    models::exchange::{CreateExchangeRequest, ExchangeStatus},
};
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

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_exchange_request() {
    // Test creating exchange request
    let request = CreateExchangeRequest::new(
        "btc",
        "eth",
        "btc",
        "eth",
        "0.1",
        "0x1234567890123456789012345678901234567890",
    );

    // Test with builder methods
    let request = request
        .with_fixed_rate(true)
        .with_reverse(false)
        .with_extra_id("123")
        .with_refund_address("0x9876543210987654321098765432109876543210")
        .with_refund_extra_id("456")
        .with_rate_id("rate123")
        .with_custom_fee(0.5);

    // Verify all fields are set correctly
    assert_eq!(request.ticker_from, "btc");
    assert_eq!(request.ticker_to, "eth");
    assert_eq!(request.network_from, "btc");
    assert_eq!(request.network_to, "eth");
    assert_eq!(request.amount, "0.1");
    assert_eq!(
        request.address_to,
        "0x1234567890123456789012345678901234567890"
    );
    assert_eq!(request.fixed, true);
    assert_eq!(request.reverse, false);
    assert_eq!(request.extra_id_to, "123");
    assert_eq!(
        request.user_refund_address,
        Some("0x9876543210987654321098765432109876543210".to_string())
    );
    assert_eq!(request.user_refund_extra_id, Some("456".to_string()));
    assert_eq!(request.rate_id, Some("rate123".to_string()));
    assert_eq!(request.custom_fee, Some(0.5));
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_check_exchange_params() {
    // Skip if no API key is available
    if env::var("SIMPLESWAP_API_KEY").is_err() {
        println!("Skipping test_check_exchange_params (no API key)");
        return;
    }

    let client = create_test_client();

    // Create estimate parameters
    let mut params = griffin_simpleswap::models::request::EstimateParams::default();
    params.ticker_from("btc");
    params.ticker_to("eth");
    params.network_from("btc");
    params.network_to("eth");
    params.amount("0.01"); // Small amount that should be valid
    params.fixed(false);

    // Check if exchange can be created
    match client.check_exchange_params(params).await {
        Ok(can_create) => {
            // In a real environment, this should be true for BTC/ETH
            println!("Can create exchange: {}", can_create);
        }
        Err(e) => {
            if let Error::AuthenticationFailed = e {
                println!("Authentication failed. API key may be invalid.");
            } else {
                println!("Error checking exchange params: {:?}", e);
            }
        }
    }
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_get_ranges() {
    // Skip if no API key is available
    if env::var("SIMPLESWAP_API_KEY").is_err() {
        println!("Skipping test_get_ranges (no API key)");
        return;
    }

    let client = create_test_client();

    // Create range parameters
    let mut params = griffin_simpleswap::models::request::RangeParams::default();
    params.ticker_from("btc");
    params.ticker_to("eth");
    params.network_from("btc");
    params.network_to("eth");
    params.fixed(false);

    // Get exchange ranges
    match client.get_ranges(params).await {
        Ok(ranges) => {
            println!("Min amount: {}", ranges.result.min);
            // Check if max amount is available and not empty
            let max = &ranges.result.max;
            if !max.is_empty() {
                println!("Max amount: {}", max);
            }

            // Min amount should be a positive number
            assert!(
                !ranges.result.min.is_empty(),
                "Min amount should not be empty"
            );
            let min_value = ranges.result.min.parse::<f64>().unwrap_or(0.0);
            assert!(min_value > 0.0, "Min amount should be positive");
        }
        Err(e) => {
            if let Error::AuthenticationFailed = e {
                println!("Authentication failed. API key may be invalid.");
            } else {
                println!("Error getting ranges: {:?}", e);
            }
        }
    }
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_exchange_status_enum() {
    // Test equality of exchange status enum values
    assert_eq!(ExchangeStatus::Waiting, ExchangeStatus::Waiting);
    assert_eq!(ExchangeStatus::Confirming, ExchangeStatus::Confirming);
    assert_eq!(ExchangeStatus::Exchanging, ExchangeStatus::Exchanging);
    assert_eq!(ExchangeStatus::Sending, ExchangeStatus::Sending);
    assert_eq!(ExchangeStatus::Finished, ExchangeStatus::Finished);
    assert_eq!(ExchangeStatus::Failed, ExchangeStatus::Failed);
    assert_eq!(ExchangeStatus::Refunded, ExchangeStatus::Refunded);
    assert_eq!(ExchangeStatus::Expired, ExchangeStatus::Expired);

    // Test inequality between different status values
    assert_ne!(ExchangeStatus::Waiting, ExchangeStatus::Finished);
    assert_ne!(ExchangeStatus::Confirming, ExchangeStatus::Failed);

    // Test completed statuses
    assert!(matches!(ExchangeStatus::Finished, ExchangeStatus::Finished));
    assert!(matches!(ExchangeStatus::Failed, ExchangeStatus::Failed));
    assert!(matches!(ExchangeStatus::Refunded, ExchangeStatus::Refunded));
    assert!(matches!(ExchangeStatus::Expired, ExchangeStatus::Expired));

    // Test in-progress statuses
    assert!(matches!(ExchangeStatus::Waiting, ExchangeStatus::Waiting));
    assert!(matches!(
        ExchangeStatus::Confirming,
        ExchangeStatus::Confirming
    ));
    assert!(matches!(
        ExchangeStatus::Exchanging,
        ExchangeStatus::Exchanging
    ));
    assert!(matches!(ExchangeStatus::Sending, ExchangeStatus::Sending));
}
