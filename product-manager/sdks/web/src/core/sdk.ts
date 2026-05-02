import type {
  SDKConfig,
  Event,
  EventType,
  EventProperties,
  UserProperties,
  IdentifyPayload,
  GroupPayload,
  PagePayload,
  TrackPayload,
  AliasPayload,
  FeatureFlagEvaluation,
  Plugin,
  Context,
} from "../types";
import { mergeConfig, validateConfig } from "../config/defaults";
import { EventQueue } from "./queue";
import { Transport, createTransportFromConfig } from "./transport";
import { ContextManager } from "./context";
import { EventCollector } from "./collector";
import { FeatureFlagClient } from "./feature_flags";
import * as logger from "../utils/logger";

let instance: ProductManagerSDK | null = null;

export class ProductManagerSDK {
  private config: SDKConfig;
  private initialized: boolean = false;
  private plugins: Plugin[] = [];

  private queue: EventQueue;
  private transport: Transport;
  private contextManager: ContextManager;
  private collector?: EventCollector;
  private featureFlagClient: FeatureFlagClient;

  private flushTimer?: number;
  private isFlushing: boolean = false;

  private constructor(config: SDKConfig) {
    this.config = config;

    this.queue = new EventQueue();
    this.transport = createTransportFromConfig(config);
    this.contextManager = new ContextManager(config);
    this.featureFlagClient = new FeatureFlagClient(config);

    if (config.debug) {
      logger.setLogLevel("debug");
    }
  }

  static getInstance(config?: Partial<SDKConfig>): ProductManagerSDK {
    if (!instance && config) {
      const mergedConfig = mergeConfig(config);
      const errors = validateConfig(mergedConfig);

      if (errors.length > 0) {
        logger.warn("Config validation warnings:", errors);
      }

      instance = new ProductManagerSDK(mergedConfig);
    }

    if (!instance) {
      throw new Error(
        "ProductManager SDK not initialized. Call init() first with your API key."
      );
    }

    return instance;
  }

  static resetInstance(): void {
    instance = null;
  }

  async initialize(projectId?: string): Promise<void> {
    if (this.initialized) {
      logger.debug("SDK already initialized");
      return;
    }

    if (this.config.respect_dnt && this.checkDoNotTrack()) {
      logger.info("Do Not Track is enabled, SDK will not collect data");
      this.config.opt_out = true;
    }

    if (this.config.opt_out) {
      logger.info("Opt-out is enabled, SDK will not collect data");
      this.initialized = true;
      return;
    }

    for (const plugin of this.plugins) {
      if (plugin.initialize) {
        plugin.initialize(this.config, this);
      }
    }

    this.collector = new EventCollector(this.config, (event) => {
      this.enqueueEvent(event);
    });
    this.collector.start();

    this.startFlushTimer();

    window.addEventListener("beforeunload", () => {
      this.flushSync();
    });

    await this.featureFlagClient.initialize(projectId);

    this.initialized = true;
    logger.info("ProductManager SDK initialized");
  }

  identify(userId: string, properties?: UserProperties): void {
    if (this.config.opt_out) return;

    this.contextManager.identify(userId, properties);
    this.enqueueEvent({
      event_name: "identify",
      event_type: "identify",
      properties: properties,
      timestamp: new Date().toISOString(),
      url: window.location.href,
      referrer: document.referrer,
    });

    for (const plugin of this.plugins) {
      if (plugin.after_identify) {
        plugin.after_identify({ user_id: userId, properties });
      }
    }
  }

  alias(previousId: string, newId?: string): void {
    if (this.config.opt_out) return;

    this.contextManager.alias(previousId, newId);
    this.enqueueEvent({
      event_name: "alias",
      event_type: "alias",
      properties: {
        previous_id: previousId,
        new_id: newId,
      },
      timestamp: new Date().toISOString(),
      url: window.location.href,
      referrer: document.referrer,
    });
  }

  group(groupId: string, properties?: EventProperties): void {
    if (this.config.opt_out) return;

    this.contextManager.group(groupId, properties);
    this.enqueueEvent({
      event_name: "group",
      event_type: "group",
      properties,
      timestamp: new Date().toISOString(),
      url: window.location.href,
      referrer: document.referrer,
    });

    for (const plugin of this.plugins) {
      if (plugin.after_identify) {
        plugin.after_identify({ group_id: groupId, properties });
      }
    }
  }

