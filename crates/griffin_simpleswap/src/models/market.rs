use serde::{Deserialize, Serialize};

/// Information about a specific market rate
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Rate {
    pub ticker_from: String,
    pub ticker_to: String,
    pub network_from: String,
    pub network_to: String,
    pub min: String,
    pub max: String,
    pub rate: String,
    pub miner_fee: String,
    pub reserve: String,
    pub until_time: String,
    pub rate_id: String,
}

/// Response containing market rate information
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MarketResponse {
    pub result: Vec<Rate>,
    #[serde(default)]
    pub trace_id: Option<String>,
}

/// Filter parameters for market requests
#[derive(Debug, Clone, Default, Serialize)]
pub struct MarketParams {
    #[serde(default)]
    pub fixed: bool,
}

impl MarketParams {
    /// Create new market parameters
    pub fn new(fixed: bool) -> Self {
        Self { fixed }
    }

    /// Build query string for the request
    pub fn build_query(&self) -> String {
        format!("fixed={}", self.fixed)
    }
}
