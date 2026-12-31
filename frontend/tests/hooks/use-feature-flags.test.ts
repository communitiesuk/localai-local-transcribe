import { renderHook } from '@testing-library/react'
import { useQuery } from '@tanstack/react-query'
import { describe, expect, it, vi } from 'vitest'

import {
  FeatureFlag,
  useFeatureFlag,
  useFeatureFlags,
} from '@/hooks/use-feature-flags'

vi.mock('@/lib/client/@tanstack/react-query.gen', () => ({
  getFeatureFlagFeatureFlagsFlagNameGetOptions: (options: unknown) => ({
    queryKey: ['feature-flag', options],
  }),
  getFeatureFlagsFeatureFlagsGetOptions: () => ({
    queryKey: ['feature-flags'],
  }),
}))

vi.mock('@tanstack/react-query', () => ({
  useQuery: vi.fn(),
}))

describe('useFeatureFlag', () => {
  it('returns the enabled state from the response', () => {
    vi.mocked(useQuery).mockReturnValue({
      data: { enabled: true },
      isLoading: false,
      isError: false,
    } as never)

    const { result } = renderHook(() =>
      useFeatureFlag(FeatureFlag.ORGANISATIONAL_TEMPLATES)
    )

    expect(result.current).toEqual({
      enabled: true,
      isLoading: false,
      isError: false,
    })
  })

  it('fails closed when the request errors', () => {
    vi.mocked(useQuery).mockReturnValue({
      data: undefined,
      isLoading: false,
      isError: true,
    } as never)

    const { result } = renderHook(() =>
      useFeatureFlag(FeatureFlag.ORGANISATIONAL_TEMPLATES)
    )

    expect(result.current.enabled).toBe(false)
    expect(result.current.isError).toBe(true)
  })

  it('defaults to disabled while loading', () => {
    vi.mocked(useQuery).mockReturnValue({
      data: undefined,
      isLoading: true,
      isError: false,
    } as never)

    const { result } = renderHook(() =>
      useFeatureFlag(FeatureFlag.ORGANISATIONAL_TEMPLATES)
    )

    expect(result.current.enabled).toBe(false)
    expect(result.current.isLoading).toBe(true)
  })
})

describe('useFeatureFlags', () => {
  it('returns the full configuration document', () => {
    const config = { flags: {}, values: {}, version: '1' }
    vi.mocked(useQuery).mockReturnValue({
      data: config,
      isLoading: false,
      isError: false,
    } as never)

    const { result } = renderHook(() => useFeatureFlags())

    expect(result.current).toEqual({
      data: config,
      isLoading: false,
      isError: false,
    })
  })

  it('returns undefined data when the request errors', () => {
    vi.mocked(useQuery).mockReturnValue({
      data: { flags: {}, values: {}, version: '1' },
      isLoading: false,
      isError: true,
    } as never)

    const { result } = renderHook(() => useFeatureFlags())

    expect(result.current.data).toBeUndefined()
    expect(result.current.isError).toBe(true)
  })
})
