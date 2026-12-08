import type { Metadata } from 'next'
import TranscriptionLoadingPageClient from './transcription-loading-page-client'

export const metadata: Metadata = {
  title: 'Uploading',
}

export default async function AddRecordingMetadataPage() {
  return <TranscriptionLoadingPageClient />
}
