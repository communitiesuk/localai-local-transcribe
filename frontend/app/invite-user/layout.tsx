import { ReactNode } from 'react'
import { GovukBackLink } from '@/components/govuk'

export default function AdminAddUserLayout({
  children,
}: {
  children: ReactNode
}) {
  return (
    <div className="govuk-!-padding-top-1 govuk-!-padding-bottom-5">
      <GovukBackLink />
      {children}
    </div>
  )
}
