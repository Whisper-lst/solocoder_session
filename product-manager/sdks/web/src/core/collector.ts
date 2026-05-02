import type { Event, EventProperties, SDKConfig, EventType } from "../types";
import { generateUUID } from "../utils/uuid";
import * as logger from "../utils/logger";

type EventCallback = (event: Event) => void;

const CLICKABLE_SELECTORS =
  "a, button, [role='button'], input[type='button'], input[type='submit'], [onclick]";

const INTERESTING_ATTRIBUTES = [
  "id",
  "class",
  "href",
  "data-id",
  "data-action",
  "data-track-id",
  "data-track",
  "name",
  "value",
  "type",
];

export class EventCollector {
  private config: SDKConfig;
  private callback: EventCallback;
  private isListening: boolean = false;
  private lastScrollPercent: number = 0;
  private scrollTimer?: number;
  private listeners: Map<string, EventListener> = new Map();
  private unloadListener?: (e: BeforeUnloadEvent) => void;

  constructor(config: SDKConfig, callback: EventCallback) {
    this.config = config;
    this.callback = callback;
  }

  start(): void {
    if (this.isListening) {
      return;
    }

    this.isListening = true;
    logger.debug("Event collector started");

    if (!this.config.disable_automatic_pageview) {
      this.trackPageview();
      this.listenToPageViews();
    }

    if (!this.config.disable_automatic_clicks) {
      this.listenToClicks();
    }

    if (!this.config.disable_automatic_forms) {
      this.listenToForms();
    }

    if (!this.config.disable_automatic_scroll) {
      this.listenToScroll();
    }

    this.listenToVisibility();
    this.listenToUnload();
  }

  stop(): void {
    if (!this.isListening) {
      return;
    }

    this.isListening = false;
    logger.debug("Event collector stopped");

    this.listeners.forEach((listener, type) => {
      document.removeEventListener(type, listener);
      window.removeEventListener(type, listener);
    });
    this.listeners.clear();

    if (this.scrollTimer) {
      window.clearTimeout(this.scrollTimer);
      this.scrollTimer = undefined;
    }

    if (this.unloadListener) {
      window.removeEventListener("beforeunload", this.unloadListener);
      this.unloadListener = undefined;
    }
  }

  track(
    eventName: string,
    eventType: EventType,
    properties?: EventProperties
  ): void {
    const event = this.createEvent(eventName, eventType, properties);
    this.callback(event);
  }

  trackPageview(properties?: EventProperties): void {
    const mergedProperties = {
      title: document.title,
      url: window.location.href,
      path: window.location.pathname,
      search: window.location.search,
      referrer: document.referrer,
      ...properties,
    };

    this.track("pageview", "pageview", mergedProperties);
  }

  private createEvent(
    eventName: string,
    eventType: EventType,
    properties?: EventProperties
  ): Event {
    return {
      event_name: eventName,
      event_type: eventType,
      properties,
      timestamp: new Date().toISOString(),
      url: window.location.href,
      referrer: document.referrer,
    };
  }

  private listenToPageViews(): void {
    let lastPath = window.location.pathname;

    const handlePopState = () => {
      const currentPath = window.location.pathname;
      if (currentPath !== lastPath) {
        lastPath = currentPath;
        this.trackPageview();
      }
    };

    const originalPushState = history.pushState;
    history.pushState = function (
      state: any,
      title: string,
      url?: string | null
    ) {
      originalPushState.call(this, state, title, url);
      handlePopState();
    };

    const originalReplaceState = history.replaceState;
    history.replaceState = function (
      state: any,
      title: string,
      url?: string | null
    ) {
      originalReplaceState.call(this, state, title, url);
      handlePopState();
    };

    window.addEventListener("popstate", handlePopState);
    this.listeners.set("popstate", handlePopState);
  }

  private listenToClicks(): void {
    const handleClick = (e: Event) => {
      const target = e.target as HTMLElement;
      const clickableElement = target.closest(
        CLICKABLE_SELECTORS
      ) as HTMLElement | null;

      if (!clickableElement) {
        return;
      }

      const properties = this.getElementProperties(clickableElement);
      properties.text = this.getSafeText(clickableElement);
      properties.tag_name = clickableElement.tagName.toLowerCase();

      this.track("click", "click", properties);
    };

    document.addEventListener("click", handleClick, true);
    this.listeners.set("click", handleClick);
  }

