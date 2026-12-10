import type { Metadata } from 'next'
import SaveTemplatePageClient from './save-template-page-client'

type Props = {
  params: Promise<{ templateId: string }>
}

export const metadata: Metadata = {
  title: 'Save template',
}

export default async function SaveTemplatePage({ params }: Props) {
  const { templateId } = await params

  return <SaveTemplatePageClient templateId={templateId} />
}
