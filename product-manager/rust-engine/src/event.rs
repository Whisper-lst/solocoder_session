use std::collections::HashMap;
use std::sync::Arc;

use dashmap::DashMap;
use pyo3::prelude::*;
use serde::{Deserialize, Serialize};
use chrono::{DateTime, Utc};
use uuid::Uuid;
use ahash::RandomState;

use crate::error::{Result, EngineError};

#[pyclass]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Event {
    #[pyo3(get, set)]
    pub id: String,

    #[pyo3(get, set)]
    pub project_id: String,

    #[pyo3(get, set)]
    pub session_id: String,

    #[pyo3(get, set)]
    pub user_id: Option<String>,

    #[pyo3(get, set)]
    pub event_name: String,

    #[pyo3(get, set)]
    pub event_type: String,

    #[pyo3(get, set)]
    pub timestamp: String,

    #[pyo3(get)]
    pub properties: HashMap<String, serde_json::Value>,

    #[pyo3(get)]
    pub user_properties: HashMap<String, serde_json::Value>,

    #[pyo3(get, set)]
    pub url: Option<String>,

    #[pyo3(get, set)]
    pub referrer: Option<String>,

    #[pyo3(get, set)]
    pub user_agent: Option<String>,

    #[pyo3(get, set)]
    pub ip_address: Option<String>,

    #[pyo3(get, set)]
    pub device_type: Option<String>,

    #[pyo3(get, set)]
    pub browser: Option<String>,

    #[pyo3(get, set)]
    pub os: Option<String>,

    #[pyo3(get, set)]
    pub country: Option<String>,

    #[pyo3(get, set)]
    pub region: Option<String>,

    #[pyo3(get, set)]
    pub city: Option<String>,
}

#[pymethods]
impl Event {
    #[new]
    pub fn new(
        project_id: String,
        session_id: String,
        event_name: String,
        event_type: Option<String>,
        user_id: Option<String>,
    ) -> Self {
        Event {
            id: Uuid::new_v4().to_string(),
            project_id,
            session_id,
            user_id,
            event_name,
            event_type: event_type.unwrap_or_else(|| "custom".to_string()),
            timestamp: Utc::now().to_rfc3339(),
            properties: HashMap::new(),
            user_properties: HashMap::new(),
            url: None,
            referrer: None,
            user_agent: None,
            ip_address: None,
            device_type: None,
            browser: None,
            os: None,
            country: None,
            region: None,
            city: None,
        }
    }

    #[setter]
    pub fn set_properties(&mut self, props: HashMap<String, PyObject>) -> PyResult<()> {
        Python::with_gil(|py| {
            self.properties = props
                .into_iter()
                .map(|(k, v)| -> PyResult<(String, serde_json::Value)> {
                    let json_str: String = v.call_method0(py, "to_json")?.extract(py)?;
                    let value: serde_json::Value = serde_json::from_str(&json_str)?;
                    Ok((k, value))
                })
                .collect::<PyResult<_>>()?;
            Ok(())
        })
    }

    #[setter]
    pub fn set_user_properties(&mut self, props: HashMap<String, PyObject>) -> PyResult<()> {
        Python::with_gil(|py| {
            self.user_properties = props
                .into_iter()
                .map(|(k, v)| -> PyResult<(String, serde_json::Value)> {
                    let json_str: String = v.call_method0(py, "to_json")?.extract(py)?;
                    let value: serde_json::Value = serde_json::from_str(&json_str)?;
                    Ok((k, value))
                })
                .collect::<PyResult<_>>()?;
            Ok(())
        })
    }

    pub fn validate(&self) -> Result<()> {
        if self.project_id.is_empty() {
            return Err(EngineError::Validation("project_id cannot be empty".to_string()));
        }
        if self.session_id.is_empty() {
            return Err(EngineError::Validation("session_id cannot be empty".to_string()));
        }
        if self.event_name.is_empty() {
            return Err(EngineError::Validation("event_name cannot be empty".to_string()));
        }

        if let Err(_) = DateTime::parse_from_rfc3339(&self.timestamp) {
            return Err(EngineError::Validation(format!(
                "Invalid timestamp format: {}",
                self.timestamp
            )));
        }

        Ok(())
    }

    pub fn to_json(&self) -> PyResult<String> {
        Ok(serde_json::to_string(self)?)
    }

    #[staticmethod]
    pub fn from_json(json_str: &str) -> PyResult<Self> {
        Ok(serde_json::from_str(json_str)?)
    }

    pub fn get_size_estimate(&self) -> usize {
        let mut size = std::mem::size_of::<Self>();
        size += self.id.len();
        size += self.project_id.len();
        size += self.session_id.len();
        size += self.user_id.as_ref().map(|s| s.len()).unwrap_or(0);
        size += self.event_name.len();
        size += self.event_type.len();
        size += self.timestamp.len();
        size += self.url.as_ref().map(|s| s.len()).unwrap_or(0);
        size += self.referrer.as_ref().map(|s| s.len()).unwrap_or(0);
        size += self.user_agent.as_ref().map(|s| s.len()).unwrap_or(0);
        size += self.ip_address.as_ref().map(|s| s.len()).unwrap_or(0);
        size
    }
}

#[pyclass]
pub struct EventBatch {
    events: Vec<Event>,
    project_id: String,
}

