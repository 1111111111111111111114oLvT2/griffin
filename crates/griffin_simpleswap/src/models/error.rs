use serde::{Deserialize, Serialize};
use thiserror::Error;

/// Error response from the SimpleSwap API
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ErrorResponse {
    pub code: u16,
    pub error: String,
    pub message: String,
    #[serde(default)]
    pub trace_id: Option<String>,
}

/// Custom error type for API errors
#[derive(Debug, Error)]
pub enum ApiError {
    #[error("Bad Request: {0}")]
    BadRequest(String),

    #[error("Unauthorized: {0}")]
    Unauthorized(String),

    #[error("Not Found: {0}")]
    NotFound(String),

    #[error("Rate Limit Exceeded: {0}")]
    RateLimitExceeded(String),

    #[error("Unprocessable Entity: {0}")]
    UnprocessableEntity(String),

    #[error("Server Error: {0}")]
    ServerError(String),

    #[error("Unknown Error: {0}")]
    Unknown(String),
}

impl From<ErrorResponse> for ApiError {
    fn from(response: ErrorResponse) -> Self {
        match response.code {
            400 => ApiError::BadRequest(response.message),
            401 => ApiError::Unauthorized(response.message),
            404 => ApiError::NotFound(response.message),
            422 => ApiError::UnprocessableEntity(response.message),
            429 => ApiError::RateLimitExceeded(response.message),
            500..=599 => ApiError::ServerError(response.message),
            _ => ApiError::Unknown(response.message),
        }
    }
}

/// Helper function to parse API error responses
pub fn parse_api_error(status: u16, body: &str) -> ApiError {
    match serde_json::from_str::<ErrorResponse>(body) {
        Ok(error_response) => error_response.into(),
        Err(_) => {
            // If we can't parse the error response, create a generic one
            match status {
                400 => ApiError::BadRequest(body.to_string()),
                401 => ApiError::Unauthorized(body.to_string()),
                404 => ApiError::NotFound(body.to_string()),
                422 => ApiError::UnprocessableEntity(body.to_string()),
                429 => ApiError::RateLimitExceeded(body.to_string()),
                500..=599 => ApiError::ServerError(body.to_string()),
                _ => ApiError::Unknown(body.to_string()),
            }
        }
    }
}
