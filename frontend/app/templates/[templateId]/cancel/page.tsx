import type { Metadata } from 'next'
import CancelTemplateEditPageClient from './cancel-edit-template-page-client'

type Props = {
  params: Promise<{ templateId: string }>
}

export const metadata: Metadata = {
  title: 'Cancel template edit',
}

export default async function CancelTemplateEditPage({ params }: Props) {
  const { templateId } = await params

  return <CancelTemplateEditPageClient templateId={templateId} />
}
