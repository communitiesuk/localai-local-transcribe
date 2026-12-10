import { renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'
import { useErrorPageTitle } from '@/hooks/use-error-page-title'

describe('useErrorPageTitle', () => {
  beforeEach(() => {
    document.title = 'Create template - Local Transcribe - GOV.UK'
  })

  it('prefixes error states and restores the original title when resolved', () => {
    const { rerender } = renderHook(
      ({ hasError }) => useErrorPageTitle(hasError),
      { initialProps: { hasError: false } }
    )

    rerender({ hasError: true })
    expect(document.title).toBe(
      'Error: Create template - Local Transcribe - GOV.UK'
    )

    rerender({ hasError: false })
    expect(document.title).toBe('Create template - Local Transcribe - GOV.UK')
  })
})
