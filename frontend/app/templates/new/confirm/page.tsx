import type { Metadata } from 'next'
import CreateTemplateConfirmPageClient from './create-template-confirm-page'

export const metadata: Metadata = {
  title: 'Create template',
}

export default async function CreateTemplateConfirmPage() {
  return <CreateTemplateConfirmPageClient />
}
