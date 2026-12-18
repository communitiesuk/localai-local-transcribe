import { useUserRoles } from '@/hooks/use-user-roles'
import { UserRole } from '@/lib/utils'
import { useRouter } from 'next/navigation'
import { useEffect } from 'react'

export function useAuthorisedUser(allowedRoles: UserRole[]) {
  const router = useRouter()

  const { currentUser, isAllowed, isLoading, isError } =
    useUserRoles(allowedRoles)

  useEffect(() => {
    if (currentUser && !isAllowed) {
      router.replace('/unauthorised')
    }
  }, [currentUser, isAllowed, router])

  return {
    currentUser,
    isAllowed,
    isLoading,
    isError,
  }
}
