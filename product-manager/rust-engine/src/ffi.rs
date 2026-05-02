use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList, PyString, PyTuple};
use std::collections::HashMap;

use crate::error::{Result, EngineError};
use crate::event::{Event, EventBatch, process_event_batch};
use crate::analytics::{
    AnalyticsEngine, calculate_retention, calculate_funnel,
    RetentionResult, FunnelResult, DailyActiveUsers, MonthlyActiveUsers,
};
use crate::pipeline::{DataPipeline, PipelineConfig, PipelineStatsSnapshot, BatchResult};

#[pyfunction]
pub fn py_process_events(events: &PyList) -> PyResult<usize> {
    let rust_events: Vec<Event> = events
        .iter()
        .map(|item| -> PyResult<Event> {
            let dict = item.downcast::<PyDict>()?;
            let json_str = dict.call_method0("to_json")?.extract::<String>()?;
            let event: Event = serde_json::from_str(&json_str)?;
            Ok(event)
        })
        .collect::<PyResult<_>>()?;

    Ok(process_event_batch(rust_events)?)
}

#[pyfunction]
pub fn py_create_event(
    project_id: String,
    session_id: String,
    event_name: String,
    event_type: Option<String>,
    user_id: Option<String>,
) -> PyResult<Event> {
    Ok(Event::new(
        project_id,
        session_id,
        event_name,
        event_type,
        user_id,
    ))
}

#[pyfunction]
pub fn py_event_to_json(event: &Event) -> PyResult<String> {
    event.to_json()
}

#[pyfunction]
pub fn py_event_from_json(json_str: &str) -> PyResult<Event> {
    Event::from_json(json_str)
}

#[pyfunction]
pub fn py_create_event_batch(project_id: String) -> PyResult<EventBatch> {
    Ok(EventBatch::new(project_id))
}

#[pyfunction]
pub fn py_batch_add(batch: &mut EventBatch, event: Event) -> PyResult<()> {
    batch.add(event)
}

#[pyfunction]
pub fn py_batch_len(batch: &EventBatch) -> PyResult<usize> {
    Ok(batch.len())
}

#[pyfunction]
pub fn py_batch_dedupe(batch: &mut EventBatch) -> PyResult<()> {
    batch.dedupe_by_id();
    Ok(())
}

#[pyfunction]
pub fn py_batch_sort(batch: &mut EventBatch) -> PyResult<()> {
    batch.sort_by_timestamp();
    Ok(())
}

#[pyfunction]
pub fn py_calculate_retention_py(
    events: &PyList,
    start_event: &str,
    return_event: &str,
    start_date: Option<&str>,
    end_date: Option<&str>,
) -> PyResult<RetentionResult> {
    let rust_events: Vec<Event> = events
        .iter()
        .map(|item| -> PyResult<Event> {
            if let Ok(event) = item.extract::<Event>() {
                return Ok(event);
            }
            let dict = item.downcast::<PyDict>()?;
            let json_str = dict.call_method0("to_json")?.extract::<String>()?;
            let event: Event = serde_json::from_str(&json_str)?;
            Ok(event)
        })
        .collect::<PyResult<_>>()?;

    calculate_retention(rust_events, start_event, return_event, start_date, end_date)
}

#[pyfunction]
pub fn py_calculate_funnel_py(
    events: &PyList,
    steps: Vec<String>,
    start_date: Option<&str>,
    end_date: Option<&str>,
) -> PyResult<FunnelResult> {
    let rust_events: Vec<Event> = events
        .iter()
        .map(|item| -> PyResult<Event> {
            if let Ok(event) = item.extract::<Event>() {
                return Ok(event);
            }
            let dict = item.downcast::<PyDict>()?;
            let json_str = dict.call_method0("to_json")?.extract::<String>()?;
            let event: Event = serde_json::from_str(&json_str)?;
            Ok(event)
        })
        .collect::<PyResult<_>>()?;

    calculate_funnel(rust_events, steps, start_date, end_date)
}

#[pyfunction]
pub fn py_create_analytics_engine() -> PyResult<AnalyticsEngine> {
    Ok(AnalyticsEngine::new())
}

#[pyfunction]
pub fn py_create_data_pipeline(id: String) -> PyResult<DataPipeline> {
    Ok(DataPipeline::new(id))
}

#[pyfunction]
pub fn py_create_pipeline_config() -> PyResult<PipelineConfig> {
    Ok(PipelineConfig::default())
}

