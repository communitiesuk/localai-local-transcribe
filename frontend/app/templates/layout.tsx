import { TemplatesBackLink } from '@/app/templates/components/templates-back-link'
import { ReactNode } from 'react'

export default async function TemplatesLayout({
  children,
}: {
  children: ReactNode
}) {
  return (
    <div className="govuk-!-padding-top-1 govuk-!-padding-bottom-5">
      <TemplatesBackLink />
      {children}
    </div>
  )
}
