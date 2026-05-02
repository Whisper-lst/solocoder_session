import type {
  FeatureFlag,
  FeatureFlagEvaluation,
  TargetingRule,
  Condition,
  Variation,
  SDKConfig,
  UserProperties,
} from "../types";
import * as logger from "../utils/logger";

interface FlagsCache {
  flags: FeatureFlag[];
  fetchedAt: number;
  userProperties: UserProperties;
}

export class FeatureFlagClient {
  private config: SDKConfig;
  private apiHost: string;
  private apiPath: string;
  private apiKey: string;

  private flagsCache: FlagsCache | null = null;
  private pollingIntervalId: number | null = null;
  private userProperties: UserProperties = {};
  private bootstrapFlags: Record<string, string> = {};
  private currentProjectId?: string;

  constructor(config: SDKConfig) {
    this.config = config;
    this.apiHost = config.api_host || "https://api.productmanager.com";
    this.apiPath = config.api_path || "/api/v1";
    this.apiKey = config.api_key;

    if (config.feature_flags?.bootstrap_flags) {
      this.bootstrapFlags = config.feature_flags.bootstrap_flags;
    }
  }

  async initialize(projectId?: string): Promise<void> {
    this.currentProjectId = projectId;

    if (!this.config.feature_flags?.enabled) {
      logger.debug("Feature flags disabled");
      return;
    }

    await this.fetchFlags();

    if (this.config.feature_flags.polling_interval) {
      this.startPolling(this.config.feature_flags.polling_interval);
    }
  }

  setUserProperties(properties: UserProperties): void {
    this.userProperties = { ...this.userProperties, ...properties };
  }

  getUserProperties(): UserProperties {
    return { ...this.userProperties };
  }

  evaluate(
    flagKey: string,
    defaultResult?: FeatureFlagEvaluation
  ): FeatureFlagEvaluation {
    const defaultEval = defaultResult || {
      flag_key: flagKey,
      value: false,
      is_enabled: false,
      reason: "DEFAULT",
    };

    if (!this.config.feature_flags?.enabled) {
      return defaultEval;
    }

    if (this.bootstrapFlags[flagKey] !== undefined) {
      return {
        flag_key: flagKey,
        value: this.parseValue(
          this.bootstrapFlags[flagKey],
          "string"
        ),
        is_enabled: true,
        reason: "BOOTSTRAP",
      };
    }

    if (!this.flagsCache) {
      return defaultEval;
    }

    const flag = this.flagsCache.flags.find((f) => f.key === flagKey);
    if (!flag) {
      return {
        ...defaultEval,
        reason: "FLAG_NOT_FOUND",
      };
    }

    return this.evaluateFlag(flag);
  }

  getBoolean(flagKey: string, defaultValue: boolean = false): boolean {
    const result = this.evaluate(flagKey, {
      flag_key: flagKey,
      value: defaultValue,
      is_enabled: defaultValue,
      reason: "DEFAULT",
    });

    return Boolean(result.value);
  }

  getString(flagKey: string, defaultValue: string = ""): string {
    const result = this.evaluate(flagKey, {
      flag_key: flagKey,
      value: defaultValue,
      is_enabled: defaultValue !== "",
      reason: "DEFAULT",
    });

    return String(result.value);
  }

  getNumber(flagKey: string, defaultValue: number = 0): number {
    const result = this.evaluate(flagKey, {
      flag_key: flagKey,
      value: defaultValue,
      is_enabled: defaultValue !== 0,
      reason: "DEFAULT",
    });

    return Number(result.value);
  }

  getJSON<T = any>(flagKey: string, defaultValue: T): T {
    const result = this.evaluate(flagKey, {
      flag_key: flagKey,
      value: defaultValue,
      is_enabled: true,
      reason: "DEFAULT",
    });

    if (typeof result.value === "string") {
      try {
        return JSON.parse(result.value) as T;
      } catch {
        return defaultValue;
      }
    }

    return result.value as T;
  }