#[pymethods]
impl EventBatch {
    #[new]
    pub fn new(project_id: String) -> Self {
        EventBatch {
            events: Vec::new(),
            project_id,
        }
    }

    pub fn add(&mut self, event: Event) -> PyResult<()> {
        if event.project_id != self.project_id {
            return Err(EngineError::Validation(format!(
                "Event project_id {} does not match batch project_id {}",
                event.project_id, self.project_id
            ))
            .into());
        }
        event.validate()?;
        self.events.push(event);
        Ok(())
    }

    pub fn extend(&mut self, events: Vec<Event>) -> PyResult<()> {
        for event in events {
            self.add(event)?;
        }
        Ok(())
    }

    pub fn len(&self) -> usize {
        self.events.len()
    }

    pub fn is_empty(&self) -> bool {
        self.events.is_empty()
    }

    pub fn total_size_bytes(&self) -> usize {
        self.events.iter().map(|e| e.get_size_estimate()).sum()
    }

    pub fn validate_all(&self) -> PyResult<()> {
        for event in &self.events {
            event.validate()?;
        }
        Ok(())
    }

    pub fn dedupe_by_id(&mut self) {
        let mut seen = std::collections::HashSet::new();
        self.events.retain(|e| seen.insert(e.id.clone()));
    }

    pub fn sort_by_timestamp(&mut self) {
        self.events.sort_by(|a, b| a.timestamp.cmp(&b.timestamp));
    }

    pub fn group_by_user_id(&self) -> HashMap<Option<String>, Vec<Event>> {
        let mut groups: HashMap<Option<String>, Vec<Event>> = HashMap::new();
        for event in &self.events {
            groups
                .entry(event.user_id.clone())
                .or_default()
                .push(event.clone());
        }
        groups
    }

    pub fn group_by_session_id(&self) -> HashMap<String, Vec<Event>> {
        let mut groups: HashMap<String, Vec<Event>> = HashMap::new();
        for event in &self.events {
            groups
                .entry(event.session_id.clone())
                .or_default()
                .push(event.clone());
        }
        groups
    }

    pub fn group_by_event_name(&self) -> HashMap<String, Vec<Event>> {
        let mut groups: HashMap<String, Vec<Event>> = HashMap::new();
        for event in &self.events {
            groups
                .entry(event.event_name.clone())
                .or_default()
                .push(event.clone());
        }
        groups
    }
}

#[pyfunction]
pub fn process_event_batch(events: Vec<Event>) -> PyResult<usize> {
    use rayon::prelude::*;

    let valid_count: usize = events
        .par_iter()
        .filter(|event| event.validate().is_ok())
        .count();

    Ok(valid_count)
}

pub struct EventStore {
    events: DashMap<String, Event, RandomState>,
    session_index: DashMap<String, Vec<String>, RandomState>,
    user_index: DashMap<String, Vec<String>, RandomState>,
    event_name_index: DashMap<String, Vec<String>, RandomState>,
}

impl EventStore {
    pub fn new() -> Self {
        EventStore {
            events: DashMap::with_hasher(RandomState::default()),
            session_index: DashMap::with_hasher(RandomState::default()),
            user_index: DashMap::with_hasher(RandomState::default()),
            event_name_index: DashMap::with_hasher(RandomState::default()),
        }
    }

    pub fn insert(&self, event: Event) -> Result<()> {
        event.validate()?;

        let event_id = event.id.clone();
        let session_id = event.session_id.clone();
        let user_id = event.user_id.clone();
        let event_name = event.event_name.clone();

        self.events.insert(event_id.clone(), event);

        self.session_index
            .entry(session_id)
            .or_default()
            .push(event_id.clone());

        if let Some(uid) = user_id {
            self.user_index
                .entry(uid)
                .or_default()
                .push(event_id.clone());
        }

        self.event_name_index
            .entry(event_name)
            .or_default()
            .push(event_id);

        Ok(())
    }

    pub fn get(&self, event_id: &str) -> Option<Event> {
        self.events.get(event_id).map(|e| e.value().clone())
    }

    pub fn get_by_session(&self, session_id: &str) -> Vec<Event> {
        self.session_index
            .get(session_id)
            .map(|ids| {
                ids.iter()
                    .filter_map(|id| self.events.get(id).map(|e| e.value().clone()))
                    .collect()
            })
            .unwrap_or_default()
    }

    pub fn get_by_user(&self, user_id: &str) -> Vec<Event> {
        self.user_index
            .get(user_id)
            .map(|ids| {
                ids.iter()
                    .filter_map(|id| self.events.get(id).map(|e| e.value().clone()))
                    .collect()
            })
            .unwrap_or_default()
    }

    pub fn get_by_event_name(&self, event_name: &str) -> Vec<Event> {
        self.event_name_index
            .get(event_name)
            .map(|ids| {
                ids.iter()
                    .filter_map(|id| self.events.get(id).map(|e| e.value().clone()))
                    .collect()
            })
            .unwrap_or_default()
    }

    pub fn len(&self) -> usize {
        self.events.len()
    }

    pub fn is_empty(&self) -> bool {
        self.events.is_empty()
    }

    pub fn clear(&self) {
        self.events.clear();
        self.session_index.clear();
        self.user_index.clear();
        self.event_name_index.clear();
    }
}

impl Default for EventStore {
    fn default() -> Self {
        Self::new()
    }
}
