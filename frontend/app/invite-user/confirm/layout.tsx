import React, { Suspense, ReactNode } from 'react'

export default function InviteUserConfirmLayout({
  children,
}: {
  children: ReactNode
}) {
  return (
    <div className="govuk-!-padding-top-1 govuk-!-padding-bottom-5">
      <Suspense fallback={<div>Loading…</div>}>{children}</Suspense>
    </div>
  )
}
