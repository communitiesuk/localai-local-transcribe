import { TemplatesBackLink } from '@/app/templates/components/templates-back-link'
import type { Metadata } from 'next'
import { ReactNode } from 'react'

export const metadata: Metadata = {
  title: 'Manage templates',
}

export default async function TemplatesLayout({
  children,
}: {
  children: ReactNode
}) {
  return (
    <div className="p-6 pt-1">
      <TemplatesBackLink />
      {children}
    </div>
  )
}
