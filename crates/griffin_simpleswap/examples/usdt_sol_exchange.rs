use dotenv::dotenv;
use griffin_simpleswap::{SimpleSwapClient, UsdtSolExchangeConfig, UsdtSolExt, error::Result};
use std::env;

#[tokio::main]
async fn main() -> Result<()> {
    // Load environment variables from .env file
    dotenv().ok();

    // Get API key from environment
    let api_key =
        env::var("SIMPLESWAP_API_KEY").expect("SIMPLESWAP_API_KEY environment variable not set");

    // Initialize the SimpleSwap client
    let client = SimpleSwapClient::new(Some(api_key))?;

    // Create a USDT-SOL exchange configuration with custom settings
    let config = UsdtSolExchangeConfig {
        fixed_rate: false, // Use floating rate for better rates
        custom_fee: None,  // Use default fee
        max_polling_attempts: 30,
        polling_interval_seconds: 20,
        refund_address: None, // Will default to sender's address
        validate_currencies: true,
    };

    // Create a USDT-SOL exchanger with our custom config
    let exchanger = client.usdt_sol_exchanger_with_config(config);

    // The Solana address where SOL will be received
    let _sol_recipient_address = "your_solana_address_here";

    // Amount of USDT to exchange
    let usdt_amount = "10.0"; // 10 USDT

    // Get the minimum amount required for exchange
    let min_amount = exchanger.get_min_amount().await?;
    println!("Minimum USDT amount required: {}", min_amount);

    // Get an estimate of how much SOL we'll receive
    let estimated_sol = exchanger.get_estimate(usdt_amount).await?;
    println!("Estimated SOL to receive: {}", estimated_sol);

    // Create the exchange (this is where you'd actually initiate it)
    println!("Creating exchange...");

    // In a real application, you would uncomment this code:
    // let exchange = exchanger.exchange_usdt_to_sol(usdt_amount, sol_recipient_address).await?;
    //
    // println!("Exchange created successfully!");
    // println!("Exchange ID: {}", exchange.exchange_id);
    //
    // if let Some(deposit_address) = exchange.deposit_address {
    //     println!("Send {} USDT to: {}", usdt_amount, deposit_address);
    // }
    //
    // // Wait for the exchange to complete
    // println!("Waiting for exchange to complete...");
    // let final_status = exchanger.wait_for_completion(&exchange.exchange_id).await?;
    //
    // if final_status.is_complete {
    //     if let Some(amount) = final_status.actual_sol_amount {
    //         println!("Exchange completed! Received {} SOL", amount);
    //     }
    // } else {
    //     println!("Exchange timed out or failed");
    // }

    println!("Example completed. In a real application, you would now:");
    println!("1. Create the exchange");
    println!("2. Show the deposit address to the user");
    println!("3. Wait for the exchange to complete");
    println!("4. Display the result to the user");

    Ok(())
}
