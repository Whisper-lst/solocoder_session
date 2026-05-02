use thiserror::Error;

#[derive(Error, Debug)]
pub enum EngineError {
    #[error("Validation error: {0}")]
    Validation(String),

    #[error("Serialization error: {0}")]
    Serialization(#[from] serde_json::Error),

    #[error("IO error: {0}")]
    Io(#[from] std::io::Error),

    #[error("Pipeline error: {0}")]
    Pipeline(String),

    #[error("Configuration error: {0}")]
    Configuration(String),

    #[error("Timeout error: {0}")]
    Timeout(String),

    #[error("Not found: {0}")]
    NotFound(String),

    #[error("Already exists: {0}")]
    AlreadyExists(String),

    #[error("Invalid state: {0}")]
    InvalidState(String),

    #[error("External service error: {0}")]
    ExternalService(String),

    #[error("Unknown error: {0}")]
    Unknown(String),
}

impl From<EngineError> for pyo3::PyErr {
    fn from(err: EngineError) -> Self {
        use pyo3::exceptions::*;

        match err {
            EngineError::Validation(msg) => PyValueError::new_err(msg),
            EngineError::Serialization(msg) => PyValueError::new_err(format!("Serialization error: {}", msg)),
            EngineError::Io(msg) => PyIOError::new_err(msg.to_string()),
            EngineError::Pipeline(msg) => PyRuntimeError::new_err(format!("Pipeline error: {}", msg)),
            EngineError::Configuration(msg) => PyValueError::new_err(format!("Configuration error: {}", msg)),
            EngineError::Timeout(msg) => PyTimeoutError::new_err(msg),
            EngineError::NotFound(msg) => PyKeyError::new_err(msg),
            EngineError::AlreadyExists(msg) => PyValueError::new_err(msg),
            EngineError::InvalidState(msg) => PyRuntimeError::new_err(format!("Invalid state: {}", msg)),
            EngineError::ExternalService(msg) => PyRuntimeError::new_err(format!("External service error: {}", msg)),
            EngineError::Unknown(msg) => PyRuntimeError::new_err(msg),
        }
    }
}

pub type Result<T> = std::result::Result<T, EngineError>;
