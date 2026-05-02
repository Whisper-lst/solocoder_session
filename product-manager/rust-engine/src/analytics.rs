use std::collections::{HashMap, HashSet};
use std::sync::Arc;

use pyo3::prelude::*;
use serde::{Deserialize, Serialize};
use chrono::{DateTime, Duration, NaiveDate, Utc};
use ahash::RandomState;
use dashmap::DashMap;
use rayon::prelude::*;

use crate::error::{Result, EngineError};
use crate::event::Event;

#[pyclass]
pub struct AnalyticsEngine {
    config: AnalyticsConfig,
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

impl Default for AnalyticsConfig {
    fn default() -> Self {
        AnalyticsConfig {
            max_cohorts: 1000,
            max_retention_days: 90,
            max_funnel_steps: 10,
            sampling_enabled: false,
            sampling_rate: 1.0,
            precision: 2,
        }
    }
}

#[pymethods]
impl AnalyticsEngine {
    #[new]
    pub fn new() -> Self {
        AnalyticsEngine {
            config: AnalyticsConfig::default(),
        }
    }

    pub fn calculate_retention(
        &self,
        events: Vec<Event>,
        start_event: &str,
        return_event: &str,
        start_date: Option<&str>,
        end_date: Option<&str>,
    ) -> PyResult<RetentionResult> {
        let result = calculate_retention_internal(
            &events,
            start_event,
            return_event,
            start_date,
            end_date,
            &self.config,
        )?;
        Ok(result)
    }

    pub fn calculate_funnel(
        &self,
        events: Vec<Event>,
        steps: Vec<String>,
        start_date: Option<&str>,
        end_date: Option<&str>,
    ) -> PyResult<FunnelResult> {
        let result = calculate_funnel_internal(
            &events,
            &steps,
            start_date,
            end_date,
            &self.config,
        )?;
        Ok(result)
    }

    pub fn calculate_dau(
        &self,
        events: Vec<Event>,
        start_date: Option<&str>,
        end_date: Option<&str>,
    ) -> PyResult<Vec<DailyActiveUsers>> {
        let result = calculate_dau_internal(&events, start_date, end_date)?;
        Ok(result)
    }

    pub fn calculate_mau(
        &self,
        events: Vec<Event>,
        start_date: Option<&str>,
        end_date: Option<&str>,
    ) -> PyResult<Vec<MonthlyActiveUsers>> {
        let result = calculate_mau_internal(&events, start_date, end_date)?;
        Ok(result)
    }
}

#[pyclass]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RetentionResult {
    #[pyo3(get)]
    pub start_event: String,
    #[pyo3(get)]
    pub return_event: String,
    #[pyo3(get)]
    pub start_date: String,
    #[pyo3(get)]
    pub end_date: String,
    #[pyo3(get)]
    pub cohorts: Vec<CohortData>,
    #[pyo3(get)]
    pub total_users: usize,
}

#[pyclass]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CohortData {
    #[pyo3(get)]
    pub cohort_date: String,
    #[pyo3(get)]
    pub cohort_size: usize,
    #[pyo3(get)]
    pub retention_rates: Vec<f64>,
    #[pyo3(get)]
    pub retention_counts: Vec<usize>,
}

#[pyclass]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FunnelResult {
    #[pyo3(get)]
    pub steps: Vec<String>,
    #[pyo3(get)]
    pub start_date: String,
    #[pyo3(get)]
    pub end_date: String,
    #[pyo3(get)]
    pub funnel_steps: Vec<FunnelStepData>,
    #[pyo3(get)]
    pub total_users: usize,
    #[pyo3(get)]
    pub conversion_rate: f64,
}

#[pyclass]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FunnelStepData {
    #[pyo3(get)]
    pub step: usize,
    #[pyo3(get)]
    pub event_name: String,
    #[pyo3(get)]
    pub count: usize,
    #[pyo3(get)]
    pub conversion_from_start: f64,
    #[pyo3(get)]
    pub conversion_from_previous: f64,
    #[pyo3(get)]
    pub drop_off: f64,
}

#[pyclass]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DailyActiveUsers {
    #[pyo3(get)]
    pub date: String,
    #[pyo3(get)]
    pub dau: usize,
    #[pyo3(get)]
    pub events_count: usize,
}

#[pyclass]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct MonthlyActiveUsers {
    #[pyo3(get)]
    pub month: String,
    #[pyo3(get)]
    pub mau: usize,
}

#[pyfunction]
pub fn calculate_retention(
    events: Vec<Event>,
    start_event: &str,
    return_event: &str,
    start_date: Option<&str>,
    end_date: Option<&str>,
) -> PyResult<RetentionResult> {
    let config = AnalyticsConfig::default();
    calculate_retention_internal(&events, start_event, return_event, start_date, end_date, &config)
}

