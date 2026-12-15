import { ReactNode } from 'react'
import { TranscriptionBackLink } from '@/app/transcriptions/[transcriptionId]/components/transcription-back-link'
import type { TranscriptionGetResponse } from '@/lib/client'
import type { Metadata } from 'next'
import { headers } from 'next/headers'

type Props = {
  children: ReactNode
  params: Promise<{ transcriptionId: string }>
}

async function getTranscription(
  transcriptionId: string
): Promise<TranscriptionGetResponse | null> {
  const token = (await headers()).get('x-amzn-oidc-data')

  const response = await fetch(
    `${process.env.BACKEND_HOST}/transcriptions/${transcriptionId}`,
    {
      headers: token ? { 'x-amzn-oidc-data': token } : undefined,
    }
  )

  if (response.status === 404 || response.status === 422) {
    return null
  }

  if (!response.ok) {
    throw new Error(`Failed to get transcription: ${response.status}`)
  }

  return response.json()
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { transcriptionId } = await params
  const transcription = await getTranscription(transcriptionId)
  if (!transcription) {
    return { title: 'Recording' }
  }

  const date = transcription.date_of_recording ?? transcription.created_datetime

  return {
    title: new Date(date).toLocaleDateString('en-GB'),
  }
}

export default function TranscriptionLayout({
  children,
}: {
  children: ReactNode
}) {
  return (
    <div>
      <TranscriptionBackLink />
      {children}
    </div>
  )
}
