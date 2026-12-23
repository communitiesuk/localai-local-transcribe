import { headers } from 'next/headers'
import { cache } from 'react'

import { createClient, createConfig } from '@/lib/client/client'
import { getFeatureFlagFeatureFlagsFlagNameGet } from '@/lib/client/sdk.gen'

/**
 * Resolves a feature flag's enabled state from a Server Component (or other server-only code).
 * Calls the backend directly keeping requests same-origin. Forwards the incoming request's ALB auth header, mirroring `proxy.ts`.
 *
 * @param flagName The name of the feature flag to resolve.
 * @returns `true` if the feature flag is enabled, `false` otherwise.
 *
 */
export const getServerFeatureFlag = cache(
  async (flagName: string): Promise<boolean> => {
    const incomingHeaders = await headers()
    const token = incomingHeaders.get('x-amzn-oidc-data')

    const client = createClient(
      createConfig({
        baseUrl: process.env.BACKEND_HOST,
        headers: token ? { 'x-amzn-oidc-data': token } : undefined,
      })
    )

    const { data, error } = await getFeatureFlagFeatureFlagsFlagNameGet({
      client,
      path: { flag_name: flagName },
    })

    if (error || !data) {
      return false
    }

    return data.enabled
  }
)
