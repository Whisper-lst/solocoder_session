import type { Context, DeviceInfo, SDKConfig, UserProperties, EventProperties } from "../types";
import { getBestStorage } from "../utils/storage";
import { generateUUID, isValidUUID } from "../utils/uuid";
import * as logger from "../utils/logger";

const ANONYMOUS_ID_KEY = "anonymous_id";
const USER_ID_KEY = "user_id";
const USER_PROPERTIES_KEY = "user_properties";
const GROUP_ID_KEY = "group_id";
const GROUP_PROPERTIES_KEY = "group_properties";
const SESSION_ID_KEY = "session_id";
const SESSION_START_KEY = "session_start";

const SESSION_TIMEOUT = 30 * 60 * 1000;

export class ContextManager {
  private storage = getBestStorage();
  private config: SDKConfig;

  private anonymousId: string;
  private userId?: string;
  private groupId?: string;
  private sessionId: string;
  private sessionStart: number;

  private userProperties: UserProperties = {};
  private groupProperties: EventProperties = {};

  constructor(config: SDKConfig) {
    this.config = config;
    this.anonymousId = this.loadOrGenerateAnonymousId();
    this.userId = this.loadUserId();
    this.groupId = this.loadGroupId();
    this.userProperties = this.loadUserProperties();
    this.groupProperties = this.loadGroupProperties();

    const { sessionId, sessionStart } = this.loadOrCreateSession();
    this.sessionId = sessionId;
    this.sessionStart = sessionStart;
  }

  getContext(): Context {
    return {
      page: this.getPageContext(),
      user: {
        anonymous_id: this.anonymousId,
        user_id: this.userId,
        properties: { ...this.userProperties },
      },
      group: {
        group_id: this.groupId,
        properties: { ...this.groupProperties },
      },
      device: this.getDeviceInfo(),
      session: {
        session_id: this.sessionId,
      },
    };
  }

  identify(userId: string, properties?: UserProperties): void {
    this.userId = userId;
    this.saveUserId(userId);

    if (properties) {
      this.userProperties = { ...this.userProperties, ...properties };
      this.saveUserProperties(this.userProperties);
    }

    logger.debug(`Identified user: ${userId}`);
  }

  alias(previousId: string, newId?: string): void {
    const targetId = newId || this.userId || this.anonymousId;
    logger.debug(`Alias: ${previousId} -> ${targetId}`);
  }

  group(groupId: string, properties?: EventProperties): void {
    this.groupId = groupId;
    this.saveGroupId(groupId);

    if (properties) {
      this.groupProperties = { ...this.groupProperties, ...properties };
      this.saveGroupProperties(this.groupProperties);
    }

    logger.debug(`Group: ${groupId}`);
  }

  reset(): void {
    this.userId = undefined;
    this.groupId = undefined;
    this.userProperties = {};
    this.groupProperties = {};

    this.storage.remove(USER_ID_KEY);
    this.storage.remove(GROUP_ID_KEY);
    this.storage.remove(USER_PROPERTIES_KEY);
    this.storage.remove(GROUP_PROPERTIES_KEY);

    this.anonymousId = generateUUID();
    this.saveAnonymousId(this.anonymousId);

    const { sessionId, sessionStart } = this.createNewSession();
    this.sessionId = sessionId;
    this.sessionStart = sessionStart;

    logger.debug("Context reset");
  }

  getAnonymousId(): string {
    return this.anonymousId;
  }

  getUserId(): string | undefined {
    return this.userId;
  }

  getGroupId(): string | undefined {
    return this.groupId;
  }

  getSessionId(): string {
    return this.sessionId;
  }

  getUserProperties(): UserProperties {
    return { ...this.userProperties };
  }

  getGroupProperties(): EventProperties {
    return { ...this.groupProperties };
  }

  setUserProperties(properties: UserProperties): void {
    this.userProperties = { ...this.userProperties, ...properties };
    this.saveUserProperties(this.userProperties);
  }

  setGroupProperties(properties: EventProperties): void {
    this.groupProperties = { ...this.groupProperties, ...properties };
    this.saveGroupProperties(this.groupProperties);
  }

  checkSession(): { isNew: boolean } {
    const now = Date.now();
    const sessionTimeout = this.config.cookie_expiration
      ? Math.min(this.config.cookie_expiration, SESSION_TIMEOUT)
      : SESSION_TIMEOUT;

    if (now - this.sessionStart > sessionTimeout) {
      const { sessionId, sessionStart } = this.createNewSession();
      this.sessionId = sessionId;
      this.sessionStart = sessionStart;
      return { isNew: true };
    }

    this.sessionStart = now;
    this.saveSession(this.sessionId, this.sessionStart);

    return { isNew: false };
  }

  private getPageContext(): Context["page"] {
    const window = typeof self !== "undefined" ? self : undefined;
    const location = window?.location;
    const document = window?.document;

    return {
      path: location?.pathname ?? "",
      referrer: document?.referrer ?? "",
      search: location?.search ?? "",
      title: document?.title ?? "",
      url: location?.href ?? "",
    };
  }

  private getDeviceInfo(): DeviceInfo {
    const window = typeof self !== "undefined" ? self : undefined;
    const navigator = window?.navigator;
    const screen = window?.screen;

    const userAgent = navigator?.userAgent ?? "";
    const { browser, browserVersion } = this.parseBrowser(userAgent);
    const { os, osVersion } = this.parseOS(userAgent);

    return {
      user_agent: userAgent,
      screen_width: screen?.width ?? 0,
      screen_height: screen?.height ?? 0,
      viewport_width: window?.innerWidth ?? 0,
      viewport_height: window?.innerHeight ?? 0,
      device_type: this.getDeviceType(userAgent),
      browser,
      browser_version: browserVersion,
      os,
      os_version: osVersion,
      language: navigator?.language ?? "",
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    };
  }

