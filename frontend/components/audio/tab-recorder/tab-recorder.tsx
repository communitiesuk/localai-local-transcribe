'use client'

import { useCallback, useEffect, useRef, useState } from 'react'

import {
  GovukBody,
  GovukButton,
  GovukFormGroup,
  GovukLabel,
  GovukSelect,
} from '@/components/govuk'
import {
  AudioDevice,
  MicrophonePermission,
} from '@/components/audio/microphone-permission'
import RecordingControl from '@/components/audio/recording-control'
import { microphoneInUse } from '@/lib/microphone-in-use'
import { UploadStatus } from '@/components/audio/upload-status'
import { useLockNavigation } from '@/hooks/use-lock-navigation-context'
import { recordAnalyticsEvent } from '@/lib/analytics'
import { useWakeLock } from '@/hooks/use-wake-lock'
import {
  type TranscriptionForm,
  useStartTranscription,
} from '@/hooks/use-start-transcription'
import { useUploadRecordingStore } from '@/stores/use-upload-recording-store'
import { useRecordingDb } from '@/providers/transcription-db-provider'
import { FeatureFlag, useFeatureFlag } from '@/hooks/use-feature-flags'
import { Controller, FormProvider, useFormContext } from 'react-hook-form'
import { useRecordingUIStore } from '@/stores/use-recording-ui-store'
import { RecordingLoading } from '@/components/recording-loading'
import { useCountdown } from '@/hooks/use-countdown'
import { usePreferredMicrophone } from '@/hooks/use-preferred-microphone'
import { useRecordingTimer } from '@/hooks/use-recording-timer'

export const TabRecorderForm = () => {
  const uploadRef = useRef(false)
  const { onSubmit, form } = useStartTranscription()
  const startUpload = useUploadRecordingStore((store) => store.startUpload)

  const uploadStatus = useUploadRecordingStore((store) => store.status)

  const handleSubmit = form.handleSubmit((formValues) => {
    startUpload('recording', formValues, onSubmit)
  })

  const watchBlob = form.watch('file')

  useEffect(() => {
    if (!uploadRef.current || !watchBlob) return
    handleSubmit()
    uploadRef.current = false
  }, [watchBlob, handleSubmit])

  if (uploadStatus !== 'idle') {
    return <UploadStatus />
  }

  return (
    <FormProvider {...form}>
      <Controller
        name="file"
        control={form.control}
        render={({ field: { value, onChange } }) => (
          <TabRecorder
            recordedAudio={value}
            setRecordedAudio={(blob) => onChange(blob)}
            onStopRecording={() => (uploadRef.current = true)}
          />
        )}
      />
    </FormProvider>
  )
}

