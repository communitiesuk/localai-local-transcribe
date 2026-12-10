import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import SupportPage, { metadata as supportMetadata } from '@/app/support/page'
import { generateMetadata } from '@/app/transcriptions/[transcriptionId]/layout'
import { headers } from 'next/headers'
import { getServerFeatureFlag } from '@/lib/feature-flags'

vi.mock('next/headers', () => ({
  headers: vi.fn(),
}))

vi.mock('@/lib/feature-flags', () => ({
  getServerFeatureFlag: vi.fn(),
}))

vi.mock(
  '@/app/transcriptions/[transcriptionId]/components/transcription-back-link',
  () => ({
    TranscriptionBackLink: () => null,
  })
)

describe('page titles', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.mocked(getServerFeatureFlag).mockResolvedValue(false)
  })

  it('uses the page heading as the title for a static route', async () => {
    render(await SupportPage())

    expect(supportMetadata.title).toBe(
      screen.getByRole('heading', { level: 1 }).textContent
    )
  })

  it('uses the recording date as the title for a dynamic route', async () => {
    vi.mocked(headers).mockResolvedValue(
      new Headers({ 'x-amzn-oidc-data': 'token' }) as Awaited<
        ReturnType<typeof headers>
      >
    )
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          date_of_recording: '2026-12-07T10:30:00Z',
          created_datetime: '2026-12-01T10:30:00Z',
        }),
        { status: 200 }
      )
    )

    const metadata = await generateMetadata({
      children: null,
      params: Promise.resolve({ transcriptionId: 'recording-123' }),
    })

    expect(metadata.title).toBe('07/12/2026')
  })
})
