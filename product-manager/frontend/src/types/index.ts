import { UUID } from "crypto";

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
  role: string;
  avatar_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  logo_url: string | null;
  settings: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface Project {
  id: string;
  organization_id: string;
  name: string;
  slug: string;
  description: string | null;
  icon_url: string | null;
  config: Record<string, any>;
  api_key: string;
  is_public: boolean;
  created_at: string;
  updated_at: string;
}

export interface Event {
  id: string;
  project_id: string;
  session_id: string;
  user_id: string | null;
  event_name: string;
  event_type: string;
  properties: Record<string, any>;
  user_properties: Record<string, any>;
  timestamp: string;
  url: string | null;
  referrer: string | null;
  user_agent: string | null;
  ip_address: string | null;
  screen_resolution: string | null;
  device_type: string | null;
  browser: string | null;
  os: string | null;
  country: string | null;
  region: string | null;
  city: string | null;
  created_at: string;
  updated_at: string;
}

export interface FeatureFlag {
  id: string;
  project_id: string;
  key: string;
  name: string;
  description: string | null;
  flag_type: string;
  default_value: string;
  is_enabled: boolean;
  is_archived: boolean;
  rollout_percentage: number;
  targeting_rules: Record<string, any>[];
  variations: Record<string, any>[];
  tags: string[];
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface SessionRecording {
  id: string;
  project_id: string;
  session_id: string;
  user_id: string | null;
  user_distinct_id: string | null;
  start_time: string;
  end_time: string;
  duration: number;
  event_count: number;
  page_count: number;
  pages_visited: string[];
  start_url: string;
  entry_point: string | null;
  exit_point: string | null;
  user_agent: string | null;
  device_type: string | null;
  browser: string | null;
  browser_version: string | null;
  os: string | null;
  os_version: string | null;
  screen_width: number | null;
  screen_height: number | null;
  viewport_width: number | null;
  viewport_height: number | null;
  country: string | null;
  region: string | null;
  city: string | null;
  ip_address: string | null;
  is_bookmarked: boolean;
  is_ignored: boolean;
  notes: string | null;
  processed: boolean;
  processing_error: string | null;
  created_at: string;
  updated_at: string;
}

export interface Survey {
  id: string;
  project_id: string;
  name: string;
  title: string;
  description: string | null;
  survey_type: string;
  status: string;
  language: string;
  theme: Record<string, any>;
  targeting_rules: Record<string, any>[];
  trigger_conditions: Record<string, any>;
  scheduling: Record<string, any>;
  start_date: string | null;
  end_date: string | null;
  max_responses: number | null;
  is_anonymous: boolean;
  allow_multiple_responses: boolean;
  response_limit_per_user: number;
  thank_you_message: string | null;
  redirect_url: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface Pipeline {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  pipeline_type: string;
  status: string;
  version: number;
  config: Record<string, any>;
  source_config: Record<string, any>;
  transform_config: Record<string, any>[];
  destination_config: Record<string, any>;
  error_handling: Record<string, any>;
  retry_policy: Record<string, any>;
  schedule_type: string;
  cron_expression: string | null;
  is_active: boolean;
  last_run_at: string | null;
  next_run_at: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface PageView {
  id: string;
  project_id: string;
  session_id: string;
  user_id: string | null;
  page_url: string;
  page_title: string | null;
  referrer: string | null;
  referrer_domain: string | null;
  user_agent: string | null;
  ip_address: string | null;
  device_type: string | null;
  browser: string | null;
  browser_version: string | null;
  os: string | null;
  os_version: string | null;
  screen_width: number | null;
  screen_height: number | null;
  viewport_width: number | null;
  viewport_height: number | null;
  country: string | null;
  region: string | null;
  city: string | null;
  language: string | null;
  time_on_page: number;
  scroll_depth: number;
  is_bounce: boolean;
  is_entry: boolean;
  is_exit: boolean;
  timestamp: string;
  utm_source: string | null;
  utm_medium: string | null;
  utm_campaign: string | null;
  utm_term: string | null;
  utm_content: string | null;
  created_at: string;
  updated_at: string;
}

export interface WebSession {
  id: string;
  project_id: string;
  session_id: string;
  user_id: string | null;
  start_time: string;
  end_time: string;
  duration: number;
  page_count: number;
  event_count: number;
  pages_visited: string[];
  entry_page: string;
  exit_page: string;
  referrer: string | null;
  referrer_domain: string | null;
  device_type: string | null;
  browser: string | null;
  os: string | null;
  country: string | null;
  region: string | null;
  is_bounce: boolean;
  is_new_user: boolean;
  is_returning_user: boolean;
  utm_source: string | null;
  utm_medium: string | null;
  utm_campaign: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApiResponse<T> {
  data: T;
  message?: string;
  status: "success" | "error";
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface TimeSeriesData {
  timestamp: string;
  value: number;
}
