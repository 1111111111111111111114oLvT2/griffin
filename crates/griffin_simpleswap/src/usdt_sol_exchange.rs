//! Utility module for handling USDT (SOL) to SOL exchanges
//!
//! This module provides specialized functions and helpers to simplify
//! the process of exchanging USDT on the Solana network to native SOL.

use serde::{Deserialize, Serialize};
use tokio::time;

use crate::{
    SimpleSwapClient,
    error::{Error, Result},
    models::{
        exchange::{CreateExchangeRequest, Exchange, ExchangeStatus},
        request::{EstimateParams, RangeParams},
    },
};

/// Configuration options for USDT-SOL exchanges
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UsdtSolExchangeConfig {
    /// Whether to use a fixed rate for the exchange
    pub fixed_rate: bool,
    /// Optional custom fee (0.4 to 5.0)
    pub custom_fee: Option<f32>,
    /// Maximum number of polling attempts for exchange status
    pub max_polling_attempts: u32,
    /// Interval between polling attempts in seconds
    pub polling_interval_seconds: u64,
    /// Optional refund address (defaults to sender's address if not provided)
    pub refund_address: Option<String>,
    /// Whether to validate currencies before exchange
    pub validate_currencies: bool,
}

impl Default for UsdtSolExchangeConfig {
    fn default() -> Self {
        Self {
            fixed_rate: false,
            custom_fee: None,
            max_polling_attempts: 30,
            polling_interval_seconds: 20,
            refund_address: None,
            validate_currencies: true,
        }
    }
}

/// Status of a USDT-SOL exchange with additional metadata
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct UsdtSolExchangeStatus {
    /// The unique ID of the exchange
    pub exchange_id: String,
    /// Current status of the exchange
    pub status: ExchangeStatus,
    /// Amount of USDT sent
    pub usdt_amount: String,
    /// Estimated amount of SOL to receive
    pub estimated_sol_amount: String,
    /// Actual amount of SOL received (if completed)
    pub actual_sol_amount: Option<String>,
    /// Transaction ID for the USDT transaction (if available)
    pub usdt_transaction_id: Option<String>,
    /// Transaction ID for the SOL transaction (if available)
    pub sol_transaction_id: Option<String>,
    /// The deposit address where USDT should be sent
    pub deposit_address: Option<String>,
    /// When the exchange was created
    pub created_at: chrono::DateTime<chrono::Utc>,
    /// When the exchange was last updated
    pub updated_at: chrono::DateTime<chrono::Utc>,
    /// Address where SOL will be received
    pub recipient_address: String,
    /// Any error message if the exchange failed
    pub error_message: Option<String>,
    /// Whether the exchange has completed (success or failure)
    pub is_complete: bool,
}

impl From<Exchange> for UsdtSolExchangeStatus {
    fn from(exchange: Exchange) -> Self {
        Self {
            exchange_id: exchange.public_id,
            status: exchange.status.clone(),
            usdt_amount: exchange.amount_from,
            estimated_sol_amount: exchange.amount_to.clone(),
            actual_sol_amount: if matches!(exchange.status, ExchangeStatus::Finished) {
                Some(exchange.amount_to)
            } else {
                None
            },
            usdt_transaction_id: if !exchange.tx_from.is_empty() {
                Some(exchange.tx_from)
            } else {
                None
            },
            sol_transaction_id: if !exchange.tx_to.is_empty() {
                Some(exchange.tx_to)
            } else {
                None
            },
            deposit_address: if !exchange.address_from.is_empty() {
                Some(exchange.address_from)
            } else {
                None
            },
            created_at: exchange.created_at,
            updated_at: exchange.updated_at,
            recipient_address: exchange.address_to,
            error_message: if matches!(exchange.status.clone(), ExchangeStatus::Failed) {
                Some("Exchange failed".to_string())
            } else {
                None
            },
            is_complete: matches!(
                exchange.status.clone(),
                ExchangeStatus::Finished | ExchangeStatus::Failed | ExchangeStatus::Refunded
            ),
        }
    }
}

