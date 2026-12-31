import { renderHook } from '@testing-library/react'
import { useQuery } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useAuthorisedUser } from '@/hooks/use-authorised-user'
import { useUserRoles } from '@/hooks/use-user-roles'
import { UserRole } from '@/lib/utils'

vi.mock('@/lib/client/@tanstack/react-query.gen', () => ({
  getUserUsersMeGetOptions: () => ({ queryKey: ['current-user'] }),
}))

vi.mock('@tanstack/react-query', () => ({
  useQuery: vi.fn(),
}))

vi.mock('next/navigation', () => ({
  useRouter: vi.fn(),
}))

const replace = vi.fn()
const allowedRoles = [UserRole.LOCAL_AUTHORITY_ADMIN]

beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(useRouter).mockReturnValue({ replace } as never)
})

describe('useUserRoles', () => {
  it.each([
    [UserRole.LOCAL_AUTHORITY_ADMIN, true],
    [UserRole.STANDARD_USER, false],
  ])('checks the user role', (role, isAllowed) => {
    const currentUser = { roles: [role] }
    vi.mocked(useQuery).mockReturnValue({
      data: currentUser,
      isLoading: false,
      isError: false,
    } as never)

    const { result } = renderHook(() => useUserRoles(allowedRoles))

    expect(result.current).toEqual({
      currentUser,
      isAllowed,
      isLoading: false,
      isError: false,
    })
  })

  it.each([
    [true, false],
    [false, true],
  ])(
    'returns loading and error states without allowing access',
    (isLoading, isError) => {
      vi.mocked(useQuery).mockReturnValue({
        data: undefined,
        isLoading,
        isError,
      } as never)

      const { result } = renderHook(() => useUserRoles(allowedRoles))

      expect(result.current).toEqual({
        currentUser: undefined,
        isAllowed: false,
        isLoading,
        isError,
      })
    }
  )
})
