import type { Metadata } from 'next'
import EditTemplatePageClient from './edit-template-client'

type Props = {
  params: Promise<{ templateId: string }>
}

export const metadata: Metadata = {
  title: 'Edit template',
}

export default async function EditTemplatePage({ params }: Props) {
  const { templateId } = await params

  return <EditTemplatePageClient templateId={templateId} />
}
