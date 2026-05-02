import type { SDKConfig } from "../types";

export const DEFAULT_CONFIG: SDKConfig = {
  api_key: "",
  api_host: "https://api.productmanager.com",
  api_path: "/api/v1",

  flush_interval: 10000,
  flush_at: 20,
  max_retries: 3,
  retry_delay: 1000,

  disable_automatic_pageview: false,
  disable_automatic_clicks: false,
  disable_automatic_forms: false,
  disable_automatic_scroll: false,

  session_recording: {
    enabled: true,
    sample_rate: 1.0,
    capture_inputs: false,
    capture_console: true,
    capture_network: true,
    capture_errors: true,
    mask_inputs: true,
    mask_text: false,
    mask_all_text: false,
    max_session_duration: 30 * 60 * 1000,
  },

  feature_flags: {
    enabled: true,
    polling_interval: 60000,
  },

  anonymize_ip: false,
  respect_dnt: false,
  opt_out: false,

  cookie_expiration: 365 * 24 * 60 * 60 * 1000,

  debug: false,
  test_mode: false,
};

export const mergeConfig = (
  userConfig: Partial<SDKConfig>
): SDKConfig => {
  const merged: SDKConfig = {
    ...DEFAULT_CONFIG,
    ...userConfig,
    session_recording: {
      ...DEFAULT_CONFIG.session_recording!,
      ...userConfig.session_recording,
    },
    feature_flags: {
      ...DEFAULT_CONFIG.feature_flags!,
      ...userConfig.feature_flags,
    },
  };

  return merged;
};

export const validateConfig = (config: SDKConfig): string[] => {
  const errors: string[] = [];

  if (!config.api_key || config.api_key.trim().length === 0) {
    errors.push("api_key is required");
  }

  if (!config.api_key.startsWith("pm_")) {
    errors.push("api_key should start with 'pm_'");
  }

  if (config.flush_interval && config.flush_interval < 1000) {
    errors.push("flush_interval should be at least 1000ms");
  }

  if (config.flush_at && config.flush_at < 1) {
    errors.push("flush_at should be at least 1");
  }

  if (
    config.session_recording?.sample_rate !== undefined &&
    (config.session_recording.sample_rate < 0 ||
      config.session_recording.sample_rate > 1)
  ) {
    errors.push("session_recording.sample_rate should be between 0 and 1");
  }

  return errors;
};
