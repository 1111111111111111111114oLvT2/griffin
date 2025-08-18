//! Integration tests for the Griffin Gateway

mod basic;
mod common;

// Import helper functions for direct use
pub use common::{TestServer, check_mullvad_available, check_tor_available, setup_logging};
