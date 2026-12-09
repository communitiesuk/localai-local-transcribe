import type { Metadata } from 'next'
import NewTemplatePageClient from './new-template-client'

export const metadata: Metadata = {
  title: 'Create template',
}

export default function NewTemplatePage() {
  return <NewTemplatePageClient />
}
