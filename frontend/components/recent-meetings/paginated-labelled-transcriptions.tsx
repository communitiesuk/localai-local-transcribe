'use client'

import { listLabelledTranscriptionsTranscriptionsLabelledGetOptions } from '@/lib/client/@tanstack/react-query.gen'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useRef, useEffect, useState } from 'react'
import Link from 'next/link'
import { usePathname, useRouter, useSearchParams } from 'next/navigation'
import { GovukHeading, GovukHint } from '@/components/govuk'
import {
  GovukTable,
  GovukTableBody,
  GovukTableCell,
  GovukTableHead,
  GovukTableHeaderCell,
  GovukTableRow,
} from '@/components/govuk/table'
import { GovukPagination } from '@/components/govuk/pagination'
import {
  hrefWithParams,
  recordingSearchQueryFromSearchParams,
} from '@/components/recent-meetings/search-recording-params'
import { formatRecordedDateText } from '@/lib/utils'

export const getPageNumbers = (
  currentPage: number,
  totalPages: number,
  maxPagesToShow = 5
) => {
  const pages = []
  let startPage = Math.max(1, currentPage - Math.floor(maxPagesToShow / 2))
  const endPage = Math.min(totalPages, startPage + maxPagesToShow - 1)

  if (endPage - startPage + 1 < maxPagesToShow) {
    startPage = Math.max(1, endPage - maxPagesToShow + 1)
  }

  for (let i = startPage; i <= endPage; i++) {
    pages.push(i)
  }
  return pages
}

// Dates of birth are stored as midnight timestamps; only the date part is meaningful.
// Rearranged from the string rather than via Date to avoid timezone day shifts.
export const formatDateOfBirth = (date: string | null | undefined) => {
  if (!date) return '—'
  const [year, month, day] = date.slice(0, 10).split('-')
  return `${day}/${month}/${year}`
}

type Props = {
  focusHeading: () => void
}

