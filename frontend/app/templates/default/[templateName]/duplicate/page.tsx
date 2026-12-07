import type { Metadata } from 'next'
import DuplicateDefaultTemplatePage from './duplicate-default-template-page-client'

type Props = {
  params: Promise<{ templateName: string }>
}

export const metadata: Metadata = {
  title: 'Edit template',
}

export default async function EditTemplatePage({ params }: Props) {
  const { templateName } = await params

  return <DuplicateDefaultTemplatePage templateName={templateName} />
}
