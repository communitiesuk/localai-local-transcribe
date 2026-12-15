import type { Metadata } from 'next'
import CreateTemplateConfirmPageClient from './create-template-confirm-page'

export const metadata: Metadata = {
  title: 'Confirm template creation',
}

export default async function CreateTemplateConfirmPage() {
  return <CreateTemplateConfirmPageClient />
}
