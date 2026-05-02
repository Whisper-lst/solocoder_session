/**
 * Product Manager Vue SDK
 * Vue composables for the Product Manager SDK
 */

export {
  usePMProvider,
  usePM,
  useTrack,
  usePage,
  useIdentify,
  useGroup,
  useFlag,
  useFlagValue,
  usePageView,
  useAutoTrack,
  PMKey,
} from "./composables";

export type { PMInjection, UsePMOptions, UsePageViewOptions, UseAutoTrackOptions } from "./composables";
