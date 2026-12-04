import type { Metadata } from 'next'
import DeleteTranscriptionPageClient from './delete-transcription-page-client'

export const metadata: Metadata = {
  title: 'Delete recording',
}

export default async function DeleteTranscriptionPage({
  params,
}: {
  params: Promise<{ transcriptionId: string }>
}) {
  const { transcriptionId } = await params

  return <DeleteTranscriptionPageClient transcriptionId={transcriptionId} />
}
