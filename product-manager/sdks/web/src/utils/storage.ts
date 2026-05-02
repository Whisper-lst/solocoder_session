import type { StorageProvider } from "../types";
import * as logger from "./logger";

const COOKIE_PREFIX = "pm_";
const LOCALSTORAGE_PREFIX = "pm_";

class CookieStorage implements StorageProvider {
  private prefix: string;
  private domain?: string;
  private expires: number;

  constructor(prefix: string = COOKIE_PREFIX, expires: number = 365 * 24 * 60 * 60 * 1000) {
    this.prefix = prefix;
    this.expires = expires;
  }

  get(key: string): string | null {
    try {
      const name = this.prefix + key + "=";
      const decodedCookie = decodeURIComponent(document.cookie);
      const cookieArray = decodedCookie.split(";");

      for (let i = 0; i < cookieArray.length; i++) {
        let cookie = cookieArray[i];
        while (cookie.charAt(0) === " ") {
          cookie = cookie.substring(1);
        }
        if (cookie.indexOf(name) === 0) {
          return cookie.substring(name.length, cookie.length);
        }
      }

      return null;
    } catch (e) {
      logger.error("Failed to get cookie:", e);
      return null;
    }
  }

  set(key: string, value: string): void {
    try {
      const expiresDate = new Date();
      expiresDate.setTime(expiresDate.getTime() + this.expires);

      let cookieString =
        this.prefix +
        key +
        "=" +
        encodeURIComponent(value) +
        "; expires=" +
        expiresDate.toUTCString() +
        "; path=/";

      if (this.domain) {
        cookieString += "; domain=" + this.domain;
      }

      cookieString += "; SameSite=Lax";

      if (window.location.protocol === "https:") {
        cookieString += "; Secure";
      }

      document.cookie = cookieString;
    } catch (e) {
      logger.error("Failed to set cookie:", e);
    }
  }

  remove(key: string): void {
    try {
      const expiresDate = new Date();
      expiresDate.setTime(expiresDate.getTime() - 1);

      let cookieString =
        this.prefix +
        key +
        "=; expires=" +
        expiresDate.toUTCString() +
        "; path=/";

      if (this.domain) {
        cookieString += "; domain=" + this.domain;
      }

      document.cookie = cookieString;
    } catch (e) {
      logger.error("Failed to remove cookie:", e);
    }
  }

  clear(): void {
    try {
      const decodedCookie = decodeURIComponent(document.cookie);
      const cookieArray = decodedCookie.split(";");

      for (let i = 0; i < cookieArray.length; i++) {
        let cookie = cookieArray[i];
        while (cookie.charAt(0) === " ") {
          cookie = cookie.substring(1);
        }
        const [name] = cookie.split("=");
        if (name.startsWith(this.prefix)) {
          this.remove(name.substring(this.prefix.length));
        }
      }
    } catch (e) {
      logger.error("Failed to clear cookies:", e);
    }
  }

  setDomain(domain: string): void {
    this.domain = domain;
  }

  setExpires(expires: number): void {
    this.expires = expires;
  }
}

class LocalStorageProvider implements StorageProvider {
  private prefix: string;

  constructor(prefix: string = LOCALSTORAGE_PREFIX) {
    this.prefix = prefix;
  }

  get(key: string): string | null {
    try {
      if (typeof localStorage === "undefined") {
        return null;
      }
      const value = localStorage.getItem(this.prefix + key);
      return value;
    } catch (e) {
      logger.error("Failed to get from localStorage:", e);
      return null;
    }
  }

  set(key: string, value: string): void {
    try {
      if (typeof localStorage === "undefined") {
        return;
      }
      localStorage.setItem(this.prefix + key, value);
    } catch (e) {
      logger.error("Failed to set localStorage:", e);
    }
  }

  remove(key: string): void {
    try {
      if (typeof localStorage === "undefined") {
        return;
      }
      localStorage.removeItem(this.prefix + key);
    } catch (e) {
      logger.error("Failed to remove from localStorage:", e);
    }
  }

  clear(): void {
    try {
      if (typeof localStorage === "undefined") {
        return;
      }

      const keysToRemove: string[] = [];
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith(this.prefix)) {
          keysToRemove.push(key);
        }
      }

      for (const key of keysToRemove) {
        localStorage.removeItem(key);
      }
    } catch (e) {
      logger.error("Failed to clear localStorage:", e);
    }
  }
}

class MemoryStorage implements StorageProvider {
  private storage: Map<string, string> = new Map();

  get(key: string): string | null {
    return this.storage.get(key) ?? null;
  }

  set(key: string, value: string): void {
    this.storage.set(key, value);
  }

  remove(key: string): void {
    this.storage.delete(key);
  }

  clear(): void {
    this.storage.clear();
  }
}

let cookieStorage: CookieStorage | null = null;
let localStorageProvider: LocalStorageProvider | null = null;
let memoryStorage: MemoryStorage | null = null;

export const getCookieStorage = (): CookieStorage => {
  if (!cookieStorage) {
    cookieStorage = new CookieStorage();
  }
  return cookieStorage;
};

export const getLocalStorage = (): LocalStorageProvider => {
  if (!localStorageProvider) {
    localStorageProvider = new LocalStorageProvider();
  }
  return localStorageProvider;
};

export const getMemoryStorage = (): MemoryStorage => {
  if (!memoryStorage) {
    memoryStorage = new MemoryStorage();
  }
  return memoryStorage;
};

export const isLocalStorageAvailable = (): boolean => {
  try {
    if (typeof localStorage === "undefined") {
      return false;
    }
    const testKey = "__storage_test__";
    localStorage.setItem(testKey, testKey);
    localStorage.removeItem(testKey);
    return true;
  } catch (e) {
    return false;
  }
};

export const isCookieStorageAvailable = (): boolean => {
  try {
    if (typeof document === "undefined" || typeof document.cookie === "undefined") {
      return false;
    }
    return true;
  } catch (e) {
    return false;
  }
};

export const getBestStorage = (): StorageProvider => {
  if (isLocalStorageAvailable()) {
    return getLocalStorage();
  }
  if (isCookieStorageAvailable()) {
    return getCookieStorage();
  }
  return getMemoryStorage();
};

export { CookieStorage, LocalStorageProvider, MemoryStorage };
