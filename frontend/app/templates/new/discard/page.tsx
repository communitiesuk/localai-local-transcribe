import type { Metadata } from 'next'
import DiscardTemplatePageClient from './discard-template-page-client'

export const metadata: Metadata = {
  title: 'Discard template',
}

export default async function EditTemplatePage() {
  return <DiscardTemplatePageClient />
}
