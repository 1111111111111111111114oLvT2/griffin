use crate::models::currency::Currency;
use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::HashMap;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "camelCase")]
pub enum ExchangeStatus {
    #[serde(rename = "waiting")]
    Waiting,
    #[serde(rename = "confirming")]
    Confirming,
    #[serde(rename = "exchanging")]
    Exchanging,
    #[serde(rename = "sending")]
    Sending,
    #[serde(rename = "finished")]
    Finished,
    #[serde(rename = "failed")]
    Failed,
    #[serde(rename = "refunded")]
    Refunded,
    #[serde(rename = "expired")]
    Expired,
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ExchangeRequest {
    #[serde(default)]
    pub fixed: bool,
    pub ticker_from: String,
    pub ticker_to: String,
    pub amount: String,
    pub network_from: String,
    pub network_to: String,
    #[serde(default)]
    pub reverse: bool,
    pub address_to: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub extra_id_to: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub user_refund_address: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub user_refund_extra_id: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub rate_id: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub custom_fee: Option<f32>,
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreateExchangeRequest {
    #[serde(default)]
    pub fixed: bool,
    pub ticker_from: String,
    pub ticker_to: String,
    pub amount: String,
    pub network_from: String,
    pub network_to: String,
    #[serde(default)]
    pub reverse: bool,
    pub address_to: String,
    #[serde(default, skip_serializing_if = "String::is_empty")]
    pub extra_id_to: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub user_refund_address: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub user_refund_extra_id: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub rate_id: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub custom_fee: Option<f32>,
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ConfirmExchangeRequest {
    pub public_id: String,
    pub tx_from: String,
    pub provider_user_deposit_address: String,
    pub target_address: String,
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ExchangeCurrencies {
    pub currency_from: Currency,
    pub currency_to: Currency,
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Exchange {
    pub public_id: String,
    #[serde(default)]
    pub r#type: String,
    pub status: ExchangeStatus,
    pub ticker_from: String,
    pub ticker_to: String,
    pub network_from: String,
    pub network_to: String,
    pub amount_from: String,
    pub amount_to: String,
    #[serde(default)]
    pub address_from: String,
    pub address_to: String,
    #[serde(default)]
    pub extra_id_from: String,
    #[serde(default)]
    pub extra_id_to: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub user_refund_address: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub user_refund_extra_id: Option<String>,
    #[serde(default)]
    pub tx_from: String,
    #[serde(default)]
    pub tx_to: String,
    pub created_at: DateTime<Utc>,
    pub updated_at: DateTime<Utc>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub valid_until: Option<DateTime<Utc>>,
    pub currencies: ExchangeCurrencies,
    #[serde(flatten)]
    pub extra_fields: Option<HashMap<String, Value>>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct ExchangeResponse {
    pub result: Exchange,
    #[serde(default)]
    pub trace_id: Option<String>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct ExchangeList {
    pub result: Vec<Exchange>,
    #[serde(default)]
    pub trace_id: Option<String>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct CheckExchangeResponse {
    pub result: CheckExchangeResult,
    #[serde(default)]
    pub trace_id: Option<String>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct CheckExchangeResult {
    pub can_create: bool,
}

// Helper functions for creating exchange requests
impl CreateExchangeRequest {
    pub fn new(
        ticker_from: &str,
        ticker_to: &str,
        network_from: &str,
        network_to: &str,
        amount: &str,
        address_to: &str,
    ) -> Self {
        Self {
            fixed: false,
            ticker_from: ticker_from.to_string(),
            ticker_to: ticker_to.to_string(),
            amount: amount.to_string(),
            network_from: network_from.to_string(),
            network_to: network_to.to_string(),
            reverse: false,
            address_to: address_to.to_string(),
            extra_id_to: String::new(),
            user_refund_address: None,
            user_refund_extra_id: None,
            rate_id: None,
            custom_fee: None,
        }
    }

    pub fn with_fixed_rate(mut self, fixed: bool) -> Self {
        self.fixed = fixed;
        self
    }

    pub fn with_reverse(mut self, reverse: bool) -> Self {
        self.reverse = reverse;
        self
    }

    pub fn with_extra_id(mut self, extra_id: &str) -> Self {
        self.extra_id_to = extra_id.to_string();
        self
    }

    pub fn with_refund_address(mut self, address: &str) -> Self {
        self.user_refund_address = Some(address.to_string());
        self
    }

    pub fn with_refund_extra_id(mut self, extra_id: &str) -> Self {
        self.user_refund_extra_id = Some(extra_id.to_string());
        self
    }

    pub fn with_rate_id(mut self, rate_id: &str) -> Self {
        self.rate_id = Some(rate_id.to_string());
        self
    }

    pub fn with_custom_fee(mut self, fee: f32) -> Self {
        self.custom_fee = Some(fee);
        self
    }
}
