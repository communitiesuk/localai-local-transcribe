import { PaginatedLabelledTranscriptions } from '@/components/recent-meetings/paginated-labelled-transcriptions'
import { render, screen } from '@testing-library/react'
import { useQuery } from '@tanstack/react-query'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const useSearchParams = vi.hoisted(() => vi.fn())
const focusHeading = vi.fn()

vi.mock('next/navigation', () => ({
  usePathname: () => '/my-recordings',
  useSearchParams: useSearchParams,
  useRouter: () => ({ replace: vi.fn(), push: vi.fn() }),
}))

vi.mock('@/lib/client/@tanstack/react-query.gen', () => ({
  listLabelledTranscriptionsTranscriptionsLabelledGetOptions: () => ({
    queryKey: ['labelled-transcriptions'],
  }),
}))

vi.mock('@tanstack/react-query', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@tanstack/react-query')>()
  return { ...actual, useQuery: vi.fn() }
})

const longValue = 'A'.repeat(200)

const transcription = {
  id: 'transcription-1',
  client_name: longValue,
  case_id: longValue,
  title: longValue,
  client_date_of_birth: '1990-01-01',
  date_of_recording: '2026-01-02T09:30:00Z',
  created_datetime: '2026-01-02T09:30:00Z',
  status: 'completed',
}

type QueryMockOptions = {
  items?: (typeof transcription)[]
  totalCount?: number
  isFetching?: boolean
  isPlaceholderData?: boolean
}

const mockQueryResult = ({
  items = [transcription],
  totalCount = 1,
  isFetching = false,
  isPlaceholderData = false,
}: QueryMockOptions = {}) => {
  vi.mocked(useQuery).mockReturnValue({
    data: {
      items,
      total_pages: 1,
      total_count: totalCount,
    },
    isLoading: false,
    isFetching,
    isPlaceholderData,
    error: null,
  } as unknown as ReturnType<typeof useQuery>)
}

const setSearchParams = (params = '') => {
  useSearchParams.mockReturnValue(new URLSearchParams(params))
}

beforeEach(() => {
  vi.clearAllMocks()
  setSearchParams()
  mockQueryResult()
})

const renderComponent = () =>
  render(<PaginatedLabelledTranscriptions focusHeading={focusHeading} />)

describe('<PaginatedLabelledTranscriptions />', () => {
  it('puts the table in a scrollable region a keyboard user can reach', () => {
    renderComponent()

    const region = screen.getByRole('region', { name: 'Labelled recordings' })

    expect(region).toHaveClass('overflow-x-auto')
    expect(region).toHaveAttribute('tabindex', '0')
    expect(region).toContainElement(screen.getByRole('table'))
  })

  it('positions the scrollable region so visually hidden cell content cannot escape it', () => {
    renderComponent()

    expect(
      screen.getByRole('region', { name: 'Labelled recordings' })
    ).toHaveClass('relative')
  })

  it('gives the scrollable region a visible focus state', () => {
    renderComponent()

    expect(
      screen.getByRole('region', { name: 'Labelled recordings' })
    ).toHaveClass('focus-visible:[outline:3px_solid_var(--govuk-focus-colour)]')
  })

  it('still shows long client names, case IDs and subjects in full', () => {
    renderComponent()

    expect(screen.getAllByText(longValue)).toHaveLength(3)
  })

  it.each([
    ['search', '', 'subject=test'],
    ['reset', 'subject=test', ''],
    ['pagination', '', 'page=2'],
  ])('focuses the heading after %s', (_, initialParams, updatedParams) => {
    useSearchParams.mockReturnValue(new URLSearchParams(initialParams))
    const { rerender } = renderComponent()

    useSearchParams.mockReturnValue(new URLSearchParams(updatedParams))
    rerender(<PaginatedLabelledTranscriptions focusHeading={focusHeading} />)

    expect(focusHeading).toHaveBeenCalledOnce()
  })

  it.each([
    ['search', '', 'subject=test', 2, '2 recordings found'],
    ['reset', 'subject=test', '', 0, 'No recordings to display'],
  ])(
    'announces results after %s',
    (_, initialParams, updatedParams, totalCount, expectedMessage) => {
      setSearchParams(initialParams)
      const { rerender } = renderComponent()

      setSearchParams(updatedParams)
      mockQueryResult({
        items: totalCount === 0 ? [] : [transcription],
        totalCount,
      })

      rerender(<PaginatedLabelledTranscriptions focusHeading={focusHeading} />)

      expect(screen.getByRole('status')).toHaveTextContent(expectedMessage)
    }
  )
})