  private listenToForms(): void {
    const handleSubmit = (e: Event) => {
      const form = e.target as HTMLFormElement;
      if (form.tagName !== "FORM") {
        return;
      }

      const properties = this.getElementProperties(form);

      const formData = new FormData(form);
      const fields: Record<string, string> = {};

      formData.forEach((value, key) => {
        if (typeof value === "string") {
          const input = form.querySelector(
            `[name="${key}"]`
          ) as HTMLInputElement | null;

          if (input) {
            const inputType = input.type?.toLowerCase();
            if (
              [
                "password",
                "creditcard",
                "ssn",
                "secret",
                "token",
                "api_key",
              ].includes(inputType) ||
              key.toLowerCase().includes("password") ||
              key.toLowerCase().includes("credit") ||
              key.toLowerCase().includes("card")
            ) {
              fields[key] = "[REDACTED]";
            } else {
              fields[key] = value;
            }
          } else {
            fields[key] = value;
          }
        }
      });

      properties.fields = fields;
      properties.form_id = form.id;
      properties.form_name = form.name;
      properties.form_action = form.action;
      properties.form_method = form.method;

      this.track("form_submit", "form_submit", properties);
    };

    document.addEventListener("submit", handleSubmit, true);
    this.listeners.set("submit", handleSubmit);
  }

  private listenToScroll(): void {
    const getScrollPercent = (): number => {
      const scrollHeight =
        document.documentElement.scrollHeight - window.innerHeight;
      if (scrollHeight <= 0) return 100;
      return Math.round(
        (window.pageYOffset / scrollHeight) * 100
      );
    };

    const handleScroll = () => {
      if (this.scrollTimer) {
        window.clearTimeout(this.scrollTimer);
      }

      this.scrollTimer = window.setTimeout(() => {
        const currentPercent = getScrollPercent();
        const thresholds = [25, 50, 75, 100];

        for (const threshold of thresholds) {
          if (
            currentPercent >= threshold &&
            this.lastScrollPercent < threshold
          ) {
            this.track("scroll_depth", "scroll", {
              depth_percent: threshold,
            });
          }
        }

        this.lastScrollPercent = currentPercent;
      }, 100);
    };

    window.addEventListener("scroll", handleScroll, { passive: true });
    this.listeners.set("scroll", handleScroll);
  }

  private listenToVisibility(): void {
    let lastState = document.visibilityState;

    const handleVisibility = () => {
      const currentState = document.visibilityState;

      if (currentState !== lastState) {
        if (currentState === "hidden") {
          this.track("page_hidden", "custom", {
            visibility_state: currentState,
          });
        } else if (currentState === "visible") {
          this.track("page_visible", "custom", {
            visibility_state: currentState,
            previous_visibility: lastState,
          });
        }

        lastState = currentState;
      }
    };

    document.addEventListener("visibilitychange", handleVisibility);
    this.listeners.set("visibilitychange", handleVisibility);
  }

  private listenToUnload(): void {
    this.unloadListener = (e: BeforeUnloadEvent) => {
      this.track("page_unload", "custom", {
        time_on_page: Math.floor(performance.now() / 1000),
      });
    };

    window.addEventListener("beforeunload", this.unloadListener);
  }

  private getElementProperties(element: HTMLElement): EventProperties {
    const properties: EventProperties = {};

    for (const attr of INTERESTING_ATTRIBUTES) {
      const value = element.getAttribute(attr);
      if (value !== null) {
        const propName = attr.replace("data-", "data_").replace("-", "_");
        properties[propName] = value;
      }
    }

    const selector = this.getSelector(element);
    if (selector) {
      properties.selector = selector;
    }

    return properties;
  }

  private getSelector(element: HTMLElement): string {
    const parts: string[] = [];
    let current: HTMLElement | null = element;

    while (current) {
      let selector = current.tagName.toLowerCase();

      if (current.id && !current.id.includes(" ")) {
        selector += `#${current.id}`;
      }

      if (current.getAttribute("data-track-id")) {
        selector += `[data-track-id="${current.getAttribute(
          "data-track-id"
        )}"]`;
      }

      parts.unshift(selector);

      if (current.id || current === document.body) {
        break;
      }

      current = current.parentElement;
    }

    return parts.join(" > ");
  }

  private getSafeText(element: HTMLElement): string {
    const config = this.config.session_recording;

    if (config?.mask_all_text) {
      return "[MASKED]";
    }

    if (config?.mask_text) {
      const input = element as HTMLInputElement;
      if (
        [
          "password",
          "email",
          "tel",
          "hidden",
          "creditcard",
          "ssn",
        ].includes(input.type?.toLowerCase()) ||
        element.getAttribute("type")?.toLowerCase() === "password" ||
        element.getAttribute("autocomplete") === "cc-csc" ||
        element.getAttribute("autocomplete") === "cc-number"
      ) {
        return "[MASKED]";
      }
    }

    let text = element.textContent?.trim() || "";

    if (text.length > 100) {
      text = text.substring(0, 100) + "...";
    }

    return text;
  }
}