function TabRecorder({
  setRecordedAudio,
  recordedAudio,
  onStopRecording,
}: {
  recordedAudio: Blob | null
  setRecordedAudio: (blob: Blob | null) => void
  onStopRecording: () => void
}) {
  const { requestWakeLock, releaseWakeLock } = useWakeLock()
  const { updateRecording, addRecording } = useRecordingDb()
  const { enabled: offlineRecordingsEnabled } = useFeatureFlag(
    FeatureFlag.OFFLINE_RECORDINGS
  )
  const [err, setError] = useState<string | null>(null)
  const [isRecording, setIsRecording] = useState(false)
  const audioContext = useRef<AudioContext | null>(null)
  const recordingGain = useRef<GainNode | null>(null)
  const form = useFormContext<TranscriptionForm>()
  const [deviceOverride, setSelectedDeviceId] = useState<string>('')
  const [permissionGranted, setPermissionGranted] = useState<boolean>(false)
  const [audioDevices, setAudioDevices] = useState<AudioDevice[]>([])
  const preferredMicrophone = usePreferredMicrophone('online')
  const selection =
    preferredMicrophone.isReady && audioDevices.length
      ? preferredMicrophone.resolve(audioDevices)
      : null
  const selectedDeviceId = deviceOverride || selection?.deviceId || ''
  const displayedError = err ?? (deviceOverride ? null : selection?.warning)
  const handlePermissionGranted = (devices: AudioDevice[]) => {
    setAudioDevices(devices)
    setSelectedDeviceId('')
    setPermissionGranted(true)
    setError(null)
  }
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const mediaChunksRef = useRef<Blob[]>([])
  const isStartingRecordingRef = useRef(false)
  const streamRef = useRef<MediaStream | null>(null)
  const screenStreamRef = useRef<MediaStream | null>(null)
  const micStreamRef = useRef<MediaStream | null>(null)
  const [stream, setStream] = useState<MediaStream | null>(null)
  const [micStream, setMicStream] = useState<MediaStream | null>(null)
  const { recordingUIState, setRecordingUIState } = useRecordingUIStore()
  const [recordingDurationMs, setRecordingDurationMs] = useState<number>(0)
  const recordingDurationMsRef = useRef<number>(recordingDurationMs)

  useRecordingTimer(1000, (elapsedMs) => {
    if (!isRecording || mediaRecorderRef.current?.state === 'paused') return
    setRecordingDurationMs((recordingDuration) => {
      const newDuration = recordingDuration + elapsedMs
      recordingDurationMsRef.current = newDuration
      return newDuration
    })
  })

  useLockNavigation(isRecording || !!recordedAudio)

  const stopAllTracks = useCallback(() => {
    isStartingRecordingRef.current = false

    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => {
        track.stop()
      })
    }
    if (screenStreamRef.current) {
      screenStreamRef.current.getTracks().forEach((track) => track.stop())
    }
    if (micStreamRef.current) {
      micStreamRef.current.getTracks().forEach((track) => track.stop())
    }
    streamRef.current = null
    screenStreamRef.current = null
    micStreamRef.current = null
    mediaRecorderRef.current = null
    setStream(null)
    setMicStream(null)

    setIsRecording(false)
    releaseWakeLock()
  }, [releaseWakeLock])

  const stopRecording = useCallback(() => {
    if (!mediaRecorderRef.current || !isRecording) {
      return
    }
    try {
      if (mediaRecorderRef.current.state !== 'inactive') {
        mediaRecorderRef.current.stop()
      } else {
        stopAllTracks()
      }
    } catch {
      stopAllTracks()
    }
  }, [isRecording, stopAllTracks])

  useEffect(() => {
    return () => {
      stopRecording()
    }
  }, [stopRecording])

  useEffect(() => {
    return () => {
      if (audioContext.current) {
        audioContext.current.close().catch(console.error)
      }
    }
  }, [])

  const handlePauseStateChange = useCallback((paused: boolean) => {
    if (!mediaRecorderRef.current) {
      return
    }
    if (paused) {
      mediaRecorderRef.current.pause()
    } else {
      mediaRecorderRef.current.resume()
    }
  }, [])

  const startRecording = useCallback(async () => {
    // prevent start recording triggering multiple times if recording has already started
    if (
      isStartingRecordingRef.current ||
      mediaRecorderRef.current?.state === 'recording' ||
      mediaRecorderRef.current?.state === 'paused'
    ) {
      return
    }

    isStartingRecordingRef.current = true

    setError(null)
    mediaChunksRef.current = []

    try {
      const screenStream = screenStreamRef.current

      if (!screenStream) {
        throw new Error('No tab or window was selected for recording.')
      }

      const newAudioContext = new AudioContext()
      const destination = newAudioContext.createMediaStreamDestination()
      audioContext.current = newAudioContext

      const gainNode = newAudioContext.createGain()
      gainNode.gain.value = 1.0
      recordingGain.current = gainNode

      const screenSource = newAudioContext.createMediaStreamSource(screenStream)
      const screenGain = newAudioContext.createGain()
      screenGain.gain.value = 1.0
      screenSource.connect(screenGain).connect(gainNode).connect(destination)

      try {
        const microphoneStream = await navigator.mediaDevices.getUserMedia({
          audio: { deviceId: selectedDeviceId },
        })
        micStreamRef.current = microphoneStream
        setMicStream(microphoneStream)
        const micSource =
          newAudioContext.createMediaStreamSource(microphoneStream)
        const micGain = newAudioContext.createGain()
        micGain.gain.value = 1.0
        micSource.connect(micGain).connect(gainNode).connect(destination)
      } catch (micError) {
        setMicStream(null)
        console.warn(
          'Could not access microphone. Recording only tab audio.',
          micError
        )
      }

      const composedStream = new MediaStream()
      destination.stream.getAudioTracks().forEach((track) => {
        composedStream.addTrack(track)
      })
      streamRef.current = composedStream
      setStream(composedStream)

      const options = { mimeType: 'audio/webm' }
      const mediaRecorder = new MediaRecorder(composedStream, options)
      mediaRecorderRef.current = mediaRecorder

      if (offlineRecordingsEnabled) {
        mediaRecorder.onstart = async () => {
          const recordingId = await addRecording(new Blob())
          form.setValue('recordingId', recordingId)
        }
      }

      mediaRecorder.ondataavailable = async (event) => {
        if (event.data.size > 0) {
          mediaChunksRef.current.push(event.data)
          const recordingId = form.getValues('recordingId')
          if (recordingId && mediaChunksRef.current.length % 60 == 0) {
            const audioBlob = new Blob(mediaChunksRef.current, {
              type: 'audio/webm',
            })
            await updateRecording(recordingId, audioBlob)
          }
        }
      }

      mediaRecorder.onerror = () => {
        setError('Recording error occurred. Please try again.')
        setRecordingUIState('idle')
        stopAllTracks()
      }

      mediaRecorder.onstop = async () => {
        form.setValue('durationSeconds', recordingDurationMsRef.current / 1000)
        if (mediaChunksRef.current.length > 0) {
          const audioBlob = new Blob(mediaChunksRef.current, {
            type: 'audio/webm',
          })
          setRecordedAudio(audioBlob)
          const recordingId = form.getValues('recordingId')
          if (recordingId) {
            await updateRecording(recordingId, audioBlob)
          }
          setRecordingUIState('idle')
        } else {
          setError(
            'No audio data was recorded. Please try again and ensure audio is shared.'
          )
          setRecordingUIState('idle')
        }
        stopAllTracks()
      }

      await requestWakeLock()
      form.setValue('recordedAt', new Date())
      recordingDurationMsRef.current = 0
      setRecordingDurationMs(0)
      recordAnalyticsEvent('live_recording_started')
      mediaRecorder.start(1000)
      setIsRecording(true)
    } catch (error) {
      setError(
        error instanceof Error ? error.message : 'An unknown error occurred'
      )
      setRecordingUIState('idle')
      stopAllTracks()
    } finally {
      isStartingRecordingRef.current = false
    }
  }, [
    addRecording,
    form,
    offlineRecordingsEnabled,
    requestWakeLock,
    selectedDeviceId,
    setRecordedAudio,
    setRecordingUIState,
    stopAllTracks,
    updateRecording,
  ])

  const handleCountdownCancel = () => {
    stopAllTracks()
    setRecordingUIState('idle')
  }

  const {
    isStartingRecording,
    isPreparingRecording,
    startCountdown,
    handleLoadingComplete,
    handleLoadingCancel,
  } = useCountdown({
    onComplete: startRecording,
    onCancel: handleCountdownCancel,
  })

  async function handleStartRecording() {
    setError(null)
    setRecordedAudio(null)
    setRecordingUIState('starting')

    try {
      if (!navigator.mediaDevices?.getDisplayMedia) {
        throw new Error(
          'Screen capture is not supported in this browser. Please use Chrome or Edge.'
        )
      }

      const screenStream = await navigator.mediaDevices.getDisplayMedia({
        video: true,
        audio: true,
      })

      if (!screenStream.getAudioTracks().length) {
        screenStream.getTracks().forEach((track) => track.stop())
        throw new Error(
          "No audio track available from the tab. When sharing, please switch on 'Share audio' in the dialog."
        )
      }

      screenStreamRef.current = screenStream
      setStream(screenStream)
      startCountdown()
    } catch (error) {
      setRecordingUIState('idle')
      setError(
        error instanceof Error ? error.message : 'An unknown error occurred'
      )
    }
  }

  if (isStartingRecording || isPreparingRecording) {
    return (
      <RecordingLoading
        onComplete={handleLoadingComplete}
        onCancel={handleLoadingCancel}
      />
    )
  }

  if (!permissionGranted || !audioDevices.length) {
    return (
      <MicrophonePermission
        onPermissionGranted={handlePermissionGranted}
        onError={setError}
      />
    )
  }
  if (!preferredMicrophone.isReady) {
    return <GovukBody role="status">Loading microphone settings...</GovukBody>
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col space-y-4">
        {!isRecording && recordingUIState !== 'stopping' ? (
          <>
            <GovukFormGroup>
              <GovukLabel htmlFor="virtual-microphone-select">
                Choose microphone
              </GovukLabel>
              <GovukSelect
                className="w-full"
                id="virtual-microphone-select"
                value={selectedDeviceId}
                onChange={(e) => setSelectedDeviceId(e.target.value)}
                disabled={isRecording}
              >
                {audioDevices.map((device) => (
                  <option key={device.deviceId} value={device.deviceId}>
                    {device.label}
                  </option>
                ))}
              </GovukSelect>
            </GovukFormGroup>

            <div className="govuk-inset-text govuk-!-margin-top-0">
              <p className="govuk-body">
                Open your virtual meeting in another tab, then start recording
                below. When prompted to share, turn on &quot;Share audio&quot;.
              </p>
              <p className="govuk-body">
                On Windows, share your entire screen, as sharing a single
                tab&apos;s audio is not supported. On Mac, you can share just
                the meeting tab.
              </p>
              <GovukButton
                type="button"
                onClick={handleStartRecording}
                className="govuk-!-margin-bottom-0"
              >
                Start recording
              </GovukButton>
            </div>
          </>
        ) : (
          <div className="space-y-4">
            <RecordingControl
              stream={stream}
              isRecording={isRecording}
              microphoneLabel={microphoneInUse(audioDevices, micStream)}
              noMicrophone={!micStream}
              onStopRecording={() => {
                onStopRecording()
                stopRecording()
              }}
              onPauseStateChange={handlePauseStateChange}
              recordingDuration={recordingDurationMs}
            />
          </div>
        )}
      </div>
      {displayedError && (
        <p className="govuk-error-message" role="alert">
          <span className="govuk-visually-hidden">Error:</span> {displayedError}
        </p>
      )}
    </div>
  )
}

export default TabRecorder
