pub mod event;
pub mod pipeline;
pub mod analytics;
pub mod ffi;
pub mod config;
pub mod error;

use pyo3::prelude::*;

#[pymodule]
fn data_engine(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_class::<event::Event>()?;
    m.add_class::<event::EventBatch>()?;
    m.add_class::<pipeline::DataPipeline>()?;
    m.add_class::<analytics::AnalyticsEngine>()?;

    m.add_function(wrap_pyfunction!(event::process_event_batch, m)?)?;
    m.add_function(wrap_pyfunction!(analytics::calculate_retention, m)?)?;
    m.add_function(wrap_pyfunction!(analytics::calculate_funnel, m)?)?;

    Ok(())
}
