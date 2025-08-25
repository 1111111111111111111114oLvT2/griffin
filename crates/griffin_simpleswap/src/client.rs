use reqwest::{Client, Url};

use crate::error::{Error, Result};

const BASE_URL: &str = "https://api.simpleswap.io";
const VERSION: &str = "v3";
const RATE_LIMIT: usize = 50; // 50 requests per 10 seconds

#[derive(Debug, Clone)]
pub struct SimpleSwapClient {
    client: Client,
    base_url: Url,
    api_key: Option<String>,
    rate_limit: usize,
}

impl SimpleSwapClient {
    /// Get the API key
    pub fn get_api_key(&self) -> &Option<String> {
        &self.api_key
    }

    /// Get the base URL
    pub fn get_base_url(&self) -> String {
        self.base_url.to_string()
    }

    /// Get the rate limit
    pub fn get_rate_limit(&self) -> usize {
        self.rate_limit
    }
}

impl SimpleSwapClient {
    pub fn new(api_key: Option<String>) -> Result<Self> {
        let client = Client::new();
        let base_url = Url::parse(BASE_URL).map_err(|e| Error::ValidationError(e.to_string()))?;

        Ok(Self {
            client,
            base_url,
            api_key,
            rate_limit: RATE_LIMIT,
        })
    }

    pub fn with_base_url(mut self, base_url: &str) -> Result<Self> {
        self.base_url = Url::parse(base_url).map_err(|e| Error::ValidationError(e.to_string()))?;
        Ok(self)
    }

    pub fn with_rate_limit(mut self, limit: usize) -> Self {
        self.rate_limit = limit;
        self
    }

    pub async fn get(&self, endpoint: &str) -> Result<String> {
        let mut url = self.build_url(endpoint)?;

        // Add API key as a query parameter
        if let Some(api_key) = &self.api_key {
            url.query_pairs_mut().append_pair("api_key", api_key);
        }

        let request = self.client.get(url);

        let response = request.send().await?;

        self.handle_response(response).await
    }

    pub async fn post<T: serde::Serialize>(&self, endpoint: &str, body: &T) -> Result<String> {
        let mut url = self.build_url(endpoint)?;

        // Add API key as a query parameter
        if let Some(api_key) = &self.api_key {
            url.query_pairs_mut().append_pair("api_key", api_key);
        }

        let request = self.client.post(url).json(body);

        let response = request.send().await?;

        self.handle_response(response).await
    }

    pub async fn put<T: serde::Serialize>(&self, endpoint: &str, body: &T) -> Result<String> {
        let mut url = self.build_url(endpoint)?;

        // Add API key as a query parameter
        if let Some(api_key) = &self.api_key {
            url.query_pairs_mut().append_pair("api_key", api_key);
        }

        let request = self.client.put(url).json(body);

        let response = request.send().await?;

        self.handle_response(response).await
    }

    fn build_url(&self, endpoint: &str) -> Result<Url> {
        self.base_url
            .join(&format!("{}/{}", VERSION, endpoint))
            .map_err(|e| Error::ValidationError(e.to_string()))
    }

    async fn handle_response(&self, response: reqwest::Response) -> Result<String> {
        let status = response.status();
        let body = response.text().await?;

        if status.is_success() {
            Ok(body)
        } else {
            match status.as_u16() {
                400 => Err(Error::ValidationError(body)),
                401 => Err(Error::AuthenticationFailed),
                404 => Err(Error::NotFound),
                429 => Err(Error::RateLimitExceeded),
                _ => Err(Error::ApiError(body)),
            }
        }
    }
}
