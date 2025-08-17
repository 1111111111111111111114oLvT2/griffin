use crate::{client::SimpleSwapClient, error::Result, models::request::EstimateParams};
use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use serde_json::Value;

#[derive(Debug, Serialize, Deserialize)]
pub struct EstimateResponse {
    pub result: Estimate,
    #[serde(default)]
    pub trace_id: Option<String>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Estimate {
    #[serde(default)]
    pub rate_id: Option<String>,
    #[serde(default)]
    pub estimated_amount: Option<String>,
    #[serde(default)]
    pub valid_until: Option<DateTime<Utc>>,
    #[serde(flatten)]
    pub extra_fields: Option<Value>,
}

impl SimpleSwapClient {
    /// Get estimated exchange amount
    ///
    /// # Example
    /// ```
    /// # async fn example() -> Result<(), Box<dyn std::error::Error>> {
    /// use griffin_simpleswap::{SimpleSwapClient, models::request::EstimateParams};
    ///
    /// let client = SimpleSwapClient::new(Some("api_key".to_string()))?;
    ///
    /// // Create estimate parameters
    /// let mut params = EstimateParams::default();
    /// params.ticker_from("btc");
    /// params.ticker_to("eth");
    /// params.network_from("btc");
    /// params.network_to("eth");
    /// params.amount("0.1");
    /// params.fixed(false);
    ///
    /// let estimate = client.get_estimate(params).await?;
    /// # Ok(())
    /// # }
    /// ```
    pub async fn get_estimate(&self, params: EstimateParams) -> Result<EstimateResponse> {
        // Ensure network parameters are not empty
        let mut query_params = params;
        if query_params.network_from.is_empty() {
            query_params.network_from = "eth".to_string();
        }
        if query_params.network_to.is_empty() {
            query_params.network_to = "btc".to_string();
        }

        let endpoint = format!("estimates?{}", query_params.build_query());
        let response = self.get(&endpoint).await?;
        serde_json::from_str(&response).map_err(Into::into)
    }

    /// Legacy method for compatibility
    #[deprecated(
        since = "0.2.0",
        note = "Use the builder pattern with get_estimate(params) instead"
    )]
    pub async fn get_estimate_legacy(
        &self,
        ticker_from: &str,
        ticker_to: &str,
        network_from: &str,
        network_to: &str,
        amount: &str,
        fixed: bool,
        reverse: bool,
        custom_fee: Option<f32>,
    ) -> Result<EstimateResponse> {
        let mut params = EstimateParams::default();
        params.ticker_from(ticker_from);
        params.ticker_to(ticker_to);
        params.network_from(network_from);
        params.network_to(network_to);
        params.amount(amount);
        params.fixed(fixed);
        params.reverse(reverse);

        if let Some(fee) = custom_fee {
            params.custom_fee = Some(fee);
        }

        self.get_estimate(params).await
    }
}
