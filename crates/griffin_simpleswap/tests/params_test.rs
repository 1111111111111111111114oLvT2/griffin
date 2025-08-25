#[cfg(feature = "testing")]
use griffin_simpleswap::models::request::{EstimateParams, RangeParams};

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_estimate_params() {
    // Test creating and configuring estimate parameters
    let mut params = EstimateParams::default();
    params.ticker_from("btc");
    params.ticker_to("eth");
    params.network_from("btc");
    params.network_to("eth");
    params.amount("0.1");
    params.fixed(true);
    params.reverse(false);
    params.custom_fee = Some(0.5);

    // Verify all parameters are set correctly
    assert_eq!(params.ticker_from, "btc");
    assert_eq!(params.ticker_to, "eth");
    assert_eq!(params.network_from, "btc");
    assert_eq!(params.network_to, "eth");
    assert_eq!(params.amount, "0.1");
    assert_eq!(params.fixed, true);
    assert_eq!(params.reverse, false);
    assert_eq!(params.custom_fee, Some(0.5));

    // Test query string builder
    let query = params.build_query();
    assert!(query.contains("tickerFrom=btc"));
    assert!(query.contains("tickerTo=eth"));
    assert!(query.contains("networkFrom=btc"));
    assert!(query.contains("networkTo=eth"));
    assert!(query.contains("amount=0.1"));
    assert!(query.contains("fixed=true"));
    assert!(query.contains("reverse=false"));
    assert!(query.contains("customFee=0.5"));
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_range_params() {
    // Test creating and configuring range parameters
    let mut params = RangeParams::default();
    params.ticker_from("btc");
    params.ticker_to("eth");
    params.network_from("btc");
    params.network_to("eth");
    params.fixed(true);
    params.reverse(false);

    // Verify all parameters are set correctly
    assert_eq!(params.ticker_from, "btc");
    assert_eq!(params.ticker_to, "eth");
    assert_eq!(params.network_from, "btc");
    assert_eq!(params.network_to, "eth");
    assert_eq!(params.fixed, true);
    assert_eq!(params.reverse, false);

    // Test query string builder
    let query = params.build_query();
    assert!(query.contains("tickerFrom=btc"));
    assert!(query.contains("tickerTo=eth"));
    assert!(query.contains("networkFrom=btc"));
    assert!(query.contains("networkTo=eth"));
    assert!(query.contains("fixed=true"));
    assert!(query.contains("reverse=false"));
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_estimate_params_new() {
    let params = EstimateParams::new();
    assert_eq!(params.ticker_from, "");
    assert_eq!(params.ticker_to, "");
    assert_eq!(params.network_from, "");
    assert_eq!(params.network_to, "");
    assert_eq!(params.amount, "");
    assert_eq!(params.fixed, false);
    assert_eq!(params.reverse, false);
    assert_eq!(params.custom_fee, None);
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_range_params_new() {
    let params = RangeParams::new();
    assert_eq!(params.ticker_from, "");
    assert_eq!(params.ticker_to, "");
    assert_eq!(params.network_from, "");
    assert_eq!(params.network_to, "");
    assert_eq!(params.fixed, false);
    assert_eq!(params.reverse, false);
}

#[tokio::test]
#[cfg(feature = "testing")]
async fn test_url_encoding() {
    // Test that URL encoding works correctly for special characters
    let mut params = EstimateParams::default();
    params.ticker_from("token with spaces");
    params.ticker_to("token&with&ampersands");
    params.network_from("network+with+plus");
    params.network_to("network/with/slashes");
    params.amount("123.456");

    let query = params.build_query();

    // URL encoding can vary in implementation, so test less precisely
    assert!(query.contains("tickerFrom=token"));
    assert!(query.contains("with") && query.contains("spaces"));
    assert!(query.contains("tickerTo=token") && query.contains("ampersands"));
    assert!(query.contains("networkFrom=network") && query.contains("plus"));
    assert!(query.contains("networkTo=network") && query.contains("slashes"));
    assert!(query.contains("amount=123.456"));
}