  page(properties?: PagePayload): void {
    if (this.config.opt_out) return;

    const payload: PagePayload = {
      title: document.title,
      url: window.location.href,
      path: window.location.pathname,
      search: window.location.search,
      referrer: document.referrer,
      ...properties,
    };

    for (const plugin of this.plugins) {
      if (plugin.before_pageview) {
        const result = plugin.before_pageview(payload);
        if (result === null) {
          logger.debug("Pageview cancelled by plugin");
          return;
        }
        Object.assign(payload, result);
      }
    }

    const { session } = this.contextManager.checkSession();

    this.enqueueEvent({
      event_name: "pageview",
      event_type: "pageview",
      properties: {
        ...payload,
        session_id: session.session_id,
      },
      timestamp: new Date().toISOString(),
      url: payload.url,
      referrer: payload.referrer,
    });

    for (const plugin of this.plugins) {
      if (plugin.after_pageview) {
        plugin.after_pageview(payload);
      }
    }
  }

  track(
    eventName: string,
    properties?: EventProperties,
    timestamp?: string
  ): void {
    if (this.config.opt_out) return;

    let finalEventName = eventName;
    let finalProperties = properties;

    for (const plugin of this.plugins) {
      if (plugin.before_track) {
        const result = plugin.before_track(eventName, properties);
        if (result === null) {
          logger.debug(`Track cancelled by plugin: ${eventName}`);
          return;
        }
        finalEventName = result.event;
        finalProperties = result.properties;
      }
    }

    this.enqueueEvent({
      event_name: finalEventName,
      event_type: this.determineEventType(finalEventName),
      properties: finalProperties,
      timestamp: timestamp || new Date().toISOString(),
      url: window.location.href,
      referrer: document.referrer,
    });

    for (const plugin of this.plugins) {
      if (plugin.after_track) {
        plugin.after_track(finalEventName, finalProperties);
      }
    }
  }

  reset(): void {
    this.contextManager.reset();

    for (const plugin of this.plugins) {
      if (plugin.reset) {
        plugin.reset();
      }
    }

    logger.info("SDK context reset");
  }

  flush(): Promise<void> {
    if (this.isFlushing) {
      logger.debug("Flush already in progress");
      return Promise.resolve();
    }

    return this.doFlush();
  }

  async flushSync(): Promise<void> {
    const batch = this.queue.getBatch(this.config.flush_at || 20);
    if (batch.length === 0) return;

    const events = batch.map((item) => item.event);

    try {
      const url = `${this.config.api_host}${this.config.api_path}/product-analytics/events/batch`;

      const blob = new Blob(
        [
          JSON.stringify({
            events,
            sent_at: new Date().toISOString(),
          }),
        ],
        { type: "application/json" }
      );

      if (navigator.sendBeacon) {
        const success = navigator.sendBeacon(url, blob);
        if (success) {
          this.queue.markAsSent(batch.map((item) => item.id));
        }
      }
    } catch (e) {
      logger.error("Sync flush failed:", e);
    }
  }

  addPlugin(plugin: Plugin): void {
    this.plugins.push(plugin);
    logger.debug(`Added plugin: ${plugin.name} v${plugin.version}`);
  }

  removePlugin(pluginName: string): void {
    const index = this.plugins.findIndex((p) => p.name === pluginName);
    if (index > -1) {
      this.plugins.splice(index, 1);
      logger.debug(`Removed plugin: ${pluginName}`);
    }
  }

  getFlag(flagKey: string, defaultResult?: FeatureFlagEvaluation): FeatureFlagEvaluation {
    return this.featureFlagClient.evaluate(flagKey, defaultResult);
  }

  getBooleanFlag(flagKey: string, defaultValue: boolean = false): boolean {
    return this.featureFlagClient.getBoolean(flagKey, defaultValue);
  }

  getStringFlag(flagKey: string, defaultValue: string = ""): string {
    return this.featureFlagClient.getStringFlag(flagKey, defaultValue);
  }

  getNumberFlag(flagKey: string, defaultValue: number = 0): number {
    return this.featureFlagClient.getNumberFlag(flagKey, defaultValue);
  }

  getJSONFlag<T = any>(flagKey: string, defaultValue: T): T {
    return this.featureFlagClient.getJSON(flagKey, defaultValue);
  }

  getAllFlags(): Record<string, FeatureFlagEvaluation> {
    return this.featureFlagClient.getAllFlags();
  }

  getContext(): Context {
    return this.contextManager.getContext();
  }

  getAnonymousId(): string {
    return this.contextManager.getAnonymousId();
  }

  getUserId(): string | undefined {
    return this.contextManager.getUserId();
  }

  getSessionId(): string {
    return this.contextManager.getSessionId();
  }

  setOptOut(optOut: boolean): void {
    this.config.opt_out = optOut;
    if (optOut) {
      logger.info("Opt-out enabled");
    } else {
      logger.info("Opt-out disabled");
    }
  }

