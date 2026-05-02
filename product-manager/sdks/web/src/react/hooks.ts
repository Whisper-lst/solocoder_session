import {
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  createContext,
  ReactNode,
} from "react";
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

interface PMContextValue {
  sdk: ProductManagerSDK | null;
  isInitialized: boolean;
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

const PMContext = createContext<PMContextValue | null>(null);

interface PMProviderProps {
  children: ReactNode;
  apiKey: string;
  config?: Partial<SDKConfig>;
  projectId?: string;
  onReady?: (sdk: ProductManagerSDK) => void;
  onError?: (error: Error) => void;
}

export function PMProvider({
  children,
  apiKey,
  config,
  projectId,
  onReady,
  onError,
}: PMProviderProps) {
  const [isInitialized, setIsInitialized] = useState(false);
  const sdkRef = useRef<ProductManagerSDK | null>(null);

  useEffect(() => {
    if (sdkRef.current) {
      return;
    }

    try {
      const sdk = init({
        api_key: apiKey,
        ...config,
      });

      sdkRef.current = sdk;

      sdk.initialize(projectId).then(() => {
        setIsInitialized(true);
        onReady?.(sdk);
      }).catch((error) => {
        logger.error("SDK initialization failed:", error);
        onError?.(error);
      });
    } catch (error) {
      logger.error("Failed to create SDK instance:", error);
      onError?.(error as Error);
    }

    return () => {
      if (sdkRef.current) {
        sdkRef.current.shutdown();
        sdkRef.current = null;
      }
    };
  }, [apiKey, config, projectId, onReady, onError]);

  const contextValue: PMContextValue = useMemo(
    () => ({
      sdk: sdkRef.current,
      isInitialized,

      track: (eventName: string, properties?: EventProperties) => {
        if (sdkRef.current) {
          sdkRef.current.track(eventName, properties);
        }
      },

      page: (properties?: PagePayload) => {
        if (sdkRef.current) {
          sdkRef.current.page(properties);
        }
      },

      identify: (userId: string, properties?: UserProperties) => {
        if (sdkRef.current) {
          sdkRef.current.identify(userId, properties);
        }
      },

      alias: (previousId: string, newId?: string) => {
        if (sdkRef.current) {
          sdkRef.current.alias(previousId, newId);
        }
      },

      group: (groupId: string, properties?: EventProperties) => {
        if (sdkRef.current) {
          sdkRef.current.group(groupId, properties);
        }
      },

      reset: () => {
        if (sdkRef.current) {
          sdkRef.current.reset();
        }
      },

      flush: async () => {
        if (sdkRef.current) {
          await sdkRef.current.flush();
        }
      },

      getFlag: (flagKey: string, defaultResult?: FeatureFlagEvaluation) => {
        if (sdkRef.current) {
          return sdkRef.current.getFlag(flagKey, defaultResult);
        }
        return (
          defaultResult || {
            flag_key: flagKey,
            value: false,
            is_enabled: false,
            reason: "SDK_NOT_INITIALIZED",
          }
        );
      },

      getBooleanFlag: (flagKey: string, defaultValue: boolean) => {
        if (sdkRef.current) {
          return sdkRef.current.getBooleanFlag(flagKey, defaultValue);
        }
        return defaultValue;
      },

      getStringFlag: (flagKey: string, defaultValue: string) => {
        if (sdkRef.current) {
          return sdkRef.current.getStringFlag(flagKey, defaultValue);
        }
        return defaultValue;
      },

      getNumberFlag: (flagKey: string, defaultValue: number) => {
        if (sdkRef.current) {
          return sdkRef.current.getNumberFlag(flagKey, defaultValue);
        }
        return defaultValue;
      },

      getJSONFlag: <T = any>(flagKey: string, defaultValue: T): T => {
        if (sdkRef.current) {
          return sdkRef.current.getJSONFlag(flagKey, defaultValue);
        }
        return defaultValue;
      },

      getAllFlags: () => {
        if (sdkRef.current) {
          return sdkRef.current.getAllFlags();
        }
        return {};
      },

      getContext: () => {
        if (sdkRef.current) {
          return sdkRef.current.getContext();
        }
        return null;
      },

      getAnonymousId: () => {
        if (sdkRef.current) {
          return sdkRef.current.getAnonymousId();
        }
        return null;
      },

      getUserId: () => {
        if (sdkRef.current) {
          return sdkRef.current.getUserId();
        }
        return undefined;
      },

      getSessionId: () => {
        if (sdkRef.current) {
          return sdkRef.current.getSessionId();
        }
        return null;
      },

      setOptOut: (optOut: boolean) => {
        if (sdkRef.current) {
          sdkRef.current.setOptOut(optOut);
        }
      },

      isOptedOut: () => {
        if (sdkRef.current) {
          return sdkRef.current.isOptedOut();
        }
        return false;
      },
    }),
    [isInitialized]
  );

  return <PMContext.Provider value={contextValue}>{children}</PMContext.Provider>;
}

export function usePM() {
  const context = useContext(PMContext);
  if (!context) {
    throw new Error("usePM must be used within a PMProvider");
  }
  return context;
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
): boolean {
  const { getBooleanFlag, getAllFlags } = usePM();
  const [value, setValue] = useState(() => getBooleanFlag(flagKey, defaultValue));

  useEffect(() => {
    setValue(getBooleanFlag(flagKey, defaultValue));
  }, [getBooleanFlag, flagKey, defaultValue]);

  return value;
}

export function useFlagValue<T>(
  flagKey: string,
  defaultValue: T
): T {
  const { getJSONFlag } = usePM();
  const [value, setValue] = useState(() => getJSONFlag<T>(flagKey, defaultValue));

  useEffect(() => {
    setValue(getJSONFlag<T>(flagKey, defaultValue));
  }, [getJSONFlag, flagKey, defaultValue]);

  return value;
}

interface UsePageViewOptions {
  properties?: PagePayload;
  enabled?: boolean;
  dependencies?: any[];
}

export function usePageView(options?: UsePageViewOptions) {
  const { page } = usePM();
  const { properties, enabled = true, dependencies = [] } = options || {};

  useEffect(() => {
    if (enabled) {
      page(properties);
    }
  }, [page, enabled, properties, ...dependencies]);
}

interface UseAutoTrackOptions {
  eventName: string;
  properties?: EventProperties;
  enabled?: boolean;
}

export function useAutoTrack(options: UseAutoTrackOptions) {
  const { eventName, properties, enabled = true } = options;
  const { track } = usePM();

  const tracked = useRef(false);

  useEffect(() => {
    if (enabled && !tracked.current) {
      track(eventName, properties);
      tracked.current = true;
    }
  }, [track, eventName, properties, enabled]);
}

export { PMContext };
