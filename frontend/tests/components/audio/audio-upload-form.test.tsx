import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import * as Sentry from '@sentry/nextjs'

import {
  AudioUploadForm,
  UNSUPPORTED_FORMAT_MESSAGE,
} from '@/components/audio/AudioUploadForm'
import { recordAnalyticsEvent } from '@/lib/analytics'
import { useUploadRecordingStore } from '@/stores/use-upload-recording-store'

vi.mock('@/lib/analytics', () => ({
  recordAnalyticsEvent: vi.fn(),
}))

vi.mock('@sentry/nextjs', () => ({
  captureException: vi.fn(),
}))

vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: vi.fn() }),
}))

vi.mock('@/hooks/use-start-transcription', async () => {
  const { useForm } =
    await vi.importActual<typeof import('react-hook-form')>('react-hook-form')

  return {
    useStartTranscription: () => ({
      isPending: false,
      onSubmit: vi.fn(),
      form: useForm({
        defaultValues: {
          file: new File(['audio'], 'meeting.mp3', { type: 'audio/mpeg' }),
        },
      }),
    }),
  }
})

describe('<AudioUploadForm />', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    useUploadRecordingStore.setState({ startUpload: vi.fn() })
  })

  it('records the upload requested event once, when the upload is requested', async () => {
    render(<AudioUploadForm />)

    await userEvent.click(screen.getByRole('button', { name: 'Upload' }))

    expect(recordAnalyticsEvent).toHaveBeenCalledExactlyOnceWith(
      'audio_upload_requested'
    )
  })

  it('hides the native file input, so one control is exposed for choosing a file', () => {
    render(<AudioUploadForm />)

    expect(document.querySelector('input[type="file"]')).not.toBeVisible()
    expect(
      screen.getByRole('button', { name: /Choose file/ })
    ).toBeInTheDocument()
  })

  it('names the choose file control from the label on the field', () => {
    render(<AudioUploadForm />)

    expect(
      screen.getByLabelText('Upload a file', { selector: 'input' })
    ).toHaveAttribute('type', 'file')
    expect(
      screen.getByRole('button', { name: /^Upload a file/ })
    ).toBeInTheDocument()
  })

  const dropFile = (file: File) => {
    const dropzone = document.querySelector(
      '.govuk-file-upload-wrapper'
    ) as HTMLElement

    fireEvent.drop(dropzone, {
      dataTransfer: { files: [file], types: ['Files'] },
    })
  }

  it('explains that the format is not supported when one is rejected', async () => {
    render(<AudioUploadForm />)

    dropFile(new File(['notes'], 'client notes.txt', { type: 'text/plain' }))

    expect(
      await screen.findByText(UNSUPPORTED_FORMAT_MESSAGE)
    ).toBeInTheDocument()
  })

  it('reports the rejected format to Sentry without the filename', async () => {
    render(<AudioUploadForm />)

    dropFile(new File(['notes'], 'client notes.txt', { type: 'text/plain' }))

    await screen.findByText(UNSUPPORTED_FORMAT_MESSAGE)

    expect(Sentry.captureException).toHaveBeenCalledOnce()
    const [error, context] = vi.mocked(Sentry.captureException).mock.calls[0]
    expect((error as Error).message).toBe('Unsupported upload file format')
    expect(context).toMatchObject({
      extra: { fileType: 'text/plain', fileExtension: '.txt' },
    })
  })

  it('accepts a supported format', async () => {
    render(<AudioUploadForm />)

    dropFile(new File(['audio'], 'meeting.mp3', { type: 'audio/mpeg' }))

    expect(
      screen.queryByText(UNSUPPORTED_FORMAT_MESSAGE)
    ).not.toBeInTheDocument()
    expect(Sentry.captureException).not.toHaveBeenCalled()
  })
})
