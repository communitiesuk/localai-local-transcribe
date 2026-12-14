'use client'

import {
  GovukButton,
  GovukFileUpload,
  GovukFormGroup,
  GovukHint,
  GovukLabel,
} from '@/components/govuk'
import { useStartTranscription } from '@/hooks/use-start-transcription'
import { recordAnalyticsEvent } from '@/lib/analytics'
import {
  ACCEPTED_UPLOAD_FORMATS,
  MAX_UPLOAD_FILE_SIZE_BYTES,
  MAX_UPLOAD_FILE_SIZE_LABEL,
} from '@/lib/constants'
import * as Sentry from '@sentry/nextjs'
import { useRouter } from 'next/navigation'
import { useState } from 'react'
import Dropzone, { type FileRejection } from 'react-dropzone'
import { useUploadRecordingStore } from '@/stores/use-upload-recording-store'
import { useErrorPageTitle } from '@/hooks/use-error-page-title'
import { Controller, FormProvider } from 'react-hook-form'

export const UNSUPPORTED_FORMAT_MESSAGE =
  'The selected file must be a supported audio or video format, for example MP3, WAV, M4A, MP4 or MOV'

const extensionOf = (fileName: string) => {
  const index = fileName.lastIndexOf('.')
  return index === -1 ? 'none' : fileName.slice(index).toLowerCase()
}

export const AudioUploadForm = () => {
  const router = useRouter()
  const { isPending, onSubmit, form } = useStartTranscription()
  const file = form.watch('file')
  const [fileError, setFileError] = useState<string | null>(null)
  const startUpload = useUploadRecordingStore((store) => store.startUpload)

  useErrorPageTitle(Boolean(fileError))

  const handleDropRejected = (rejections: FileRejection[]) => {
    const isTooLarge = rejections.some((rejection) =>
      rejection.errors.some((error) => error.code === 'file-too-large')
    )

    if (isTooLarge) {
      setFileError(
        `The selected file must be smaller than ${MAX_UPLOAD_FILE_SIZE_LABEL}`
      )
      return
    }

    const unsupported = rejections.find((rejection) =>
      rejection.errors.some((error) => error.code === 'file-invalid-type')
    )

    if (unsupported) {
      Sentry.captureException(new Error('Unsupported upload file format'), {
        extra: {
          fileType: unsupported.file.type || 'unknown',
          fileExtension: extensionOf(unsupported.file.name),
        },
      })
      setFileError(UNSUPPORTED_FORMAT_MESSAGE)
      return
    }

    setFileError('The selected file must be an audio or video file')
  }

  const handleSubmit = form.handleSubmit((formValues) => {
    recordAnalyticsEvent('audio_upload_requested')
    startUpload('upload', formValues, onSubmit)
    useUploadRecordingStore.getState().markExpectedNavigation()
    router.push('/new/uploading')
  })

  return (
    <FormProvider {...form}>
      <form onSubmit={handleSubmit} noValidate>
        <GovukFormGroup hasError={!!fileError}>
          <GovukLabel
            id="file-upload-label"
            htmlFor="file-upload-input"
            className="govuk-visually-hidden"
          >
            Upload a file
          </GovukLabel>
          <GovukHint>Maximum file size: {MAX_UPLOAD_FILE_SIZE_LABEL}</GovukHint>
          {fileError && (
            <p className="govuk-error-message" role="alert">
              <span className="govuk-visually-hidden">Error:</span> {fileError}
            </p>
          )}
          <Controller
            control={form.control}
            name="file"
            render={({ field: { onChange } }) => (
              <Dropzone
                onDrop={(acceptedFiles) => {
                  if (acceptedFiles.length) {
                    setFileError(null)
                    onChange(acceptedFiles[0])
                  }
                }}
                onDropRejected={handleDropRejected}
                accept={ACCEPTED_UPLOAD_FORMATS}
                maxSize={MAX_UPLOAD_FILE_SIZE_BYTES}
                multiple={false}
                noClick
                noKeyboard
              >
                {({ getRootProps, getInputProps, isDragActive, open }) => (
                  <GovukFileUpload
                    {...getRootProps()}
                    className="govuk-!-margin-bottom-4"
                    buttonId="file-upload"
                    labelId="file-upload-label"
                    fileName={file instanceof File ? file.name : undefined}
                    isDragging={isDragActive}
                    onChoose={open}
                  >
                    <input {...getInputProps()} id="file-upload-input" hidden />
                  </GovukFileUpload>
                )}
              </Dropzone>
            )}
          />
        </GovukFormGroup>
        <GovukButton type="submit" disabled={!file || isPending}>
          Upload
        </GovukButton>
      </form>
    </FormProvider>
  )
}
