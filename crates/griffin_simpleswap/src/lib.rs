pub mod api;
pub mod client;
pub mod error;
pub mod models;
pub mod usdt_sol_exchange;

#[cfg(test)]
mod test;

pub use client::SimpleSwapClient;
pub use error::{Error, Result};
pub use usdt_sol_exchange::{
    UsdtSolExchangeConfig, UsdtSolExchangeStatus, UsdtSolExchanger, UsdtSolExt,
};
