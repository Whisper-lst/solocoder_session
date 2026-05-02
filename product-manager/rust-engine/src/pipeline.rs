use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::Arc;
use std::time::Duration;

use pyo3::prelude::*;
use serde::{Deserialize, Serialize};
use tokio::sync::{mpsc, RwLock};
use dashmap::DashMap;
use ahash::RandomState;

use crate::error::{Result, EngineError};
use crate::event::Event;
use crate::config::PipelineDefinition;

#[pyclass]
pub struct DataPipeline {
    id: String,
    definition: Option<PipelineDefinition>,
    is_running: AtomicBool,
    stats: Arc<PipelineStats>,
    config: PipelineConfig,
}

#[pyclass]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PipelineConfig {
    #[pyo3(get, set)]
    pub max_concurrent_pipelines: usize,
    #[pyo3(get, set)]
    pub default_timeout_secs: u64,
    #[pyo3(get, set)]
    pub max_retries: u32,
    #[pyo3(get, set)]
    pub backoff_base_ms: u64,
    #[pyo3(get, set)]
    pub checkpoint_enabled: bool,
    #[pyo3(get, set)]
    pub checkpoint_interval_secs: u64,
}

impl Default for PipelineConfig {
    fn default() -> Self {
        PipelineConfig {
            max_concurrent_pipelines: 10,
            default_timeout_secs: 300,
            max_retries: 3,
            backoff_base_ms: 1000,
            checkpoint_enabled: true,
            checkpoint_interval_secs: 60,
        }
    }
}

#[derive(Debug, Clone)]
pub struct PipelineStats {
    pub records_processed: Arc<AtomicUsize>,
    pub records_succeeded: Arc<AtomicUsize>,
    pub records_failed: Arc<AtomicUsize>,
    pub bytes_processed: Arc<AtomicUsize>,
    pub start_time: Arc<RwLock<Option<std::time::Instant>>>,
    pub last_checkpoint: Arc<RwLock<Option<Checkpoint>>>,
}