fn calculate_retention_internal(
    events: &[Event],
    start_event: &str,
    return_event: &str,
    start_date: Option<&str>,
    end_date: Option<&str>,
    config: &AnalyticsConfig,
) -> Result<RetentionResult> {
    let start_dt = start_date
        .and_then(|s| DateTime::parse_from_rfc3339(s).ok())
        .unwrap_or_else(|| Utc::now() - Duration::days(90));

    let end_dt = end_date
        .and_then(|s| DateTime::parse_from_rfc3339(s).ok())
        .unwrap_or_else(Utc::now);

    let filtered_events: Vec<&Event> = events
        .iter()
        .filter(|e| {
            if let Ok(ts) = DateTime::parse_from_rfc3339(&e.timestamp) {
                ts >= start_dt && ts <= end_dt
            } else {
                false
            }
        })
        .collect();

    let mut user_first_event: HashMap<Option<String>, DateTime<Utc>> = HashMap::new();
    let mut user_return_events: HashMap<Option<String>, Vec<DateTime<Utc>>> = HashMap::new();

    for event in &filtered_events {
        if let Ok(ts) = DateTime::parse_from_rfc3339(&event.timestamp) {
            let ts_utc = ts.with_timezone(&Utc);

            if event.event_name == start_event {
                user_first_event
                    .entry(event.user_id.clone())
                    .and_modify(|existing| {
                        if ts_utc < *existing {
                            *existing = ts_utc;
                        }
                    })
                    .or_insert(ts_utc);
            }

            if event.event_name == return_event {
                user_return_events
                    .entry(event.user_id.clone())
                    .or_default()
                    .push(ts_utc);
            }
        }
    }

    let mut cohorts: HashMap<NaiveDate, HashSet<Option<String>>> = HashMap::new();

    for (user_id, first_ts) in &user_first_event {
        let cohort_date = first_ts.date_naive();
        cohorts
            .entry(cohort_date)
            .or_default()
            .insert(user_id.clone());
    }

    let mut cohort_data_list: Vec<CohortData> = Vec::new();
    let mut sorted_cohort_dates: Vec<&NaiveDate> = cohorts.keys().collect();
    sorted_cohort_dates.sort();

    for &cohort_date in &sorted_cohort_dates {
        let cohort_users = cohorts.get(cohort_date).unwrap();
        let cohort_size = cohort_users.len();

        let max_weeks = 12;
        let mut retention_counts: Vec<usize> = vec![cohort_size];
        let mut retention_rates: Vec<f64> = vec![1.0];

        for week in 1..max_weeks {
            let week_start = cohort_date + Duration::weeks(week as i64);
            let week_end = week_start + Duration::weeks(1);

            let mut returning_count = 0;

            for user_id in cohort_users {
                if let Some(return_dates) = user_return_events.get(user_id) {
                    for &return_ts in return_dates {
                        let return_date = return_ts.date_naive();
                        if return_date >= week_start && return_date < week_end {
                            returning_count += 1;
                            break;
                        }
                    }
                }
            }

            retention_counts.push(returning_count);
            retention_rates.push(if cohort_size > 0 {
                (returning_count as f64) / (cohort_size as f64)
            } else {
                0.0
            });
        }

        cohort_data_list.push(CohortData {
            cohort_date: cohort_date.to_string(),
            cohort_size,
            retention_rates,
            retention_counts,
        });
    }

    Ok(RetentionResult {
        start_event: start_event.to_string(),
        return_event: return_event.to_string(),
        start_date: start_dt.to_rfc3339(),
        end_date: end_dt.to_rfc3339(),
        cohorts: cohort_data_list,
        total_users: user_first_event.len(),
    })
}

#[pyfunction]
pub fn calculate_funnel(
    events: Vec<Event>,
    steps: Vec<String>,
    start_date: Option<&str>,
    end_date: Option<&str>,
) -> PyResult<FunnelResult> {
    let config = AnalyticsConfig::default();
    calculate_funnel_internal(&events, &steps, start_date, end_date, &config)
}

