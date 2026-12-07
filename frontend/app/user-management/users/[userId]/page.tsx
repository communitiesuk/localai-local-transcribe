import type { Metadata } from 'next'
import UserPageClient from './user-page-client'

export const metadata: Metadata = {
  title: 'Edit user permissions',
}

export default async function DeleteTranscriptionPage({
  params,
}: {
  params: Promise<{ userId: string }>
}) {
  const { userId } = await params

  return <UserPageClient userId={userId} />
}