  async fetchFlags(): Promise<FeatureFlag[]> {
    if (!this.currentProjectId) {
      logger.warn("No project ID set, cannot fetch feature flags");
      return [];
    }

    try {
      const url = `${this.apiHost}${this.apiPath}/feature-flags/flags?project_id=${this.currentProjectId}`;

      const response = await fetch(url, {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
          "X-API-Key": this.apiKey,
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();
      const flags = (data.data || []) as FeatureFlag[];

      this.flagsCache = {
        flags,
        fetchedAt: Date.now(),
        userProperties: { ...this.userProperties },
      };

      logger.debug(`Fetched ${flags.length} feature flags`);
      return flags;
    } catch (error) {
      logger.error("Failed to fetch feature flags:", error);
      return [];
    }
  }

  startPolling(interval: number = 60000): void {
    if (this.pollingIntervalId) {
      this.stopPolling();
    }

    this.pollingIntervalId = window.setInterval(() => {
      this.fetchFlags();
    }, interval);

    logger.debug(`Started feature flag polling (${interval}ms)`);
  }

  stopPolling(): void {
    if (this.pollingIntervalId) {
      window.clearInterval(this.pollingIntervalId);
      this.pollingIntervalId = null;
      logger.debug("Stopped feature flag polling");
    }
  }

  async refresh(): Promise<void> {
    await this.fetchFlags();
  }

  clearCache(): void {
    this.flagsCache = null;
  }

  getAllFlags(): Record<string, FeatureFlagEvaluation> {
    if (!this.flagsCache) {
      return {};
    }

    const results: Record<string, FeatureFlagEvaluation> = {};

    for (const flag of this.flagsCache.flags) {
      results[flag.key] = this.evaluateFlag(flag);
    }

    return results;
  }

  private evaluateFlag(flag: FeatureFlag): FeatureFlagEvaluation {
    if (!flag.is_enabled) {
      return {
        flag_key: flag.key,
        value: this.parseValue(flag.default_value, flag.flag_type),
        is_enabled: false,
        reason: "FLAG_DISABLED",
      };
    }

    const userId = this.userProperties.id || this.userProperties.user_id;

    if (
      flag.targeting_rules &&
      flag.targeting_rules.length > 0
    ) {
      for (const rule of flag.targeting_rules) {
        if (this.evaluateRule(rule, this.userProperties)) {
          if (
            rule.rollout_percentage !== undefined &&
            userId
          ) {
            const bucket = this.calculateBucket(
              String(userId),
              flag.key,
              rule.id
            );
            if (bucket > rule.rollout_percentage) {
              continue;
            }
          }

          if (
            flag.variations &&
            flag.variations.length > 0
          ) {
            const variation = this.selectVariation(
              flag.variations,
              String(userId || "anonymous")
            );

            return {
              flag_key: flag.key,
              value: this.parseValue(variation.value, flag.flag_type),
              is_enabled: true,
              reason: "RULE_MATCH",
              variant_id: variation.id,
              variant_name: variation.name,
            };
          }

          return {
            flag_key: flag.key,
            value: this.parseValue(rule.value, flag.flag_type),
            is_enabled: true,
            reason: "RULE_MATCH",
          };
        }
      }
    }

    if (userId && flag.rollout_percentage < 100) {
      const bucket = this.calculateBucket(
        String(userId),
        flag.key,
        "default"
      );

      if (bucket > flag.rollout_percentage) {
        return {
          flag_key: flag.key,
          value: this.parseValue(flag.default_value, flag.flag_type),
          is_enabled: false,
          reason: "ROLLOUT_PERCENTAGE",
        };
      }
    }

    if (
      flag.variations &&
      flag.variations.length > 0
    ) {
      const variation = this.selectVariation(
        flag.variations,
        String(userId || "anonymous")
      );

      return {
        flag_key: flag.key,
        value: this.parseValue(variation.value, flag.flag_type),
        is_enabled: true,
        reason: "DEFAULT_VARIANT",
        variant_id: variation.id,
        variant_name: variation.name,
      };
    }

    return {
      flag_key: flag.key,
      value: this.parseValue(flag.default_value, flag.flag_type),
      is_enabled: true,
      reason: "DEFAULT",
    };
  }

  private evaluateRule(
    rule: TargetingRule,
    userProperties: UserProperties
  ): boolean {
    const conditions = rule.conditions || [];

    if (conditions.length === 0) {
      return true;
    }

    const results = conditions.map((condition) =>
      this.evaluateCondition(condition, userProperties)
    );

    if (rule.operator === "and") {
      return results.every((r) => r);
    } else {
      return results.some((r) => r);
    }
  }

  private evaluateCondition(
    condition: Condition,
    userProperties: UserProperties
  ): boolean {
    const userValue = userProperties[condition.attribute];
    const conditionValue = condition.value;

    switch (condition.operator) {
      case "equals":
        return userValue === conditionValue;

      case "not_equals":
        return userValue !== conditionValue;

      case "contains":
        if (typeof userValue !== "string") return false;
        return userValue.includes(String(conditionValue));

      case "not_contains":
        if (typeof userValue !== "string") return true;
        return !userValue.includes(String(conditionValue));

      case "greater_than":
        return Number(userValue) > Number(conditionValue);

      case "less_than":
        return Number(userValue) < Number(conditionValue);

      case "greater_than_or_equal":
        return Number(userValue) >= Number(conditionValue);

      case "less_than_or_equal":
        return Number(userValue) <= Number(conditionValue);

      case "starts_with":
        if (typeof userValue !== "string") return false;
        return userValue.startsWith(String(conditionValue));

      case "ends_with":
        if (typeof userValue !== "string") return false;
        return userValue.endsWith(String(conditionValue));

      case "in":
        if (!Array.isArray(conditionValue)) return false;
        return conditionValue.includes(userValue);

      case "not_in":
        if (!Array.isArray(conditionValue)) return true;
        return !conditionValue.includes(userValue);

      case "exists":
        return userValue !== undefined && userValue !== null;

      case "not_exists":
        return userValue === undefined || userValue === null;

      default:
        return false;
    }
  }

  private calculateBucket(
    identifier: string,
    flagKey: string,
    salt: string
  ): number {
    const hash = this.hash(`${flagKey}.${salt}.${identifier}`);
    return (hash % 10000) / 100;
  }

  private hash(str: string): number {
    let hash = 5381;
    for (let i = 0; i < str.length; i++) {
      hash = (hash << 5) + hash + str.charCodeAt(i);
    }
    return Math.abs(hash);
  }

  private selectVariation(
    variations: Variation[],
    identifier: string
  ): Variation {
    const totalWeight = variations.reduce(
      (sum, v) => sum + v.weight,
      0
    );

    if (totalWeight === 0) {
      return variations[0];
    }

    const hash = this.hash(identifier) % totalWeight;
    let cumulative = 0;

    for (const variation of variations) {
      cumulative += variation.weight;
      if (hash < cumulative) {
        return variation;
      }
    }

    return variations[variations.length - 1];
  }

  private parseValue(value: string, type: string): any {
    switch (type) {
      case "boolean":
        return value === "true";

      case "number":
        return Number(value) || 0;

      case "json":
        try {
          return JSON.parse(value);
        } catch {
          return value;
        }

      case "string":
      default:
        return value;
    }
  }
}