fn calculate_funnel_internal(
    events: &[Event],
    steps: &[String],
    start_date: Option<&str>,
    end_date: Option<&str>,
    config: &AnalyticsConfig,
) -> Result<FunnelResult> {
    if steps.is_empty() {
        return Err(EngineError::Validation(
            "Funnel must have at least one step".to_string(),
        ));
    }

    if steps.len() > config.max_funnel_steps {
        return Err(EngineError::Validation(format!(
            "Funnel cannot have more than {} steps",
            config.max_funnel_steps
        )));
    }

    let start_dt = start_date
        .and_then(|s| DateTime::parse_from_rfc3339(s).ok())
        .unwrap_or_else(|| Utc::now() - Duration::days(30));

    let end_dt = end_date
        .and_then(|s| DateTime::parse_from_rfc3339(s).ok())
        .unwrap_or_else(Utc::now);

    let mut user_events: HashMap<String, Vec<(String, DateTime<Utc>)>> = HashMap::new();

    for event in events {
        if steps.contains(&event.event_name) {
            if let Ok(ts) = DateTime::parse_from_rfc3339(&event.timestamp) {
                if ts >= start_dt && ts <= end_dt {
                    let user_key = event
                        .user_id
                        .clone()
                        .unwrap_or_else(|| format!("anon:{}", event.session_id));

                    user_events
                        .entry(user_key)
                        .or_default()
                        .push((event.event_name.clone(), ts.with_timezone(&Utc)));
                }
            }
        }
    }

    for events in user_events.values_mut() {
        events.sort_by(|a, b| a.1.cmp(&b.1));
    }

    let mut step_counts: Vec<usize> = vec![0; steps.len()];
    let mut users_at_step: Vec<HashSet<String>> = vec![HashSet::new(); steps.len()];

    for (user_id, events) in &user_events {
        let mut step_idx = 0;
        let mut first_step_time: Option<DateTime<Utc>> = None;

        for (event_name, event_time) in events {
            if step_idx >= steps.len() {
                break;
            }

            if event_name == &steps[step_idx] {
                if step_idx == 0 {
                    first_step_time = Some(*event_time);
                }

                if step_idx == 0 || event_time > first_step_time.unwrap() {
                    users_at_step[step_idx].insert(user_id.clone());
                    step_idx += 1;
                }
            }
        }
    }

    for i in 0..steps.len() {
        step_counts[i] = users_at_step[i].len();
    }

    let mut funnel_steps: Vec<FunnelStepData> = Vec::new();
    let total_users = step_counts[0];

    for (i, step) in steps.iter().enumerate() {
        let count = step_counts[i];
        let conversion_from_start = if total_users > 0 {
            (count as f64) / (total_users as f64)
        } else {
            0.0
        };

        let conversion_from_previous = if i == 0 {
            1.0
        } else if step_counts[i - 1] > 0 {
            (count as f64) / (step_counts[i - 1] as f64)
        } else {
            0.0
        };

        let drop_off = if i == 0 {
            0.0
        } else {
            1.0 - conversion_from_previous
        };

        funnel_steps.push(FunnelStepData {
            step: i + 1,
            event_name: step.clone(),
            count,
            conversion_from_start,
            conversion_from_previous,
            drop_off,
        });
    }

    let conversion_rate = if total_users > 0 && !steps.is_empty() {
        (step_counts.last().unwrap_or(&0) as f64) / (total_users as f64)
    } else {
        0.0
    };

    Ok(FunnelResult {
        steps: steps.to_vec(),
        start_date: start_dt.to_rfc3339(),
        end_date: end_dt.to_rfc3339(),
        funnel_steps,
        total_users,
        conversion_rate,
    })
}

fn calculate_dau_internal(
    events: &[Event],
    start_date: Option<&str>,
    end_date: Option<&str>,
) -> Result<Vec<DailyActiveUsers>> {
    let start_dt = start_date
        .and_then(|s| DateTime::parse_from_rfc3339(s).ok())
        .unwrap_or_else(|| Utc::now() - Duration::days(30));

    let end_dt = end_date
        .and_then(|s| DateTime::parse_from_rfc3339(s).ok())
        .unwrap_or_else(Utc::now);

    let mut daily_data: HashMap<NaiveDate, (HashSet<Option<String>>, usize)> = HashMap::new();

    for event in events {
        if let Ok(ts) = DateTime::parse_from_rfc3339(&event.timestamp) {
            let ts_utc = ts.with_timezone(&Utc);
            if ts_utc >= start_dt && ts_utc <= end_dt {
                let date = ts_utc.date_naive();
                let entry = daily_data.entry(date).or_default();
                entry.0.insert(event.user_id.clone());
                entry.1 += 1;
            }
        }
    }

    let mut result: Vec<DailyActiveUsers> = daily_data
        .into_iter()
        .map(|(date, (users, events_count))| DailyActiveUsers {
            date: date.to_string(),
            dau: users.len(),
            events_count,
        })
        .collect();

    result.sort_by(|a, b| a.date.cmp(&b.date));

    Ok(result)
}

fn calculate_mau_internal(
    events: &[Event],
    start_date: Option<&str>,
    end_date: Option<&str>,
) -> Result<Vec<MonthlyActiveUsers>> {
    let start_dt = start_date
        .and_then(|s| DateTime::parse_from_rfc3339(s).ok())
        .unwrap_or_else(|| Utc::now() - Duration::days(90));

    let end_dt = end_date
        .and_then(|s| DateTime::parse_from_rfc3339(s).ok())
        .unwrap_or_else(Utc::now);

    let mut monthly_data: HashMap<String, HashSet<Option<String>>> = HashMap::new();

    for event in events {
        if let Ok(ts) = DateTime::parse_from_rfc3339(&event.timestamp) {
            let ts_utc = ts.with_timezone(&Utc);
            if ts_utc >= start_dt && ts_utc <= end_dt {
                let month = format!("{}-{:02}", ts_utc.year(), ts_utc.month());
                monthly_data
                    .entry(month)
                    .or_default()
                    .insert(event.user_id.clone());
            }
        }
    }

    let mut result: Vec<MonthlyActiveUsers> = monthly_data
        .into_iter()
        .map(|(month, users)| MonthlyActiveUsers {
            month,
            mau: users.len(),
        })
        .collect();

    result.sort_by(|a, b| a.month.cmp(&b.month));

    Ok(result)
}
