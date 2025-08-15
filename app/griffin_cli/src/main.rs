use griffin_cryptocompare::CryptocompareClient;
use griffin_cryptocompare::histoday::{Histoday, HistodayParams};

#[tokio::main]
async fn main() {
    dotenv::from_path("../../crates/griffin_cryptocompare/.env").ok();

    let client = CryptocompareClient::new(
        std::env::var("CRYPTOCOMPARE_API_KEY")
            .expect("CRYPTOCOMPARE_API_KEY must be set")
            .as_str(),
    );

    let response = client
        .call::<Histoday>(
            HistodayParams::builder()
                .source_sym("BTC")
                .target_sym("USD")
                .limit(20)
                .build(),
        )
        .await
        .expect("Failed to fetch histoday");

    println!("{response:?}");
}
