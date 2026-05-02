/**
 * Product Manager Web SDK 类型定义
 */

export interface EventProperties {
  [key: string]: any;
}

export interface UserProperties {
  [key: string]: any;
}

export interface Event {
  event_name: string;
  event_type: EventType;
  properties?: EventProperties;
  user_properties?: UserProperties;
  timestamp?: string;
  url?: string;
  referrer?: string;
}

export type EventType =
  | "pageview"
  | "click"
  | "scroll"
  | "form_submit"
  | "search"
  | "custom"
  | "identify"
  | "alias"
  | "group"
  | "view_item"
  | "add_to_cart"
  | "remove_from_cart"
  | "begin_checkout"
  | "purchase"
  | "share"
  | "sign_up"
  | "login"
  | "logout";

export interface IdentifyPayload {
  user_id?: string;
  anonymous_id?: string;
  properties?: UserProperties;
}

export interface GroupPayload {
  group_id: string;
  properties?: EventProperties;
}

export interface AliasPayload {
  previous_id: string;
  new_id?: string;
}

export interface PagePayload {
  title?: string;
  url?: string;
  path?: string;
  search?: string;
  referrer?: string;
  properties?: EventProperties;
}

export interface TrackPayload {
  event_name: string;
  properties?: EventProperties;
  timestamp?: string;
}

export interface FeatureFlag {
  key: string;
  name: string;
  flag_type: "boolean" | "string" | "number" | "json";
  default_value: string;
  is_enabled: boolean;
  rollout_percentage: number;
  targeting_rules?: TargetingRule[];
  variations?: Variation[];
}

export interface TargetingRule {
  id: string;
  name: string;
  conditions: Condition[];
  operator: "and" | "or";
  value: string;
  rollout_percentage?: number;
}

export interface Condition {
  attribute: string;
  operator:
    | "equals"
    | "not_equals"
    | "contains"
    | "not_contains"
    | "greater_than"
    | "less_than"
    | "greater_than_or_equal"
    | "less_than_or_equal"
    | "starts_with"
    | "ends_with"
    | "in"
    | "not_in"
    | "exists"
    | "not_exists";
  value: any;
}

export interface Variation {
  id: string;
  name: string;
  value: string;
  weight: number;
}

export interface FeatureFlagEvaluation {
  flag_key: string;
  value: string | boolean | number | any;
  is_enabled: boolean;
  reason: string;
  variant_id?: string;
  variant_name?: string;
}

export interface SessionRecordingConfig {
  enabled: boolean;
  sample_rate?: number;
  capture_inputs?: boolean;
  capture_console?: boolean;
  capture_network?: boolean;
  capture_errors?: boolean;
  mask_inputs?: boolean;
  mask_text?: boolean;
  mask_all_text?: boolean;
  allowed_domains?: string[];
  blocked_domains?: string[];
  canvas_selector?: string;
  max_session_duration?: number;
}

export interface SDKConfig {
  api_key: string;
  api_host?: string;
  api_path?: string;

  flush_interval?: number;
  flush_at?: number;
  max_retries?: number;
  retry_delay?: number;

  disable_automatic_pageview?: boolean;
  disable_automatic_clicks?: boolean;
  disable_automatic_forms?: boolean;
  disable_automatic_scroll?: boolean;

  session_recording?: SessionRecordingConfig;

  feature_flags?: {
    enabled: boolean;
    polling_interval?: number;
    bootstrap_flags?: Record<string, string>;
  };

  anonymize_ip?: boolean;
  respect_dnt?: boolean;
  opt_out?: boolean;

  cookie_domain?: string;
  cookie_prefix?: string;
  cookie_expiration?: number;

  debug?: boolean;
  test_mode?: boolean;
}

export interface SDKState {
  anonymous_id: string;
  user_id?: string;
  group_id?: string;
  session_id: string;
  properties: UserProperties;
  group_properties: EventProperties;
  referrer: string;
  referring_domain: string;
  search: string;
  path: string;
  url: string;
  title: string;
  device: DeviceInfo;
}

export interface DeviceInfo {
  user_agent: string;
  screen_width: number;
  screen_height: number;
  viewport_width: number;
  viewport_height: number;
  device_type: "desktop" | "mobile" | "tablet";
  browser: string;
  browser_version: string;
  os: string;
  os_version: string;
  language: string;
  timezone: string;
}

export interface BatchEvent {
  events: Event[];
  sent_at: string;
  sent_from_ip?: string;
  sent_from_user_agent?: string;
}

export interface APIResponse<T = any> {
  success: boolean;
  message?: string;
  data?: T;
}

export interface SDKError {
  code: string;
  message: string;
  details?: any;
  recoverable: boolean;
}

export type LogLevel = "debug" | "info" | "warn" | "error";

export interface QueueItem {
  id: string;
  event: Event;
  timestamp: number;
  attempts: number;
  last_attempt?: number;
}

export interface QueueStats {
  total: number;
  queued: number;
  in_flight: number;
  failed: number;
}

export interface StorageProvider {
  get(key: string): string | null;
  set(key: string, value: string): void;
  remove(key: string): void;
  clear(): void;
}

export interface Plugin {
  name: string;
  version: string;

  initialize?(config: SDKConfig, sdk: any): void;
  reset?(): void;

  before_send?(event: Event): Event | null;
  after_send?(event: Event, success: boolean): void;

  before_pageview?(payload: PagePayload): PagePayload | null;
  after_pageview?(payload: PagePayload): void;

  before_track?(event: string, properties?: EventProperties): {
    event: string;
    properties?: EventProperties;
  } | null;
  after_track?(event: string, properties?: EventProperties): void;

  before_identify?(payload: IdentifyPayload): IdentifyPayload | null;
  after_identify?(payload: IdentifyPayload): void;

  on_feature_flag_evaluated?(
    flag_key: string,
    result: FeatureFlagEvaluation
  ): void;

  before_session_start?(): void;
  after_session_start?(): void;
}

export interface Context {
  page: {
    path: string;
    referrer: string;
    search: string;
    title: string;
    url: string;
  };
  user: {
    anonymous_id: string;
    user_id?: string;
    properties: UserProperties;
  };
  group: {
    group_id?: string;
    properties: EventProperties;
  };
  device: DeviceInfo;
  session: {
    session_id: string;
  };
}