#[pyfunction]
pub fn retention_result_to_dict(result: &RetentionResult, py: Python) -> PyResult<Py<PyDict>> {
    let dict = PyDict::new(py);

    dict.set_item("start_event", result.start_event.clone())?;
    dict.set_item("return_event", result.return_event.clone())?;
    dict.set_item("start_date", result.start_date.clone())?;
    dict.set_item("end_date", result.end_date.clone())?;
    dict.set_item("total_users", result.total_users)?;

    let cohorts_list = PyList::empty(py);
    for cohort in &result.cohorts {
        let cohort_dict = PyDict::new(py);
        cohort_dict.set_item("cohort_date", cohort.cohort_date.clone())?;
        cohort_dict.set_item("cohort_size", cohort.cohort_size)?;

        let rates_list = PyList::new(py, &cohort.retention_rates);
        cohort_dict.set_item("retention_rates", rates_list)?;

        let counts_list = PyList::new(py, &cohort.retention_counts);
        cohort_dict.set_item("retention_counts", counts_list)?;

        cohorts_list.append(cohort_dict)?;
    }
    dict.set_item("cohorts", cohorts_list)?;

    Ok(dict.into())
}

#[pyfunction]
pub fn funnel_result_to_dict(result: &FunnelResult, py: Python) -> PyResult<Py<PyDict>> {
    let dict = PyDict::new(py);

    let steps_list = PyList::new(py, &result.steps);
    dict.set_item("steps", steps_list)?;
    dict.set_item("start_date", result.start_date.clone())?;
    dict.set_item("end_date", result.end_date.clone())?;
    dict.set_item("total_users", result.total_users)?;
    dict.set_item("conversion_rate", result.conversion_rate)?;

    let funnel_steps_list = PyList::empty(py);
    for step in &result.funnel_steps {
        let step_dict = PyDict::new(py);
        step_dict.set_item("step", step.step)?;
        step_dict.set_item("event_name", step.event_name.clone())?;
        step_dict.set_item("count", step.count)?;
        step_dict.set_item("conversion_from_start", step.conversion_from_start)?;
        step_dict.set_item("conversion_from_previous", step.conversion_from_previous)?;
        step_dict.set_item("drop_off", step.drop_off)?;

        funnel_steps_list.append(step_dict)?;
    }
    dict.set_item("funnel_steps", funnel_steps_list)?;

    Ok(dict.into())
}

#[pyfunction]
pub fn dau_list_to_dict(dau_list: Vec<DailyActiveUsers>, py: Python) -> PyResult<Py<PyList>> {
    let list = PyList::empty(py);

    for dau in dau_list {
        let dict = PyDict::new(py);
        dict.set_item("date", dau.date)?;
        dict.set_item("dau", dau.dau)?;
        dict.set_item("events_count", dau.events_count)?;
        list.append(dict)?;
    }

    Ok(list.into())
}

pub fn register_ffi_modules(py: Python, m: &PyModule) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(py_process_events, m)?)?;
    m.add_function(wrap_pyfunction!(py_create_event, m)?)?;
    m.add_function(wrap_pyfunction!(py_event_to_json, m)?)?;
    m.add_function(wrap_pyfunction!(py_event_from_json, m)?)?;
    m.add_function(wrap_pyfunction!(py_create_event_batch, m)?)?;
    m.add_function(wrap_pyfunction!(py_batch_add, m)?)?;
    m.add_function(wrap_pyfunction!(py_batch_len, m)?)?;
    m.add_function(wrap_pyfunction!(py_batch_dedupe, m)?)?;
    m.add_function(wrap_pyfunction!(py_batch_sort, m)?)?;
    m.add_function(wrap_pyfunction!(py_calculate_retention_py, m)?)?;
    m.add_function(wrap_pyfunction!(py_calculate_funnel_py, m)?)?;
    m.add_function(wrap_pyfunction!(py_create_analytics_engine, m)?)?;
    m.add_function(wrap_pyfunction!(py_create_data_pipeline, m)?)?;
    m.add_function(wrap_pyfunction!(py_create_pipeline_config, m)?)?;
    m.add_function(wrap_pyfunction!(retention_result_to_dict, m)?)?;
    m.add_function(wrap_pyfunction!(funnel_result_to_dict, m)?)?;
    m.add_function(wrap_pyfunction!(dau_list_to_dict, m)?)?;

    Ok(())
}