  isOptedOut(): boolean {
    return this.config.opt_out || false;
  }

  shutdown(): void {
    if (this.flushTimer) {
      window.clearInterval(this.flushTimer);
      this.flushTimer = undefined;
    }

    this.collector?.stop();
    this.featureFlagClient.stopPolling();

    this.flush();

    this.initialized = false;
    logger.info("SDK shutdown complete");
  }

  private determineEventType(eventName: string): EventType {
    const lowercase = eventName.toLowerCase();

    const mappings: [string, EventType][] = [
      ["pageview", "pageview"],
      ["click", "click"],
      ["scroll", "scroll"],
      ["form_submit", "form_submit"],
      ["submit", "form_submit"],
      ["search", "search"],
      ["view_item", "view_item"],
      ["add_to_cart", "add_to_cart"],
      ["remove_from_cart", "remove_from_cart"],
      ["begin_checkout", "begin_checkout"],
      ["checkout", "begin_checkout"],
      ["purchase", "purchase"],
      ["order", "purchase"],
      ["share", "share"],
      ["sign_up", "sign_up"],
      ["signup", "sign_up"],
      ["register", "sign_up"],
      ["login", "login"],
      ["logout", "logout"],
    ];

    for (const [key, type] of mappings) {
      if (lowercase.includes(key)) {
        return type;
      }
    }

    return "custom";
  }

  private enqueueEvent(event: Event): void {
    const context = this.contextManager.getContext();

    const eventWithContext = {
      ...event,
      user_properties: {
        ...context.user.properties,
        anonymous_id: context.user.anonymous_id,
        ...(context.user.user_id && { user_id: context.user.user_id }),
      },
      properties: {
        ...event.properties,
        session_id: context.session.session_id,
        device_type: context.device.device_type,
        browser: context.device.browser,
        os: context.device.os,
        screen_width: context.device.screen_width,
        screen_height: context.device.screen_height,
        viewport_width: context.device.viewport_width,
        viewport_height: context.device.viewport_height,
        language: context.device.language,
        timezone: context.device.timezone,
        ...(context.group.group_id && {
          group_id: context.group.group_id,
          ...context.group.properties,
        }),
      },
    };

    for (const plugin of this.plugins) {
      if (plugin.before_send) {
        const result = plugin.before_send(eventWithContext);
        if (result === null) {
          logger.debug("Event cancelled by plugin");
          return;
        }
        Object.assign(eventWithContext, result);
      }
    }

    this.queue.enqueue(eventWithContext);

    if (this.queue.size() >= (this.config.flush_at || 20)) {
      this.flush();
    }
  }

  private async doFlush(): Promise<void> {
    this.isFlushing = true;

    const batch = this.queue.getBatch(this.config.flush_at || 20);
    if (batch.length === 0) {
      this.isFlushing = false;
      return;
    }

    logger.debug(`Flushing ${batch.length} events`);

    try {
      const events = batch.map((item) => item.event);
      const result = await this.transport.sendBatch(events);

      if (result.success) {
        this.queue.markAsSent(batch.map((item) => item.id));

        for (const item of batch) {
          for (const plugin of this.plugins) {
            if (plugin.after_send) {
              plugin.after_send(item.event, true);
            }
          }
        }

        logger.debug(`Successfully sent ${batch.length} events`);
      } else {
        throw new Error(result.message || "Unknown error");
      }
    } catch (error) {
      logger.error("Flush failed:", error);

      this.queue.markAsFailed(
        batch.map((item) => item.id),
        true
      );

      for (const item of batch) {
        for (const plugin of this.plugins) {
          if (plugin.after_send) {
            plugin.after_send(item.event, false);
          }
        }
      }
    } finally {
      this.isFlushing = false;
    }
  }

  private startFlushTimer(): void {
    const interval = this.config.flush_interval || 10000;

    this.flushTimer = window.setInterval(() => {
      if (!this.queue.isEmpty() && !this.isFlushing) {
        this.flush();
      }
    }, interval);

    logger.debug(`Flush timer started (${interval}ms)`);
  }

  private checkDoNotTrack(): boolean {
    const navigator = window.navigator as any;
    const doNotTrack =
      navigator.doNotTrack === "1" ||
      navigator.msDoNotTrack === "1" ||
      window.doNotTrack === "1";

    return doNotTrack;
  }
}

export function init(config: Partial<SDKConfig>): ProductManagerSDK {
  ProductManagerSDK.resetInstance();
  const sdk = ProductManagerSDK.getInstance(config);
  return sdk;
}

export function getSDK(): ProductManagerSDK {
  return ProductManagerSDK.getInstance();
}

export default ProductManagerSDK;
