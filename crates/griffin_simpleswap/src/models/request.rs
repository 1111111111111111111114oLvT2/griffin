use serde::Serialize;

/// Parameters for estimate requests
#[derive(Debug, Clone, Default, Serialize)]
pub struct EstimateParams {
    #[serde(rename = "tickerFrom")]
    pub ticker_from: String,

    #[serde(rename = "tickerTo")]
    pub ticker_to: String,

    #[serde(rename = "networkFrom")]
    pub network_from: String,

    #[serde(rename = "networkTo")]
    pub network_to: String,

    pub amount: String,

    #[serde(default)]
    pub fixed: bool,

    #[serde(default)]
    pub reverse: bool,

    #[serde(skip_serializing_if = "Option::is_none", rename = "customFee")]
    pub custom_fee: Option<f32>,
}

impl EstimateParams {
    /// Set the ticker of the source currency
    pub fn ticker_from(&mut self, value: &str) -> &mut Self {
        self.ticker_from = value.to_string();
        self
    }

    /// Set the ticker of the destination currency
    pub fn ticker_to(&mut self, value: &str) -> &mut Self {
        self.ticker_to = value.to_string();
        self
    }

    /// Set the network of the source currency
    pub fn network_from(&mut self, value: &str) -> &mut Self {
        self.network_from = value.to_string();
        self
    }

    /// Set the network of the destination currency
    pub fn network_to(&mut self, value: &str) -> &mut Self {
        self.network_to = value.to_string();
        self
    }
}

impl EstimateParams {
    /// Set the amount to exchange
    pub fn amount(&mut self, value: &str) -> &mut Self {
        self.amount = value.to_string();
        self
    }

    /// Set whether to use fixed rate
    pub fn fixed(&mut self, value: bool) -> &mut Self {
        self.fixed = value;
        self
    }

    /// Set whether to reverse the estimate
    pub fn reverse(&mut self, value: bool) -> &mut Self {
        self.reverse = value;
        self
    }

    /// Set a custom fee
    pub fn custom_fee(&mut self, value: f32) -> &mut Self {
        self.custom_fee = Some(value);
        self
    }

    /// Build query string for the request
    pub fn build_query(&self) -> String {
        let mut query = format!(
            "tickerFrom={}&tickerTo={}&networkFrom={}&networkTo={}&amount={}&fixed={}&reverse={}",
            self.ticker_from,
            self.ticker_to,
            self.network_from,
            self.network_to,
            self.amount,
            self.fixed,
            self.reverse
        );

        if let Some(fee) = self.custom_fee {
            query.push_str(&format!("&customFee={}", fee));
        }

        query
    }
}

impl EstimateParams {
    /// Create a new instance of EstimateParams
    pub fn new() -> Self {
        Self::default()
    }
}

/// Parameters for range (min/max) requests
#[derive(Debug, Clone, Default, Serialize)]
pub struct RangeParams {
    #[serde(rename = "tickerFrom")]
    pub ticker_from: String,

    #[serde(rename = "tickerTo")]
    pub ticker_to: String,

    #[serde(rename = "networkFrom")]
    pub network_from: String,

    #[serde(rename = "networkTo")]
    pub network_to: String,

    #[serde(default)]
    pub fixed: bool,

    #[serde(default)]
    pub reverse: bool,
}

impl RangeParams {
    /// Set the ticker of the source currency
    pub fn ticker_from(&mut self, value: &str) -> &mut Self {
        self.ticker_from = value.to_string();
        self
    }

    /// Set the ticker of the destination currency
    pub fn ticker_to(&mut self, value: &str) -> &mut Self {
        self.ticker_to = value.to_string();
        self
    }

    /// Set the network of the source currency
    pub fn network_from(&mut self, value: &str) -> &mut Self {
        self.network_from = value.to_string();
        self
    }

    /// Set the network of the destination currency
    pub fn network_to(&mut self, value: &str) -> &mut Self {
        self.network_to = value.to_string();
        self
    }
}

impl RangeParams {
    /// Set whether to use fixed rate
    pub fn fixed(&mut self, value: bool) -> &mut Self {
        self.fixed = value;
        self
    }

    /// Set whether to reverse the range
    pub fn reverse(&mut self, value: bool) -> &mut Self {
        self.reverse = value;
        self
    }

    /// Build query string for the request
    pub fn build_query(&self) -> String {
        format!(
            "tickerFrom={}&tickerTo={}&networkFrom={}&networkTo={}&fixed={}&reverse={}",
            self.ticker_from,
            self.ticker_to,
            self.network_from,
            self.network_to,
            self.fixed,
            self.reverse
        )
    }
}

impl RangeParams {
    /// Create a new instance of RangeParams
    pub fn new() -> Self {
        Self::default()
    }
}

/// Parameters for exchange check requests
pub type CheckExchangeParams = EstimateParams;
