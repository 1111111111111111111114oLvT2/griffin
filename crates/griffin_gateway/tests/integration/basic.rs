use super::common::{self, TestServer};
use griffin_gateway::prelude::*;
use serde_json::Value;
use tokio::time::Duration;

#[tokio::test]
async fn test_health_endpoint() {
    let server = TestServer::start(ProxyType::Mullvad).await;

    // Test the health endpoint
    let response = server
        .client
        .get(&format!("{}/health", server.base_url()))
        .send()
        .await
        .expect("Failed to request health endpoint");

    assert!(response.status().is_success());

    let json: Value = response.json().await.expect("Failed to parse JSON");
    assert_eq!(json["status"], "ok");

    server.stop().await;
}

#[tokio::test]
async fn test_check_endpoint_mullvad() {
    // Skip if Mullvad is not available
    if !common::check_mullvad_available().await {
        println!("Skipping test: Mullvad proxy not available");
        return;
    }

    let server = TestServer::start(ProxyType::Mullvad).await;

    // Test the check endpoint
    let response = server
        .client
        .get(&format!("{}/check?proxy=mullvad", server.base_url()))
        .send()
        .await
        .expect("Failed to request check endpoint");

    assert!(response.status().is_success());

    let json: Value = response.json().await.expect("Failed to parse JSON");
    assert_eq!(json["proxy"], "mullvad");

    // The 'working' field depends on the actual Mullvad connection
    assert!(json["working"].is_boolean());

    server.stop().await;
}

#[tokio::test]
async fn test_check_endpoint_tor() {
    // Skip if Tor is not available
    if !common::check_tor_available().await {
        println!("Skipping test: Tor proxy not available");
        return;
    }

    let server = TestServer::start(ProxyType::Tor).await;

    // Test the check endpoint
    let response = server
        .client
        .get(&format!("{}/check?proxy=tor", server.base_url()))
        .send()
        .await
        .expect("Failed to request check endpoint");

    assert!(response.status().is_success());

    let json: Value = response.json().await.expect("Failed to parse JSON");
    assert_eq!(json["proxy"], "tor");

    // The 'working' field depends on the actual Tor connection
    assert!(json["working"].is_boolean());

    server.stop().await;
}

#[tokio::test]
async fn test_ip_endpoint_mullvad() {
    // Skip if Mullvad is not available
    if !common::check_mullvad_available().await {
        println!("Skipping test: Mullvad proxy not available");
        return;
    }

    let server = TestServer::start(ProxyType::Mullvad).await;

    // Test the IP endpoint
    let response = server
        .client
        .get(&format!("{}/ip?proxy=mullvad", server.base_url()))
        .timeout(Duration::from_secs(10))
        .send()
        .await
        .expect("Failed to request IP endpoint");

    assert!(response.status().is_success());

    let json: Value = response.json().await.expect("Failed to parse JSON");
    assert_eq!(json["proxy"], "mullvad");

    // IP should be a non-empty string
    assert!(json["ip"].is_string());
    assert!(!json["ip"].as_str().unwrap().is_empty());

    server.stop().await;
}

#[tokio::test]
async fn test_proxy_endpoint_get() {
    // Skip if Mullvad is not available
    if !common::check_mullvad_available().await {
        println!("Skipping test: Mullvad proxy not available");
        return;
    }

    let server = TestServer::start(ProxyType::Mullvad).await;

    // Test the proxy endpoint with a simple GET request
    let request_body = serde_json::json!({
        "url": "https://httpbin.org/get?param=test",
        "method": "GET",
        "proxy_type": "mullvad"
    });

    let response = server
        .client
        .post(&format!("{}/proxy", server.base_url()))
        .json(&request_body)
        .timeout(Duration::from_secs(10))
        .send()
        .await
        .expect("Failed to request proxy endpoint");

    assert!(response.status().is_success());

    let json: Value = response.json().await.expect("Failed to parse JSON");

    // Response should have status, headers, body, and proxy_type fields
    assert!(json["status"].is_number());
    assert!(json["headers"].is_object());
    assert!(json["body"].is_string());
    assert_eq!(json["proxy_type"], "mullvad");

    // Parse the body to verify it's a valid JSON response from httpbin
    let body: Value =
        serde_json::from_str(json["body"].as_str().unwrap()).expect("Failed to parse body as JSON");

    // Verify it's the expected response format from httpbin
    assert!(body["url"].is_string());
    assert_eq!(body["args"]["param"], "test");

    server.stop().await;
}

#[tokio::test]
async fn test_proxy_endpoint_post() {
    // Skip if Mullvad is not available
    if !common::check_mullvad_available().await {
        println!("Skipping test: Mullvad proxy not available");
        return;
    }

    let server = TestServer::start(ProxyType::Mullvad).await;

    // Prepare test data
    let post_data = serde_json::json!({
        "test_key": "test_value",
        "number": 42
    });

    // Test the proxy endpoint with a POST request
    let request_body = serde_json::json!({
        "url": "https://httpbin.org/post",
        "method": "POST",
        "headers": {
            "Content-Type": "application/json",
            "X-Test-Header": "test_value"
        },
        "body": post_data.to_string(),
        "proxy_type": "mullvad"
    });

    let response = server
        .client
        .post(&format!("{}/proxy", server.base_url()))
        .json(&request_body)
        .timeout(Duration::from_secs(10))
        .send()
        .await
        .expect("Failed to request proxy endpoint");

    assert!(response.status().is_success());

    let json: Value = response.json().await.expect("Failed to parse JSON");

    // Response should have status, headers, body, and proxy_type fields
    assert!(json["status"].is_number());
    assert!(json["headers"].is_object());
    assert!(json["body"].is_string());
    assert_eq!(json["proxy_type"], "mullvad");

    // Parse the body to verify it's a valid JSON response from httpbin
    let body: Value =
        serde_json::from_str(json["body"].as_str().unwrap()).expect("Failed to parse body as JSON");

    // Verify it's the expected response format from httpbin
    assert!(body["url"].is_string());
    assert_eq!(body["headers"]["X-Test-Header"], "test_value");

    // Verify our POST data was received correctly
    let json_data: Value =
        serde_json::from_str(body["data"].as_str().unwrap()).expect("Failed to parse data as JSON");
    assert_eq!(json_data["test_key"], "test_value");
    assert_eq!(json_data["number"], 42);

    server.stop().await;
}

#[tokio::test]
async fn test_error_handling() {
    let server = TestServer::start(ProxyType::Mullvad).await;

    // Test with invalid proxy type
    let response = server
        .client
        .get(&format!("{}/check?proxy=invalid", server.base_url()))
        .send()
        .await
        .expect("Failed to request check endpoint");

    assert!(response.status().is_client_error());

    // Test with invalid URL in proxy request
    let request_body = serde_json::json!({
        "url": "invalid:///url",
        "method": "GET",
        "proxy_type": "mullvad"
    });

    let response = server
        .client
        .post(&format!("{}/proxy", server.base_url()))
        .json(&request_body)
        .timeout(Duration::from_secs(2))
        .send()
        .await;

    // Either the request should timeout or return a server error
    match response {
        Ok(response) => {
            assert!(response.status().is_server_error());
        }
        Err(e) => {
            if e.is_timeout() {
                // Timeout is acceptable, proxy connection might be slow or unavailable
                println!("Request timed out as expected: {}", e);
            } else {
                panic!("Unexpected error: {}", e);
            }
        }
    }

    server.stop().await;
}