export const PaginatedLabelledTranscriptions = ({ focusHeading }: Props) => {
  const pathname = usePathname()
  const searchParams = useSearchParams()
  const router = useRouter()
  const currentPage = Number(searchParams.get('page')) || 1
  const pageSize = 10
  const sort = searchParams.get('sort') === 'oldest' ? 'oldest' : 'newest'
  const searchQuery = recordingSearchQueryFromSearchParams(searchParams)
  const {
    data: paginatedResponse,
    isLoading,
    isFetching,
    isPlaceholderData,
    error,
  } = useQuery({
    ...listLabelledTranscriptionsTranscriptionsLabelledGetOptions({
      query: { page: currentPage, page_size: pageSize, sort, ...searchQuery },
    }),
    refetchInterval: (query) =>
      !!query.state.data &&
      query.state.data.items?.some((t) =>
        ['awaiting_start', 'in_progress'].includes(t.status)
      )
        ? 5000
        : false,
    placeholderData: keepPreviousData,
  })

  // focus heading after search, reset, or pagination
  const searchParamsJSON = JSON.stringify({
    page: currentPage,
    search: searchQuery,
  })
  const previousSearchParamsJSON = useRef(searchParamsJSON)
  const focusPending = useRef(false)

  // announce results after search or reset
  const currentSearchJSON = JSON.stringify(searchQuery)
  const previousSearchJSON = useRef(currentSearchJSON)
  const announcementPending = useRef(false)
  const [announcement, setAnnouncement] = useState({
    search: '',
    message: '',
  })

  const transcriptions = paginatedResponse?.items || []
  const totalPages = paginatedResponse?.total_pages || 1
  const totalCount = paginatedResponse?.total_count || 0

  useEffect(() => {
    if (previousSearchParamsJSON.current !== searchParamsJSON) {
      previousSearchParamsJSON.current = searchParamsJSON
      focusPending.current = true
    }

    if (focusPending.current && !isFetching && !isPlaceholderData) {
      focusPending.current = false
      focusHeading()
    }
  }, [focusHeading, isFetching, isPlaceholderData, searchParamsJSON])

  useEffect(() => {
    if (previousSearchJSON.current !== currentSearchJSON) {
      previousSearchJSON.current = currentSearchJSON
      announcementPending.current = true
    }

    if (
      !announcementPending.current ||
      isFetching ||
      isPlaceholderData ||
      error
    ) {
      return
    }

    announcementPending.current = false

    setAnnouncement({
      search: currentSearchJSON,
      message:
        totalCount === 0
          ? 'No recordings to display'
          : `${totalCount} ${
              totalCount === 1 ? 'recording' : 'recordings'
            } found`,
    })
  }, [currentSearchJSON, error, isFetching, isPlaceholderData, totalCount])

  if (paginatedResponse && paginatedResponse.total_pages < currentPage) {
    const params = new URLSearchParams(searchParams)
    params.set('page', String(paginatedResponse.total_pages))
    router.replace(hrefWithParams(pathname, params))
  }

  const formatRecordedDate = (date: string | null | undefined) =>
    date ? (
      <div>
        {new Date(date).toLocaleDateString('en-GB')}
        <br />
        {new Date(date).toLocaleTimeString('en-GB')}
      </div>
    ) : (
      '—'
    )

  const formatRecordingIdentifier = (
    transcription: (typeof transcriptions)[number]
  ) => {
    if (transcription.client_name)
      return `with name ${transcription.client_name}`
    if (transcription.title) return `with subject label ${transcription.title}`
    if (transcription.case_id) return `with case id ${transcription.case_id}`
    return 'title unknown'
  }

  return (
    <div>
      <div role="status" className="govuk-visually-hidden">
        <span key={announcement.search}>{announcement.message}</span>
      </div>
      <GovukHeading as="h2" size="m">
        Labelled recordings
      </GovukHeading>
      <GovukHint>Total: {totalCount}</GovukHint>
      {isLoading ? (
        <div className="flex items-center justify-center py-8">
          <div className="text-gray-500">Loading recordings...</div>
        </div>
      ) : error ? (
        <div className="flex items-center justify-center py-8">
          <div className="text-red-500">
            Error loading unlabelled recordings
          </div>
        </div>
      ) : transcriptions.length === 0 ? (
        <div className="flex items-center justify-center py-8">
          <div className="text-gray-500">No recordings to display</div>
        </div>
      ) : (
        <>
          <div
            role="region"
            aria-label="Labelled recordings"
            tabIndex={0}
            className="relative overflow-x-auto focus-visible:[outline:3px_solid_var(--govuk-focus-colour)]"
          >
            <GovukTable>
              <GovukTableHead>
                <GovukTableRow>
                  <GovukTableHeaderCell>Name</GovukTableHeaderCell>
                  <GovukTableHeaderCell className="text-nowrap">
                    Case ID
                  </GovukTableHeaderCell>
                  <GovukTableHeaderCell className="govuk-!-width-one-third">
                    Subject
                  </GovukTableHeaderCell>
                  <GovukTableHeaderCell className="text-nowrap">
                    Date of birth
                  </GovukTableHeaderCell>
                  <GovukTableHeaderCell className="text-nowrap">
                    Date recorded
                  </GovukTableHeaderCell>
                  <GovukTableHeaderCell>
                    <span className={'govuk-visually-hidden'}>
                      Link to recording
                    </span>
                  </GovukTableHeaderCell>
                </GovukTableRow>
              </GovukTableHead>
              <GovukTableBody>
                {transcriptions.map((transcription) => (
                  <GovukTableRow key={transcription.id}>
                    <GovukTableCell>{transcription.client_name}</GovukTableCell>
                    <GovukTableCell>{transcription.case_id}</GovukTableCell>
                    <GovukTableCell>{transcription.title}</GovukTableCell>
                    <GovukTableCell className="whitespace-nowrap">
                      {formatDateOfBirth(transcription.client_date_of_birth)}
                    </GovukTableCell>
                    <GovukTableCell className="whitespace-nowrap">
                      {formatRecordedDate(
                        transcription.date_of_recording ??
                          transcription.created_datetime
                      )}
                    </GovukTableCell>
                    <GovukTableCell className="whitespace-nowrap">
                      <Link
                        className="govuk-link"
                        href={`/transcriptions/${transcription.id}`}
                      >
                        View
                        <span className={'govuk-visually-hidden'}>
                          {' '}
                          link to recording{' '}
                          {formatRecordingIdentifier(transcription)}, recorded
                          on{' '}
                          {formatRecordedDateText(
                            transcription.date_of_recording
                          ) ??
                            formatRecordedDateText(
                              transcription.created_datetime
                            ) ??
                            'unknown date'}
                        </span>
                      </Link>
                    </GovukTableCell>
                  </GovukTableRow>
                ))}
              </GovukTableBody>
            </GovukTable>
          </div>
          {(totalPages ?? 0) > 1 && (
            <div className="flex justify-center">
              <GovukPagination
                currentPage={currentPage}
                totalPages={totalPages!}
                getHref={(pageNumber: number) => {
                  const params = new URLSearchParams(searchParams)
                  params.set('page', String(pageNumber))
                  return hrefWithParams(pathname, params)
                }}
              />
            </div>
          )}
        </>
      )}
    </div>
  )
}
