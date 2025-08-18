use crate::{
    client::SimpleSwapClient,
    error::Result,
    models::{
        exchange::{
            ConfirmExchangeRequest, CreateExchangeRequest, ExchangeList, ExchangeResponse,
            ExchangeStatus,
        },
        request::CheckExchangeParams,
    },
};
use chrono::DateTime;
use serde_json::Value;
use std::collections::HashMap;
use uuid::Uuid;

impl SimpleSwapClient {
    /// Check if exchange can be created with the given parameters
    ///
    /// # Example
    /// ```
    /// # async fn example() -> Result<(), Box<dyn std::error::Error>> {
    /// use griffin_simpleswap::{SimpleSwapClient, models::request::CheckExchangeParams};
    ///
    /// let client = SimpleSwapClient::new(Some("api_key".to_string()))?;
    ///
    /// // Create parameters
    /// let mut params = CheckExchangeParams::default();
    /// params
    ///     .ticker_from("btc")
    ///     .ticker_to("eth")
    ///     .network_from("btc")
    ///     .network_to("eth")
    ///     .amount("0.1")
    ///     .fixed(false);
    ///
    /// let can_create = client.check_exchange_params(params).await?;
    /// # Ok(())
    /// # }
    /// ```
    pub async fn check_exchange_params(&self, params: CheckExchangeParams) -> Result<bool> {
        let endpoint = format!("exchanges/check?{}", params.build_query());

        let response = self.get(&endpoint).await?;
        let parsed: HashMap<String, Value> = serde_json::from_str(&response)?;

        if let Some(result) = parsed.get("result")
            && let Some(can_create) = result.get("canCreate")
        {
            return Ok(can_create.as_bool().unwrap_or(false));
        }

        Ok(false)
    }

    /// Legacy method for compatibility
    #[deprecated(
        since = "0.2.0",
        note = "Use the builder pattern with check_exchange_params(params) instead"
    )]
    pub async fn check_exchange_params_legacy(
        &self,
        ticker_from: &str,
        ticker_to: &str,
        network_from: &str,
        network_to: &str,
        amount: &str,
        fixed: bool,
        reverse: bool,
    ) -> Result<bool> {
        let mut params = CheckExchangeParams::default();
        params.ticker_from(ticker_from);
        params.ticker_to(ticker_to);
        params.network_from(network_from);
        params.network_to(network_to);
        params.amount(amount);
        params.fixed(fixed);
        params.reverse(reverse);

        self.check_exchange_params(params).await
    }

    /// Get exchange by ID
    pub async fn get_exchange(&self, public_id: &str) -> Result<ExchangeResponse> {
        let endpoint = format!("exchanges/{}", public_id);
        let response = self.get(&endpoint).await?;
        serde_json::from_str(&response).map_err(Into::into)
    }

    /// Get all exchanges for the API key
    pub async fn get_exchanges(
        &self,
        limit: Option<u32>,
        offset: Option<u32>,
        start_date: Option<DateTime<chrono::Utc>>,
        finish_date: Option<DateTime<chrono::Utc>>,
    ) -> Result<ExchangeList> {
        let mut endpoint = "exchanges".to_string();
        let mut params = Vec::new();

        if let Some(limit_value) = limit {
            params.push(format!("limit={}", limit_value));
        }

        if let Some(offset_value) = offset {
            params.push(format!("offset={}", offset_value));
        }

        if let Some(start) = start_date {
            params.push(format!("startDate={}", start.to_rfc3339()));
        }

        if let Some(finish) = finish_date {
            params.push(format!("finishDate={}", finish.to_rfc3339()));
        }

        if !params.is_empty() {
            endpoint = format!("{}?{}", endpoint, params.join("&"));
        }

        let response = self.get(&endpoint).await?;
        serde_json::from_str(&response).map_err(Into::into)
    }

    /// Create a new exchange
    pub async fn create_exchange(
        &self,
        request: &CreateExchangeRequest,
    ) -> Result<ExchangeResponse> {
        let response = self.post("exchanges", request).await?;
        serde_json::from_str(&response).map_err(Into::into)
    }

    /// Confirm an exchange
    pub async fn confirm_exchange(
        &self,
        request: &ConfirmExchangeRequest,
    ) -> Result<ConfirmExchangeRequest> {
        let response = self.put("exchanges", request).await?;
        serde_json::from_str(&response).map_err(Into::into)
    }

    /// Generate a random exchange ID
    pub fn generate_exchange_id(&self) -> String {
        Uuid::new_v4().to_string()
    }

    /// Check if exchange is completed
    pub async fn is_exchange_completed(&self, public_id: &str) -> Result<bool> {
        let exchange = self.get_exchange(public_id).await?;

        Ok(matches!(
            exchange.result.status,
            ExchangeStatus::Finished | ExchangeStatus::Failed
        ))
    }
}
