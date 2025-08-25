use crate::{client::SimpleSwapClient, error::Result};
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
pub struct PairsResponse {
    pub result: std::collections::HashMap<String, Vec<String>>,
    #[serde(default)]
    pub trace_id: Option<String>,
}

impl SimpleSwapClient {
    /// Get all active exchange pairs
    pub async fn get_all_pairs(&self, fixed: bool) -> Result<PairsResponse> {
        let endpoint = format!("pairs?fixed={}", fixed);
        let response = self.get(&endpoint).await?;
        serde_json::from_str(&response).map_err(Into::into)
    }

    /// Get exchange pairs from currency
    pub async fn get_currency_pairs(
        &self,
        ticker: &str,
        network: &str,
        fixed: bool,
    ) -> Result<PairsResponse> {
        let endpoint = format!("pairs/{}/{}?fixed={}", ticker, network, fixed);
        let response = self.get(&endpoint).await?;
        serde_json::from_str(&response).map_err(Into::into)
    }
}