/// Main struct for handling USDT-SOL exchanges
pub struct UsdtSolExchanger {
    client: SimpleSwapClient,
    config: UsdtSolExchangeConfig,
    ticker_from: String,
    ticker_to: String,
    network_from: String,
    network_to: String,
}

impl UsdtSolExchanger {
    /// Get the ticker_from value
    pub fn get_ticker_from(&self) -> &str {
        &self.ticker_from
    }

    /// Get the ticker_to value
    pub fn get_ticker_to(&self) -> &str {
        &self.ticker_to
    }

    /// Get the network_from value
    pub fn get_network_from(&self) -> &str {
        &self.network_from
    }

    /// Get the network_to value
    pub fn get_network_to(&self) -> &str {
        &self.network_to
    }

    /// Get the configuration
    pub fn get_config(&self) -> &UsdtSolExchangeConfig {
        &self.config
    }
}

impl UsdtSolExchanger {
    /// Create a new USDT-SOL exchanger with the default configuration
    pub fn new(client: SimpleSwapClient) -> Self {
        Self::with_config(client, UsdtSolExchangeConfig::default())
    }

    /// Create a new USDT-SOL exchanger with a custom configuration
    pub fn with_config(client: SimpleSwapClient, config: UsdtSolExchangeConfig) -> Self {
        Self {
            client,
            config,
            ticker_from: "usdt".to_string(),
            ticker_to: "sol".to_string(),
            network_from: "sol".to_string(),
            network_to: "sol".to_string(),
        }
    }

    /// Validate that the currencies are supported and can be exchanged
    async fn validate_currencies(&self) -> Result<()> {
        // Validate USDT on Solana
        let _usdt_info = self
            .client
            .get_currency(&self.ticker_from, &self.network_from)
            .await?;

        // Validate SOL
        let _sol_info = self
            .client
            .get_currency(&self.ticker_to, &self.network_to)
            .await?;

        // Check if the pair is valid by attempting to get an estimate
        let mut params = EstimateParams::default();
        params.ticker_from(&self.ticker_from);
        params.ticker_to(&self.ticker_to);
        params.network_from(&self.network_from);
        params.network_to(&self.network_to);
        params.amount("1.0"); // Dummy amount for checking
        params.fixed(self.config.fixed_rate);
        params.reverse(false);

        let can_exchange = self.client.check_exchange_params(params).await?;

        if !can_exchange {
            return Err(Error::ValidationError(
                "USDT (SOL) to SOL exchange is not supported at this time".to_string(),
            ));
        }

        Ok(())
    }

    /// Get the estimated SOL amount for a given USDT amount
    pub async fn get_estimate(&self, usdt_amount: &str) -> Result<String> {
        let mut params = EstimateParams::default();
        params.ticker_from(&self.ticker_from);
        params.ticker_to(&self.ticker_to);
        params.network_from(&self.network_from);
        params.network_to(&self.network_to);
        params.amount(usdt_amount);
        params.fixed(self.config.fixed_rate);
        params.reverse(false);

        if let Some(fee) = self.config.custom_fee {
            params.custom_fee = Some(fee);
        }

        let estimate = self.client.get_estimate(params).await?;

        // Extract the estimated amount or return an error
        estimate
            .result
            .estimated_amount
            .ok_or_else(|| Error::ApiError("No estimated amount returned".to_string()))
    }

    /// Get the minimum USDT amount required for exchange
    pub async fn get_min_amount(&self) -> Result<String> {
        let mut params = RangeParams::default();
        params.ticker_from(&self.ticker_from);
        params.ticker_to(&self.ticker_to);
        params.network_from(&self.network_from);
        params.network_to(&self.network_to);
        params.fixed(self.config.fixed_rate);
        params.reverse(false);

        let ranges = self.client.get_ranges(params).await?;

        Ok(ranges.result.min)
    }

