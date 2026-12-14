import { ReactNode } from 'react'

export default function TranscriptionsLayout({
  children,
}: {
  children: ReactNode
}) {
  return (
    <div className="govuk-!-padding-top-5 govuk-!-padding-bottom-5">
      {children}
    </div>
  )
}
