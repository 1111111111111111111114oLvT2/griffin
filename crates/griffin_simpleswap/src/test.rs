//! Internal unit tests for the SimpleSwap client

#[cfg(test)]
mod client_tests {
    use crate::client::SimpleSwapClient;
    use crate::error::Result;

    #[test]
    fn test_client_creation() {
        // Test creating client without API key
        let client = SimpleSwapClient::new(None);
        assert!(client.is_ok());

        // Test creating client with API key
        let client = SimpleSwapClient::new(Some("test_key".to_string()));
        assert!(client.is_ok());
    }

    #[test]
    fn test_base_url_configuration() -> Result<()> {
        // Test default base URL
        let client = SimpleSwapClient::new(None)?;

        // Test custom base URL
        let _client = client.with_base_url("https://example.com")?;

        // Test invalid base URL
        let invalid_result = SimpleSwapClient::new(None)?.with_base_url("invalid\\url");
        assert!(invalid_result.is_err());

        Ok(())
    }

    #[test]
    fn test_rate_limit_configuration() -> Result<()> {
        // Test default rate limit
        let client = SimpleSwapClient::new(None)?;

        // Test custom rate limit
        let _client = client.with_rate_limit(100);

        Ok(())
    }
}

#[cfg(test)]
mod usdt_sol_tests {
    use crate::{SimpleSwapClient, UsdtSolExchangeConfig, UsdtSolExt};

    #[test]
    fn test_exchanger_creation() -> crate::error::Result<()> {
        let client = SimpleSwapClient::new(None)?;

        // Test creating with default config
        let _exchanger = client.usdt_sol_exchanger();

        // Test creating with custom config
        let custom_config = UsdtSolExchangeConfig {
            fixed_rate: true,
            custom_fee: Some(0.5),
            max_polling_attempts: 50,
            polling_interval_seconds: 10,
            refund_address: Some("refund_address".to_string()),
            validate_currencies: false,
        };

        let _custom_exchanger = client.usdt_sol_exchanger_with_config(custom_config);

        Ok(())
    }
}
