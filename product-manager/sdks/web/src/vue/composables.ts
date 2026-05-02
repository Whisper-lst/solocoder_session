import {
  ref,
  computed,
  readonly,
  inject,
  provide,
  onMounted,
  onUnmounted,
  watch,
  type Ref,
  type ComputedRef,
  type InjectionKey,
} from "vue";
import type {
  SDKConfig,
  FeatureFlagEvaluation,
  EventProperties,
  UserProperties,
  PagePayload,
  Context,
} from "../types";
import { ProductManagerSDK, init } from "../core/sdk";
import * as logger from "../utils/logger";

interface PMInjection {
  sdk: Ref<ProductManagerSDK | null>;
  isInitialized: Ref<boolean>;
  track: (eventName: string, properties?: EventProperties) => void;
  page: (properties?: PagePayload) => void;
  identify: (userId: string, properties?: UserProperties) => void;
  alias: (previousId: string, newId?: string) => void;
  group: (groupId: string, properties?: EventProperties) => void;
  reset: () => void;
  flush: () => Promise<void>;
  getFlag: (flagKey: string, defaultResult?: FeatureFlagEvaluation) => FeatureFlagEvaluation;
  getBooleanFlag: (flagKey: string, defaultValue: boolean) => boolean;
  getStringFlag: (flagKey: string, defaultValue: string) => string;
  getNumberFlag: (flagKey: string, defaultValue: number) => number;
  getJSONFlag: <T = any>(flagKey: string, defaultValue: T) => T;
  getAllFlags: () => Record<string, FeatureFlagEvaluation>;
  getContext: () => Context | null;
  getAnonymousId: () => string | null;
  getUserId: () => string | undefined;
  getSessionId: () => string | null;
  setOptOut: (optOut: boolean) => void;
  isOptedOut: () => boolean;
}

const PMKey: InjectionKey<PMInjection> = Symbol("ProductManager");

interface UsePMOptions {
  apiKey: string;
  config?: Partial<SDKConfig>;
  projectId?: string;
  onReady?: (sdk: ProductManagerSDK) => void;
  onError?: (error: Error) => void;
}

export function usePMProvider(options: UsePMOptions): PMInjection {
  const sdk = ref<ProductManagerSDK | null>(null);
  const isInitialized = ref(false);

  onMounted(() => {
    try {
      const instance = init({
        api_key: options.apiKey,
        ...options.config,
      });

      sdk.value = instance;

      instance.initialize(options.projectId)
        .then(() => {
          isInitialized.value = true;
          options.onReady?.(instance);
        })
        .catch((error) => {
          logger.error("SDK initialization failed:", error);
          options.onError?.(error);
        });
    } catch (error) {
      logger.error("Failed to create SDK instance:", error);
      options.onError?.(error as Error);
    }
  });

  onUnmounted(() => {
    if (sdk.value) {
      sdk.value.shutdown();
      sdk.value = null;
    }
  });

  const track = (eventName: string, properties?: EventProperties) => {
    if (sdk.value) {
      sdk.value.track(eventName, properties);
    }
  };

  const page = (properties?: PagePayload) => {
    if (sdk.value) {
      sdk.value.page(properties);
    }
  };

  const identify = (userId: string, properties?: UserProperties) => {
    if (sdk.value) {
      sdk.value.identify(userId, properties);
    }
  };

  const alias = (previousId: string, newId?: string) => {
    if (sdk.value) {
      sdk.value.alias(previousId, newId);
    }
  };

  const group = (groupId: string, properties?: EventProperties) => {
    if (sdk.value) {
      sdk.value.group(groupId, properties);
    }
  };

  const reset = () => {
    if (sdk.value) {
      sdk.value.reset();
    }
  };

  const flush = async () => {
    if (sdk.value) {
      await sdk.value.flush();
    }
  };

  const getFlag = (flagKey: string, defaultResult?: FeatureFlagEvaluation) => {
    if (sdk.value) {
      return sdk.value.getFlag(flagKey, defaultResult);
    }
    return (
      defaultResult || {
        flag_key: flagKey,
        value: false,
        is_enabled: false,
        reason: "SDK_NOT_INITIALIZED",
      }
    );
  };

  const getBooleanFlag = (flagKey: string, defaultValue: boolean) => {
    if (sdk.value) {
      return sdk.value.getBooleanFlag(flagKey, defaultValue);
    }
    return defaultValue;
  };

  const getStringFlag = (flagKey: string, defaultValue: string) => {
    if (sdk.value) {
      return sdk.value.getStringFlag(flagKey, defaultValue);
    }
    return defaultValue;
  };

  const getNumberFlag = (flagKey: string, defaultValue: number) => {
    if (sdk.value) {
      return sdk.value.getNumberFlag(flagKey, defaultValue);
    }
    return defaultValue;
  };

  const getJSONFlag = <T = any>(flagKey: string, defaultValue: T): T => {
    if (sdk.value) {
      return sdk.value.getJSONFlag(flagKey, defaultValue);
    }
    return defaultValue;
  };

  const getAllFlags = () => {
    if (sdk.value) {
      return sdk.value.getAllFlags();
    }
    return {};
  };

  const getContext = () => {
    if (sdk.value) {
      return sdk.value.getContext();
    }
    return null;
  };

  const getAnonymousId = () => {
    if (sdk.value) {
      return sdk.value.getAnonymousId();
    }
    return null;
  };

  const getUserId = () => {
    if (sdk.value) {
      return sdk.value.getUserId();
    }
    return undefined;
  };

  const getSessionId = () => {
    if (sdk.value) {
      return sdk.value.getSessionId();
    }
    return null;
  };

  const setOptOut = (optOut: boolean) => {
    if (sdk.value) {
      sdk.value.setOptOut(optOut);
    }
  };

  const isOptedOut = () => {
    if (sdk.value) {
      return sdk.value.isOptedOut();
    }
    return false;
  };

  const injection: PMInjection = {
    sdk: readonly(sdk),
    isInitialized: readonly(isInitialized),
    track,
    page,
    identify,
    alias,
    group,
    reset,
    flush,
    getFlag,
    getBooleanFlag,
    getStringFlag,
    getNumberFlag,
    getJSONFlag,
    getAllFlags,
    getContext,
    getAnonymousId,
    getUserId,
    getSessionId,
    setOptOut,
    isOptedOut,
  };

  provide(PMKey, injection);

  return injection;
}