  private parseBrowser(userAgent: string): { browser: string; browserVersion: string } {
    if (userAgent.includes("Firefox/")) {
      const match = userAgent.match(/Firefox\/(\d+\.?\d*)/);
      return { browser: "Firefox", browserVersion: match?.[1] ?? "" };
    }
    if (userAgent.includes("Edg/")) {
      const match = userAgent.match(/Edg\/(\d+\.?\d*)/);
      return { browser: "Edge", browserVersion: match?.[1] ?? "" };
    }
    if (userAgent.includes("Chrome/")) {
      const match = userAgent.match(/Chrome\/(\d+\.?\d*)/);
      return { browser: "Chrome", browserVersion: match?.[1] ?? "" };
    }
    if (userAgent.includes("Safari/") && !userAgent.includes("Chrome")) {
      const match = userAgent.match(/Version\/(\d+\.?\d*)/);
      return { browser: "Safari", browserVersion: match?.[1] ?? "" };
    }

    return { browser: "Unknown", browserVersion: "" };
  }

  private parseOS(userAgent: string): { os: string; osVersion: string } {
    if (userAgent.includes("Windows NT")) {
      const match = userAgent.match(/Windows NT (\d+\.?\d*)/);
      return { os: "Windows", osVersion: match?.[1] ?? "" };
    }
    if (userAgent.includes("Mac OS X")) {
      const match = userAgent.match(/Mac OS X (\d+[_.]\d+[_.]?\d*)/);
      return {
        os: "macOS",
        osVersion: match?.[1]?.replace(/_/g, ".") ?? "",
      };
    }
    if (userAgent.includes("Linux")) {
      return { os: "Linux", osVersion: "" };
    }
    if (userAgent.includes("Android")) {
      const match = userAgent.match(/Android (\d+\.?\d*)/);
      return { os: "Android", osVersion: match?.[1] ?? "" };
    }
    if (userAgent.includes("iPhone OS") || userAgent.includes("iPad;")) {
      const match = userAgent.match(/OS (\d+[_.]\d+[_.]?\d*)/);
      return {
        os: "iOS",
        osVersion: match?.[1]?.replace(/_/g, ".") ?? "",
      };
    }

    return { os: "Unknown", osVersion: "" };
  }

  private getDeviceType(userAgent: string): "desktop" | "mobile" | "tablet" {
    if (/iPad|Android(?!.*Mobile)/i.test(userAgent)) {
      return "tablet";
    }
    if (
      /Mobile|Android|iPhone|iPod|BlackBerry|IEMobile|Opera Mini/i.test(
        userAgent
      )
    ) {
      return "mobile";
    }
    return "desktop";
  }

  private loadOrGenerateAnonymousId(): string {
    const stored = this.storage.get(ANONYMOUS_ID_KEY);
    if (stored && isValidUUID(stored)) {
      return stored;
    }

    const newId = generateUUID();
    this.saveAnonymousId(newId);
    return newId;
  }

  private saveAnonymousId(id: string): void {
    this.storage.set(ANONYMOUS_ID_KEY, id);
  }

  private loadUserId(): string | undefined {
    return this.storage.get(USER_ID_KEY) ?? undefined;
  }

  private saveUserId(id: string): void {
    this.storage.set(USER_ID_KEY, id);
  }

  private loadGroupId(): string | undefined {
    return this.storage.get(GROUP_ID_KEY) ?? undefined;
  }

  private saveGroupId(id: string): void {
    this.storage.set(GROUP_ID_KEY, id);
  }

  private loadUserProperties(): UserProperties {
    const stored = this.storage.get(USER_PROPERTIES_KEY);
    if (stored) {
      try {
        return JSON.parse(stored);
      } catch {
        return {};
      }
    }
    return {};
  }

  private saveUserProperties(properties: UserProperties): void {
    this.storage.set(USER_PROPERTIES_KEY, JSON.stringify(properties));
  }

  private loadGroupProperties(): EventProperties {
    const stored = this.storage.get(GROUP_PROPERTIES_KEY);
    if (stored) {
      try {
        return JSON.parse(stored);
      } catch {
        return {};
      }
    }
    return {};
  }

  private saveGroupProperties(properties: EventProperties): void {
    this.storage.set(GROUP_PROPERTIES_KEY, JSON.stringify(properties));
  }

  private loadOrCreateSession(): { sessionId: string; sessionStart: number } {
    const sessionId = this.storage.get(SESSION_ID_KEY);
    const sessionStartStr = this.storage.get(SESSION_START_KEY);

    if (sessionId && sessionStartStr) {
      const sessionStart = parseInt(sessionStartStr, 10);
      const sessionTimeout = this.config.cookie_expiration
        ? Math.min(this.config.cookie_expiration, SESSION_TIMEOUT)
        : SESSION_TIMEOUT;

      if (Date.now() - sessionStart < sessionTimeout) {
        return { sessionId, sessionStart };
      }
    }

    return this.createNewSession();
  }

  private createNewSession(): { sessionId: string; sessionStart: number } {
    const sessionId = generateUUID();
    const sessionStart = Date.now();
    this.saveSession(sessionId, sessionStart);
    return { sessionId, sessionStart };
  }

  private saveSession(sessionId: string, sessionStart: number): void {
    this.storage.set(SESSION_ID_KEY, sessionId);
    this.storage.set(SESSION_START_KEY, String(sessionStart));
  }
}
