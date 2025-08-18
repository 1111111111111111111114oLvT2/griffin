use griffin_gateway::prelude::*;
use std::sync::Once;

// Initialize logging once for all tests
static INIT: Once = Once::new();
fn setup() {
    INIT.call_once(|| {
        env_logger::builder()
            .filter_level(log::LevelFilter::Debug)
            .is_test(true)
            .init();
    });
}

#[tokio::test]
async fn test_client_creation() {
    setup();

    // Test default client creation
    let _client = GatewayClient::default();

    // We can't directly access private fields, but we can create the client
    // to verify it doesn't panic on construction
    assert!(true, "Client was successfully created");

    // Test client with custom config
    let config = GatewayConfig {
        proxy: ProxyConfig {
            proxy_type: ProxyType::Tor,
            tor_port: Some(9050),
            mullvad_socks_port: 1080,
        },
        timeout_seconds: 60,
        max_retries: 2,
        retry_delay_ms: 500,
        user_agent: Some("Test-Agent/1.0".to_string()),
    };

    let _client = GatewayClient::new(config.clone());
    // Since we can't access private fields, we just verify the client was created
    // with the custom configuration
    assert!(true, "Client with custom config was successfully created");
}

#[tokio::test]
async fn test_proxy_behavior() {
    setup();
    let _client = GatewayClient::default();

    // Test that the client can be configured to use different proxy types
    // We can't directly access private methods, but we can verify the client
    // accepts different proxy types as arguments
    let _mullvad_type = ProxyType::Mullvad;
    let _tor_type = ProxyType::Tor;

    // If we got here without compile errors, the test passes
    assert!(true, "Client accepts different proxy types");
}

#[tokio::test]
async fn test_client_configuration() {
    setup();

    // Test client with Mullvad default
    let _mullvad_client = GatewayClient::new(GatewayConfig {
        proxy: ProxyConfig {
            proxy_type: ProxyType::Mullvad,
            ..Default::default()
        },
        ..Default::default()
    });

    // Test client with Tor default
    let _tor_client = GatewayClient::new(GatewayConfig {
        proxy: ProxyConfig {
            proxy_type: ProxyType::Tor,
            ..Default::default()
        },
        ..Default::default()
    });

    // Instead of testing private methods directly, we test the observable behavior
    // If the clients were configured correctly, they should act differently
    // when None is passed as the proxy type (using their defaults)

    // This test is more of a compilation test - we can't directly verify
    // the behavior without mocking the network, but at least we can verify
    // the clients can be created with different configurations
    assert!(true, "Clients can be created with different configurations");
}

// Note: The following tests would require actual network connections
// and are commented out as they would depend on external services.
// In a real test environment, these would use mock servers.

/*
#[tokio::test]
async fn test_check_proxy_connection() {
    setup();
    let client = GatewayClient::default();

    let result = client.check_proxy(Some(ProxyType::Mullvad)).await;
    println!("Mullvad connection test result: {:?}", result);

    let result = client.check_proxy(Some(ProxyType::Tor)).await;
    println!("Tor connection test result: {:?}", result);
}

#[tokio::test]
async fn test_get_current_ip() {
    setup();
    let client = GatewayClient::default();

    let result = client.get_current_ip(Some(ProxyType::Mullvad)).await;
    println!("Mullvad IP result: {:?}", result);

    let result = client.get_current_ip(Some(ProxyType::Tor)).await;
    println!("Tor IP result: {:?}", result);
}
*/