export function usePM(): PMInjection {
  const injection = inject(PMKey);
  if (!injection) {
    throw new Error("usePM must be used within a component that has called usePMProvider");
  }
  return injection;
}

export function useTrack() {
  const { track } = usePM();
  return track;
}

export function usePage() {
  const { page } = usePM();
  return page;
}

export function useIdentify() {
  const { identify } = usePM();
  return identify;
}

export function useGroup() {
  const { group } = usePM();
  return group;
}

export function useFlag(
  flagKey: string,
  defaultValue: boolean = false
): ComputedRef<boolean> {
  const { getBooleanFlag, getAllFlags } = usePM();
  const value = ref(getBooleanFlag(flagKey, defaultValue));

  watch(
    () => getAllFlags(),
    () => {
      value.value = getBooleanFlag(flagKey, defaultValue);
    },
    { deep: true }
  );

  return computed(() => value.value);
}

export function useFlagValue<T>(
  flagKey: string,
  defaultValue: T
): ComputedRef<T> {
  const { getJSONFlag, getAllFlags } = usePM();
  const value = ref(getJSONFlag<T>(flagKey, defaultValue));

  watch(
    () => getAllFlags(),
    () => {
      value.value = getJSONFlag<T>(flagKey, defaultValue);
    },
    { deep: true }
  );

  return computed(() => value.value as T);
}

interface UsePageViewOptions {
  properties?: PagePayload;
  enabled?: boolean;
  dependencies?: any[];
}

export function usePageView(options?: UsePageViewOptions) {
  const { page } = usePM();
  const { properties, enabled = true, dependencies = [] } = options || {};

  onMounted(() => {
    if (enabled) {
      page(properties);
    }
  });

  watch(
    dependencies,
    () => {
      if (enabled) {
        page(properties);
      }
    },
    { deep: true }
  );
}

interface UseAutoTrackOptions {
  eventName: string;
  properties?: EventProperties;
  enabled?: boolean;
}

export function useAutoTrack(options: UseAutoTrackOptions) {
  const { eventName, properties, enabled = true } = options;
  const { track } = usePM();
  const tracked = ref(false);

  onMounted(() => {
    if (enabled && !tracked.value) {
      track(eventName, properties);
      tracked.value = true;
    }
  });
}

export { PMKey };
