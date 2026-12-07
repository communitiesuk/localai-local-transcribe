import type { Metadata } from 'next'
import AddRecordingMetadataPageClient from './add-recording-metadata-page-client'

type Props = {
  params: Promise<{ transcriptionId: string }>
}

export const metadata: Metadata = {
  title: 'Add details',
}

export default async function AddRecordingMetadataPage({ params }: Props) {
  const { transcriptionId } = await params

  return (
    <AddRecordingMetadataPageClient transcriptionId={transcriptionId} />
  )
}
