import type { Metadata } from 'next'
import { Suspense } from 'react'
import UserManagementClient from '@/components/user-management/client-page'

export const metadata: Metadata = {
  title: 'User Management',
}

export default function UserManagementPage() {
  return (
    <Suspense fallback={null}>
      <UserManagementClient />
    </Suspense>
  )
}
