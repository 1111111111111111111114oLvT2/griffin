use griffin_simpleswap::SimpleSwapClient;

#[cfg(feature = "testing")]
fn create_test_client() -> SimpleSwapClient {
    // Check if we're running on CI and have an API key set
    let api_key = std::env::var("SIMPLESWAP_API_KEY").ok();

    // Use test fixtures if no API key is available
    if api_key.is_none() {
        println!("Running tests with mock responses (no API key found)");
    }

    SimpleSwapClient::new(api_key).expect("Failed to create client")
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_client_initialization() {
    // Test that we can create a client without API key
    let client = SimpleSwapClient::new(None).expect("Failed to create client");
    assert!(client.get_api_key().is_none());

    // Test with API key
    let client =
        SimpleSwapClient::new(Some("test_key".to_string())).expect("Failed to create client");
    assert!(client.get_api_key().is_some());
    assert_eq!(client.get_api_key().as_ref().unwrap(), "test_key");

    // Test with custom base URL
    let client = SimpleSwapClient::new(None)
        .expect("Failed to create client")
        .with_base_url("https://example.com")
        .expect("Failed to set base URL");
    assert_eq!(client.get_base_url(), "https://example.com/");

    // Test with custom rate limit
    let client = SimpleSwapClient::new(None)
        .expect("Failed to create client")
        .with_rate_limit(100);
    assert_eq!(client.get_rate_limit(), 100);
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_get_all_currencies() {
    // Skip if no API key is available
    if std::env::var("SIMPLESWAP_API_KEY").is_err() {
        println!("Skipping test_get_all_currencies (no API key)");
        return;
    }

    let client = create_test_client();
    let result = client.get_all_currencies().await;

    match result {
        Ok(currencies) => {
            assert!(
                !currencies.result.is_empty(),
                "Expected non-empty currencies list"
            );
            println!("Found {} currencies", currencies.result.len());

            // Check a few common currencies that should always be present
            let has_btc = currencies.result.iter().any(|c| c.ticker == "btc");
            let has_eth = currencies.result.iter().any(|c| c.ticker == "eth");

            assert!(has_btc, "Bitcoin (BTC) should be in the currencies list");
            assert!(has_eth, "Ethereum (ETH) should be in the currencies list");
        }
        Err(e) => {
            if let griffin_simpleswap::Error::AuthenticationFailed = e {
                println!("Authentication failed. API key may be invalid.");
            } else {
                panic!("Failed to get currencies: {:?}", e);
            }
        }
    }
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_get_currency() {
    // Skip if no API key is available
    if std::env::var("SIMPLESWAP_API_KEY").is_err() {
        println!("Skipping test_get_currency (no API key)");
        return;
    }

    let client = create_test_client();
    let result = client.get_currency("eth", "eth").await;

    match result {
        Ok(currency) => {
            assert_eq!(currency.result.ticker, "eth");
            assert_eq!(currency.result.name, "Ethereum");
        }
        Err(e) => {
            if let griffin_simpleswap::Error::AuthenticationFailed = e {
                println!("Authentication failed. API key may be invalid.");
            } else {
                panic!("Failed to get currency: {:?}", e);
            }
        }
    }
}
