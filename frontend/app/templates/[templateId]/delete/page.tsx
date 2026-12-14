import type { Metadata } from 'next'
import DeleteTemplatePageClient from './delete-template-page-client'

type Props = {
  params: Promise<{ templateId: string }>
}

export const metadata: Metadata = {
  title: 'Delete template',
}

export default async function DeleteTemplatePage({ params }: Props) {
  const { templateId } = await params

  return <DeleteTemplatePageClient templateId={templateId} />
}
