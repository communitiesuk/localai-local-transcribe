'use client'

import {
  getFeatureFlagFeatureFlagsFlagNameGetOptions,
  getFeatureFlagsFeatureFlagsGetOptions,
} from '@/lib/client/@tanstack/react-query.gen'
import { useQuery } from '@tanstack/react-query'

/**
 * Whether `flagName` is enabled.
 *
 * Fails closed: if the request errors (e.g. provider not configured, appconfig-agent
 * unreachable), `enabled` is `false` rather than surfacing the error to the caller.
 */
export const useFeatureFlag = (flagName: string) => {
  const query = useQuery(
    getFeatureFlagFeatureFlagsFlagNameGetOptions({
      path: { flag_name: flagName },
    })
  )

  return {
    enabled: query.isError ? false : (query.data?.enabled ?? false),
    isLoading: query.isLoading,
    isError: query.isError,
  }
}

/**
 * The full feature flags configuration document.
 * Most components should prefer `useFeatureFlag`.
 */
export const useFeatureFlags = () => {
  const query = useQuery(getFeatureFlagsFeatureFlagsGetOptions())

  return {
    data: query.isError ? undefined : query.data,
    isLoading: query.isLoading,
    isError: query.isError,
  }
}
