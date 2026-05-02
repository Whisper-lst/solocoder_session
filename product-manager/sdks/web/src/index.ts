/**
 * Product Manager Web SDK
 * 产品分析、功能标志、会话回放等功能的客户端 SDK
 */

export { ProductManagerSDK, init, getSDK } from "./core/sdk";
export { EventQueue } from "./core/queue";
export { Transport, createTransportFromConfig } from "./core/transport";
export { ContextManager } from "./core/context";
export { EventCollector } from "./core/collector";
export { FeatureFlagClient } from "./core/feature_flags";

export * from "./types";
export { mergeConfig, validateConfig, DEFAULT_CONFIG } from "./config/defaults";

export * from "./utils/uuid";
export * from "./utils/logger";
export * from "./utils/storage";

import { ProductManagerSDK, init } from "./core/sdk";

export default {
  init,
  ProductManagerSDK,
};
