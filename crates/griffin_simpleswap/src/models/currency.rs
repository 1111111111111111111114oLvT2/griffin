use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Currency {
    pub name: String,
    pub ticker: String,
    pub network: String,
    #[serde(rename = "legacySymbol", default)]
    pub legacy_symbol: Option<String>,
    #[serde(rename = "contractAddress", default)]
    pub contract_address: Option<String>,
    #[serde(rename = "hasExtraId", default)]
    pub has_extra_id: Option<bool>,
    #[serde(rename = "extraId", default)]
    pub extra_id: Option<String>,
    #[serde(default)]
    pub image: Option<String>,
    #[serde(rename = "warningsFrom", default)]
    pub warnings_from: Vec<String>,
    #[serde(rename = "warningsTo", default)]
    pub warnings_to: Vec<String>,
    #[serde(rename = "validationAddress", default)]
    pub validation_address: Option<String>,
    #[serde(rename = "validationExtra", default)]
    pub validation_extra: Option<String>,
    #[serde(rename = "addressExplorer", default)]
    pub address_explorer: Option<String>,
    #[serde(rename = "txExplorer", default)]
    pub tx_explorer: Option<String>,
    #[serde(rename = "confirmationsFrom", default)]
    pub confirmations_from: Option<String>,
    #[serde(rename = "isFiat", default)]
    pub is_fiat: Option<bool>,
    #[serde(rename = "isAvailableFloat", default)]
    pub is_available_float: Option<bool>,
    #[serde(rename = "isAvailableFixed", default)]
    pub is_available_fixed: Option<bool>,
    #[serde(default)]
    pub precision: Option<u32>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CurrencyResponse {
    pub result: Currency,
    #[serde(default)]
    pub trace_id: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CurrenciesResponse {
    pub result: Vec<Currency>,
    #[serde(default)]
    pub trace_id: Option<String>,
}
