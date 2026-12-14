import type { Metadata } from 'next'
import DuplicateDefaultTemplatePageClient from './duplicate-default-template-page-client'

type Props = {
  params: Promise<{ templateName: string }>
}

export const metadata: Metadata = {
  title: 'Duplicate template',
}

export default async function DuplicateDefaultTemplatePage({ params }: Props) {
  const { templateName } = await params

  return <DuplicateDefaultTemplatePageClient templateName={templateName} />
}
