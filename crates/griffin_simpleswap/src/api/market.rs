use crate::{
    client::SimpleSwapClient,
    error::Result,
    models::market::{MarketParams, MarketResponse},
};

impl SimpleSwapClient {
    /// Get market information with all rates
    ///
    /// This endpoint returns information about all supported markets,
    /// including rates, min/max amounts, and other details.
    ///
    /// # Example
    /// ```
    /// # async fn example() -> Result<(), Box<dyn std::error::Error>> {
    /// use griffin_simpleswap::{SimpleSwapClient, models::market::MarketParams};
    ///
    /// let client = SimpleSwapClient::new(Some("api_key".to_string()))?;
    ///
    /// // Get market rates for floating exchanges
    /// let market_params = MarketParams::new(false);
    /// let market_info = client.get_market(market_params).await?;
    ///
    /// // Alternatively for fixed rate exchanges
    /// let fixed_market_params = MarketParams::new(true);
    /// let fixed_market_info = client.get_market(fixed_market_params).await?;
    /// # Ok(())
    /// # }
    /// ```
    pub async fn get_market(&self, params: MarketParams) -> Result<MarketResponse> {
        let endpoint = format!("market?{}", params.build_query());
        let response = self.get(&endpoint).await?;
        serde_json::from_str(&response).map_err(Into::into)
    }

    /// Get market information with floating rates
    ///
    /// This is a convenience method for getting market information with floating rates.
    pub async fn get_floating_market(&self) -> Result<MarketResponse> {
        self.get_market(MarketParams::new(false)).await
    }

    /// Get market information with fixed rates
    ///
    /// This is a convenience method for getting market information with fixed rates.
    pub async fn get_fixed_market(&self) -> Result<MarketResponse> {
        self.get_market(MarketParams::new(true)).await
    }
}
