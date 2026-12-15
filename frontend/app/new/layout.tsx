import { ReactNode } from 'react'

export default function NewLayout({ children }: { children: ReactNode }) {
  return (
    <div className="govuk-!-padding-top-1 govuk-!-padding-bottom-1">
      {children}
    </div>
  )
}