impl Default for PipelineStats {
    fn default() -> Self {
        PipelineStats {
            records_processed: Arc::new(AtomicUsize::new(0)),
            records_succeeded: Arc::new(AtomicUsize::new(0)),
            records_failed: Arc::new(AtomicUsize::new(0)),
            bytes_processed: Arc::new(AtomicUsize::new(0)),
            start_time: Arc::new(RwLock::new(None)),
            last_checkpoint: Arc::new(RwLock::new(None)),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Checkpoint {
    pub offset: usize,
    pub timestamp: chrono::DateTime<chrono::Utc>,
    pub state: HashMap<String, serde_json::Value>,
}

#[pymethods]
impl DataPipeline {
    #[new]
    pub fn new(id: String) -> Self {
        DataPipeline {
            id,
            definition: None,
            is_running: AtomicBool::new(false),
            stats: Arc::new(PipelineStats::default()),
            config: PipelineConfig::default(),
        }
    }

    pub fn configure(&mut self, definition: &str) -> PyResult<()> {
        let def: PipelineDefinition = serde_json::from_str(definition)?;
        self.definition = Some(def);
        Ok(())
    }

    pub fn start(&mut self) -> PyResult<()> {
        if self.definition.is_none() {
            return Err(EngineError::InvalidState(
                "Pipeline not configured".to_string(),
            )
            .into());
        }

        if self.is_running.swap(true, Ordering::SeqCst) {
            return Err(EngineError::InvalidState(
                "Pipeline already running".to_string(),
            )
            .into());
        }

        Ok(())
    }

    pub fn stop(&self) -> PyResult<()> {
        if !self.is_running.swap(false, Ordering::SeqCst) {
            return Err(EngineError::InvalidState(
                "Pipeline not running".to_string(),
            )
            .into());
        }

        Ok(())
    }

    pub fn is_running(&self) -> bool {
        self.is_running.load(Ordering::SeqCst)
    }

    pub fn get_stats(&self) -> PyResult<PipelineStatsSnapshot> {
        Ok(PipelineStatsSnapshot {
            records_processed: self.stats.records_processed.load(Ordering::SeqCst),
            records_succeeded: self.stats.records_succeeded.load(Ordering::SeqCst),
            records_failed: self.stats.records_failed.load(Ordering::SeqCst),
            bytes_processed: self.stats.bytes_processed.load(Ordering::SeqCst),
        })
    }

    pub fn process_batch(&self, events: Vec<Event>) -> PyResult<BatchResult> {
        let mut succeeded = 0;
        let mut failed = 0;

        for event in &events {
            self.stats.records_processed.fetch_add(1, Ordering::SeqCst);

            match self.process_event(event) {
                Ok(_) => {
                    succeeded += 1;
                    self.stats.records_succeeded.fetch_add(1, Ordering::SeqCst);
                }
                Err(_) => {
                    failed += 1;
                    self.stats.records_failed.fetch_add(1, Ordering::SeqCst);
                }
            }
        }

        Ok(BatchResult {
            total: events.len(),
            succeeded,
            failed,
        })
    }
}

impl DataPipeline {
    fn process_event(&self, event: &Event) -> Result<()> {
        if self.definition.is_none() {
            return Err(EngineError::InvalidState(
                "Pipeline not configured".to_string(),
            ));
        }

        event.validate()?;

        Ok(())
    }
}

#[pyclass]
#[derive(Debug, Clone)]
pub struct PipelineStatsSnapshot {
    #[pyo3(get)]
    pub records_processed: usize,
    #[pyo3(get)]
    pub records_succeeded: usize,
    #[pyo3(get)]
    pub records_failed: usize,
    #[pyo3(get)]
    pub bytes_processed: usize,
}

#[pyclass]
#[derive(Debug, Clone)]
pub struct BatchResult {
    #[pyo3(get)]
    pub total: usize,
    #[pyo3(get)]
    pub succeeded: usize,
    #[pyo3(get)]
    pub failed: usize,
}

pub struct EventStream {
    tx: mpsc::Sender<Event>,
    rx: Option<mpsc::Receiver<Event>>,
    buffer_size: usize,
}

impl EventStream {
    pub fn new(buffer_size: usize) -> Self {
        let (tx, rx) = mpsc::channel(buffer_size);
        EventStream {
            tx,
            rx: Some(rx),
            buffer_size,
        }
    }

    pub async fn send(&self, event: Event) -> Result<()> {
        self.tx
            .send(event)
            .await
            .map_err(|_| EngineError::Pipeline("Stream closed".to_string()))
    }

    pub fn try_send(&self, event: Event) -> Result<()> {
        self.tx
            .try_send(event)
            .map_err(|e| match e {
                mpsc::error::TrySendError::Full(_) => {
                    EngineError::Pipeline("Stream buffer full".to_string())
                }
                mpsc::error::TrySendError::Closed(_) => {
                    EngineError::Pipeline("Stream closed".to_string())
                }
            })
    }

    pub fn into_receiver(&mut self) -> Option<mpsc::Receiver<Event>> {
        self.rx.take()
    }
}

pub struct Transformer {
    name: String,
    transform_fn: Box<dyn Fn(Event) -> Result<Event> + Send + Sync>,
}

impl Transformer {
    pub fn new<F>(name: String, f: F) -> Self
    where
        F: Fn(Event) -> Result<Event> + Send + Sync + 'static,
    {
        Transformer {
            name,
            transform_fn: Box::new(f),
        }
    }

    pub fn transform(&self, event: Event) -> Result<Event> {
        (self.transform_fn)(event)
    }
}

pub struct Filter {
    name: String,
    predicate: Box<dyn Fn(&Event) -> bool + Send + Sync>,
}

impl Filter {
    pub fn new<F>(name: String, f: F) -> Self
    where
        F: Fn(&Event) -> bool + Send + Sync + 'static,
    {
        Filter {
            name,
            predicate: Box::new(f),
        }
    }

    pub fn matches(&self, event: &Event) -> bool {
        (self.predicate)(event)
    }
}

pub struct Router {
    routes: DashMap<String, mpsc::Sender<Event>, RandomState>,
}

impl Router {
    pub fn new() -> Self {
        Router {
            routes: DashMap::with_hasher(RandomState::default()),
        }
    }

    pub fn register_route(&self, key: String, sender: mpsc::Sender<Event>) {
        self.routes.insert(key, sender);
    }

    pub async fn route(&self, key: &str, event: Event) -> Result<()> {
        if let Some(sender) = self.routes.get(key) {
            sender
                .send(event)
                .await
                .map_err(|_| EngineError::Pipeline("Route closed".to_string()))
        } else {
            Err(EngineError::NotFound(format!("Route not found: {}", key)))
        }
    }
}

impl Default for Router {
    fn default() -> Self {
        Self::new()
    }
}

pub fn create_filter_by_event_name(event_names: Vec<String>) -> Filter {
    Filter::new(
        format!("event_name_filter:{:?}", event_names),
        move |event| event_names.contains(&event.event_name),
    )
}

pub fn create_filter_by_property(key: String, value: serde_json::Value) -> Filter {
    Filter::new(
        format!("property_filter:{}={}", key, value),
        move |event| event.properties.get(&key) == Some(&value),
    )
}

pub fn create_transform_add_property(
    key: String,
    value: serde_json::Value,
) -> Transformer {
    Transformer::new(
        format!("add_property:{}", key),
        move |mut event| {
            event.properties.insert(key.clone(), value.clone());
            Ok(event)
        },
    )
}

pub fn create_transform_rename_property(old_key: String, new_key: String) -> Transformer {
    Transformer::new(
        format!("rename_property:{}->{}", old_key, new_key),
        move |mut event| {
            if let Some(value) = event.properties.remove(&old_key) {
                event.properties.insert(new_key.clone(), value);
            }
            Ok(event)
        },
    )
}
