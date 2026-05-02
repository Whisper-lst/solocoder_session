use serde::{Deserialize, Serialize};
use std::collections::HashMap;

use crate::error::{Result, EngineError};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EngineConfig {
    pub event_processing: EventProcessingConfig,
    pub analytics: AnalyticsConfig,
    pub pipeline: PipelineConfig,
    pub storage: StorageConfig,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EventProcessingConfig {
    pub batch_size: usize,
    pub max_retries: u32,
    pub retry_delay_ms: u64,
    pub validation_enabled: bool,
    pub deduplication_enabled: bool,
    pub max_event_size_bytes: usize,
    pub max_batch_size_bytes: usize,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AnalyticsConfig {
    pub max_cohorts: usize,
    pub max_retention_days: u32,
    pub max_funnel_steps: usize,
    pub sampling_enabled: bool,
    pub sampling_rate: f64,
    pub precision: usize,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PipelineConfig {
    pub max_concurrent_pipelines: usize,
    pub default_timeout_secs: u64,
    pub max_retries: u32,
    pub backoff_base_ms: u64,
    pub checkpoint_enabled: bool,
    pub checkpoint_interval_secs: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StorageConfig {
    pub backend: StorageBackend,
    pub connection_string: Option<String>,
    pub pool_size: u32,
    pub compression_enabled: bool,
    pub compression_level: u32,
    pub encryption_enabled: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum StorageBackend {
    Memory,
    Postgres,
    Redis,
    S3,
    ClickHouse,
}

impl Default for EngineConfig {
    fn default() -> Self {
        EngineConfig {
            event_processing: EventProcessingConfig {
                batch_size: 1000,
                max_retries: 3,
                retry_delay_ms: 1000,
                validation_enabled: true,
                deduplication_enabled: true,
                max_event_size_bytes: 1024 * 1024,
                max_batch_size_bytes: 10 * 1024 * 1024,
            },
            analytics: AnalyticsConfig {
                max_cohorts: 1000,
                max_retention_days: 90,
                max_funnel_steps: 10,
                sampling_enabled: false,
                sampling_rate: 1.0,
                precision: 2,
            },
            pipeline: PipelineConfig {
                max_concurrent_pipelines: 10,
                default_timeout_secs: 300,
                max_retries: 3,
                backoff_base_ms: 1000,
                checkpoint_enabled: true,
                checkpoint_interval_secs: 60,
            },
            storage: StorageConfig {
                backend: StorageBackend::Memory,
                connection_string: None,
                pool_size: 10,
                compression_enabled: true,
                compression_level: 3,
                encryption_enabled: false,
            },
        }
    }
}

impl EngineConfig {
    pub fn from_json(json_str: &str) -> Result<Self> {
        let config: EngineConfig = serde_json::from_str(json_str)?;
        config.validate()?;
        Ok(config)
    }

    pub fn to_json(&self) -> Result<String> {
        Ok(serde_json::to_string_pretty(self)?)
    }

    pub fn validate(&self) -> Result<()> {
        if self.event_processing.batch_size == 0 {
            return Err(EngineError::Configuration(
                "batch_size must be greater than 0".to_string(),
            ));
        }

        if self.event_processing.max_event_size_bytes == 0 {
            return Err(EngineError::Configuration(
                "max_event_size_bytes must be greater than 0".to_string(),
            ));
        }

        if self.analytics.sampling_rate < 0.0 || self.analytics.sampling_rate > 1.0 {
            return Err(EngineError::Configuration(
                "sampling_rate must be between 0.0 and 1.0".to_string(),
            ));
        }

        if self.pipeline.max_concurrent_pipelines == 0 {
            return Err(EngineError::Configuration(
                "max_concurrent_pipelines must be greater than 0".to_string(),
            ));
        }

        Ok(())
    }

    pub fn merge(&self, other: &EngineConfig) -> EngineConfig {
        let mut result = self.clone();

        result.event_processing.batch_size = other.event_processing.batch_size;
        result.event_processing.max_retries = other.event_processing.max_retries;
        result.event_processing.retry_delay_ms = other.event_processing.retry_delay_ms;
        result.event_processing.validation_enabled = other.event_processing.validation_enabled;
        result.event_processing.deduplication_enabled = other.event_processing.deduplication_enabled;

        result.analytics.max_cohorts = other.analytics.max_cohorts;
        result.analytics.max_retention_days = other.analytics.max_retention_days;
        result.analytics.max_funnel_steps = other.analytics.max_funnel_steps;
        result.analytics.sampling_enabled = other.analytics.sampling_enabled;
        result.analytics.sampling_rate = other.analytics.sampling_rate;

        result.pipeline.max_concurrent_pipelines = other.pipeline.max_concurrent_pipelines;
        result.pipeline.default_timeout_secs = other.pipeline.default_timeout_secs;
        result.pipeline.max_retries = other.pipeline.max_retries;

        result
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PipelineDefinition {
    pub id: String,
    pub name: String,
    pub description: Option<String>,
    pub source: SourceConfig,
    pub transforms: Vec<TransformConfig>,
    pub destination: DestinationConfig,
    pub error_handling: ErrorHandlingConfig,
    pub is_active: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SourceConfig {
    pub source_type: String,
    pub config: HashMap<String, serde_json::Value>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TransformConfig {
    pub transform_type: String,
    pub config: HashMap<String, serde_json::Value>,
    pub order: usize,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DestinationConfig {
    pub destination_type: String,
    pub config: HashMap<String, serde_json::Value>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ErrorHandlingConfig {
    pub mode: ErrorMode,
    pub max_retries: u32,
    pub dead_letter_queue: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum ErrorMode {
    FailFast,
    SkipAndContinue,
    DeadLetterQueue,
}