    /// Create a new USDT-SOL exchange
    pub async fn create_exchange(
        &self,
        usdt_amount: &str,
        sol_recipient_address: &str,
    ) -> Result<UsdtSolExchangeStatus> {
        // Validate currencies if configured
        if self.config.validate_currencies {
            self.validate_currencies().await?;
        }

        // Get minimum amount and validate the provided amount
        let min_amount = self.get_min_amount().await?;
        if usdt_amount.parse::<f64>().unwrap_or(0.0) < min_amount.parse::<f64>().unwrap_or(0.0) {
            return Err(Error::ValidationError(format!(
                "USDT amount ({}) is less than the minimum required amount ({})",
                usdt_amount, min_amount
            )));
        }

        // Create the exchange request
        let mut exchange_request = CreateExchangeRequest::new(
            &self.ticker_from,
            &self.ticker_to,
            &self.network_from,
            &self.network_to,
            usdt_amount,
            sol_recipient_address,
        )
        .with_fixed_rate(self.config.fixed_rate);

        // Add custom fee if provided
        if let Some(fee) = self.config.custom_fee {
            exchange_request = exchange_request.with_custom_fee(fee);
        }

        // Add refund address if provided
        if let Some(refund_address) = &self.config.refund_address {
            exchange_request = exchange_request.with_refund_address(refund_address);
        }

        // Create the exchange
        let exchange_response = self.client.create_exchange(&exchange_request).await?;

        Ok(UsdtSolExchangeStatus::from(exchange_response.result))
    }

    /// Get the current status of an exchange
    pub async fn get_exchange_status(&self, exchange_id: &str) -> Result<UsdtSolExchangeStatus> {
        let exchange = self.client.get_exchange(exchange_id).await?;
        Ok(UsdtSolExchangeStatus::from(exchange.result))
    }

    /// Wait for an exchange to complete or fail
    pub async fn wait_for_completion(&self, exchange_id: &str) -> Result<UsdtSolExchangeStatus> {
        let mut attempts = 0;

        while attempts < self.config.max_polling_attempts {
            let status = self.get_exchange_status(exchange_id).await?;

            if status.is_complete {
                return Ok(status);
            }

            attempts += 1;
            time::sleep(time::Duration::from_secs(
                self.config.polling_interval_seconds,
            ))
            .await;
        }

        Err(Error::ApiError(format!(
            "Exchange {} did not complete within the timeout period",
            exchange_id
        )))
    }

    /// Perform a complete USDT-SOL exchange process
    ///
    /// This function:
    /// 1. Creates the exchange
    /// 2. Returns deposit instructions
    /// 3. Provides the status that can be used to track progress
    pub async fn exchange_usdt_to_sol(
        &self,
        usdt_amount: &str,
        sol_recipient_address: &str,
    ) -> Result<UsdtSolExchangeStatus> {
        // Create the exchange
        let exchange_status = self
            .create_exchange(usdt_amount, sol_recipient_address)
            .await?;

        // Get the estimated SOL amount
        let estimated_sol = self.get_estimate(usdt_amount).await?;

        println!(
            "Exchange created successfully! ID: {}",
            exchange_status.exchange_id
        );

        if let Some(deposit_address) = &exchange_status.deposit_address {
            println!("Please send {} USDT to: {}", usdt_amount, deposit_address);
            println!("Estimated SOL to receive: {}", estimated_sol);
        } else {
            println!("Waiting for deposit address...");
        }

        Ok(exchange_status)
    }
}

/// Extension trait for SimpleSwapClient to easily create a USDT-SOL exchanger
pub trait UsdtSolExchangeExt {
    /// Create a new USDT-SOL exchanger with default settings
    fn usdt_sol_exchanger(&self) -> UsdtSolExchanger;

    /// Create a new USDT-SOL exchanger with custom configuration
    fn usdt_sol_exchanger_with_config(&self, config: UsdtSolExchangeConfig) -> UsdtSolExchanger;
}

impl UsdtSolExchangeExt for SimpleSwapClient {
    fn usdt_sol_exchanger(&self) -> UsdtSolExchanger {
        UsdtSolExchanger::new(self.clone())
    }

    fn usdt_sol_exchanger_with_config(&self, config: UsdtSolExchangeConfig) -> UsdtSolExchanger {
        UsdtSolExchanger::with_config(self.clone(), config)
    }
}

// Re-export for convenience
pub use self::UsdtSolExchangeExt as UsdtSolExt;
