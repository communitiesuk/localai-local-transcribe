import { getUserUsersMeGetOptions } from '@/lib/client/@tanstack/react-query.gen'
import { UserRole, hasAnyRole } from '@/lib/utils'
import { useQuery } from '@tanstack/react-query'

export function useUserRoles(allowedRoles: UserRole[]) {
  const {
    data: currentUser,
    isLoading,
    isError,
  } = useQuery(getUserUsersMeGetOptions())

  return {
    currentUser,
    isAllowed: hasAnyRole(currentUser?.roles, allowedRoles),
    isLoading,
    isError,
  }
}
