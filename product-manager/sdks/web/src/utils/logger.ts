import type { LogLevel } from "../types";

const LOG_LEVELS: Record<LogLevel, number> = {
  debug: 0,
  info: 1,
  warn: 2,
  error: 3,
};

let currentLevel: LogLevel = "info";
let prefix = "[ProductManager SDK]";

export const setLogLevel = (level: LogLevel): void => {
  currentLevel = level;
};

export const setLogPrefix = (newPrefix: string): void => {
  prefix = newPrefix;
};

const shouldLog = (level: LogLevel): boolean => {
  return LOG_LEVELS[level] >= LOG_LEVELS[currentLevel];
};

const formatMessage = (level: LogLevel, ...args: any[]): string => {
  const timestamp = new Date().toISOString();
  const levelStr = level.toUpperCase().padEnd(5);
  return `[${timestamp}] ${prefix} [${levelStr}]`;
};

export const debug = (...args: any[]): void => {
  if (!shouldLog("debug")) return;

  if (typeof console !== "undefined" && console.debug) {
    console.debug(formatMessage("debug"), ...args);
  }
};

export const info = (...args: any[]): void => {
  if (!shouldLog("info")) return;

  if (typeof console !== "undefined" && console.info) {
    console.info(formatMessage("info"), ...args);
  } else if (typeof console !== "undefined" && console.log) {
    console.log(formatMessage("info"), ...args);
  }
};

export const warn = (...args: any[]): void => {
  if (!shouldLog("warn")) return;

  if (typeof console !== "undefined" && console.warn) {
    console.warn(formatMessage("warn"), ...args);
  } else if (typeof console !== "undefined" && console.log) {
    console.log(formatMessage("warn"), ...args);
  }
};

export const error = (...args: any[]): void => {
  if (!shouldLog("error")) return;

  if (typeof console !== "undefined" && console.error) {
    console.error(formatMessage("error"), ...args);
  } else if (typeof console !== "undefined" && console.log) {
    console.log(formatMessage("error"), ...args);
  }
};

export const group = (label: string): void => {
  if (typeof console !== "undefined" && console.group) {
    console.group(`${prefix} ${label}`);
  }
};

export const groupEnd = (): void => {
  if (typeof console !== "undefined" && console.groupEnd) {
    console.groupEnd();
  }
};

export default {
  setLogLevel,
  setLogPrefix,
  debug,
  info,
  warn,
  error,
  group,
  groupEnd,
};
