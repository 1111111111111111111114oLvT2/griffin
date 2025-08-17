use crate::{
    client::SimpleSwapClient,
    error::Result,
    models::currency::{CurrenciesResponse, CurrencyResponse},
};

impl SimpleSwapClient {
    /// Get all supported currencies
    pub async fn get_all_currencies(&self) -> Result<CurrenciesResponse> {
        let response = self.get("currencies").await?;
        serde_json::from_str(&response).map_err(Into::into)
    }

    /// Get currency info by ticker and network
    pub async fn get_currency(&self, ticker: &str, network: &str) -> Result<CurrencyResponse> {
        // If network is empty, only use the ticker
        let endpoint = if network.is_empty() {
            format!("currencies/{}", ticker)
        } else {
            format!("currencies/{}/{}", ticker, network)
        };
        let response = self.get(&endpoint).await?;
        serde_json::from_str(&response).map_err(Into::into)
    }
}
