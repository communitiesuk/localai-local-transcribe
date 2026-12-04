import { Metadata } from 'next'
import { AudioUploadForm } from '@/components/audio/AudioUploadForm'
import { GovukBackLink } from '@/components/govuk'

export const metadata: Metadata = {
  title: 'Uplaod a file',
}

export default function Upload() {
  return (
    <div>
      <GovukBackLink href="/" />
      <h1 className="govuk-heading-xl">Upload a file</h1>
      <AudioUploadForm />
    </div>
  )
}
