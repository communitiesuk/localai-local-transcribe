import type { Metadata } from 'next'
import UserPageDeleteClient from './user-page-delete-client'

export const metadata: Metadata = {
  title: 'Delete user account',
}

export default async function DeleteTranscriptionPage({
  params,
}: {
  params: Promise<{ userId: string }>
}) {
  const { userId } = await params

  return <UserPageDeleteClient userId={userId} />
}
