import { act, render, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import RecordPage from '@/app/new/record/[recorderMethod]/record-page-client'
import { useRecordingUIStore } from '@/stores/use-recording-ui-store'

vi.mock('next/navigation', () => ({
  notFound: vi.fn(),
  useParams: () => ({ recorderMethod: 'in-person' }),
}))

vi.mock('@/components/audio/mic-recorder', () => ({
  MicRecorderForm: () => null,
}))

vi.mock('@/components/audio/tab-recorder/tab-recorder', () => ({
  TabRecorderForm: () => null,
}))

vi.mock('@/components/layout/govuk-back-link-with-lock-nav', () => ({
  GovukBackLinkWithLockNav: () => null,
}))

describe('<RecordPage /> title', () => {
  afterEach(() => {
    useRecordingUIStore.getState().resetRecordingUI()
  })

  it('updates the title when the recording state changes', async () => {
    render(<RecordPage />)

    await waitFor(() => {
      expect(document.title).toBe(
        'Select microphone - Local Transcribe - GOV.UK'
      )
    })

    act(() => {
      useRecordingUIStore.getState().setRecordingUIState('recording')
    })

    await waitFor(() => {
      expect(document.title).toBe('In progress - Local Transcribe - GOV.UK')
    })
  })
})
