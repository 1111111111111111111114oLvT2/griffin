use crate::{client::SimpleSwapClient, error::Result, models::request::RangeParams};
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
pub struct RangeResult {
    pub min: String,
    pub max: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct RangeResponse {
    pub result: RangeResult,
    #[serde(default)]
    pub trace_id: Option<String>,
}

impl SimpleSwapClient {
    /// Get min and max exchange amounts for a currency pair
    ///
    /// # Example
    /// ```
    /// # async fn example() -> Result<(), Box<dyn std::error::Error>> {
    /// use griffin_simpleswap::{SimpleSwapClient, models::request::RangeParams};
    ///
    /// let client = SimpleSwapClient::new(Some("api_key".to_string()))?;
    ///
    /// // Create parameters
    /// let mut params = RangeParams::default();
    /// params.ticker_from("btc");
    /// params.ticker_to("eth");
    /// params.network_from("btc");
    /// params.network_to("eth");
    /// params.fixed(false);
    ///
    /// let ranges = client.get_ranges(params).await?;
    /// # Ok(())
    /// # }
    /// ```
    pub async fn get_ranges(&self, params: RangeParams) -> Result<RangeResponse> {
        let endpoint = format!("ranges?{}", params.build_query());

        let response = self.get(&endpoint).await?;
        serde_json::from_str(&response).map_err(Into::into)
    }

    /// Legacy method for compatibility
    #[deprecated(
        since = "0.2.0",
        note = "Use the builder pattern with get_ranges(params) instead"
    )]
    pub async fn get_ranges_legacy(
        &self,
        ticker_from: &str,
        ticker_to: &str,
        network_from: &str,
        network_to: &str,
        fixed: bool,
        reverse: bool,
    ) -> Result<RangeResponse> {
        let mut params = RangeParams::default();
        params.ticker_from(ticker_from);
        params.ticker_to(ticker_to);
        params.network_from(network_from);
        params.network_to(network_to);
        params.fixed(fixed);
        params.reverse(reverse);

        self.get_ranges(params).await
    }
}
