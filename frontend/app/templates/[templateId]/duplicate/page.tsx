import type { Metadata } from 'next'
import DuplicateTemplatePageClient from './duplicate-template-page-client'

type Props = {
  params: Promise<{ templateId: string }>
}

export const metadata: Metadata = {
  title: 'Duplicate template',
}

export default async function DuplicateTemplatePage({ params }: Props) {
  const { templateId } = await params

  return <DuplicateTemplatePageClient templateId={templateId} />
}
