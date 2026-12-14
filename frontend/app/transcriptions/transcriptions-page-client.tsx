'use client'

import { useCallback, useRef } from 'react'
import { OfflineRecordings } from '@/components/recent-meetings/offline-recordings'
import { RecordingsSort } from '@/components/recent-meetings/recordings-sort'
import { SearchRecordings } from '@/components/recent-meetings/search-recordings'
import { UnlabelledTranscriptions } from '@/components/recent-meetings/unlabelled-transcriptions'
import { GovukHeading } from '@/components/govuk'
import { PaginatedLabelledTranscriptions } from '@/components/recent-meetings/paginated-labelled-transcriptions'

type Props = {
  offlineRecordingsEnabled: boolean
}

export function TranscriptionsPageClient({ offlineRecordingsEnabled }: Props) {
  const headingRef = useRef<HTMLHeadingElement>(null)

  const focusHeading = useCallback(() => {
    headingRef.current?.focus()
  }, [])

  return (
    <>
      <GovukHeading
        ref={headingRef}
        as="h1"
        tabIndex={-1}
        className="focus:[outline:3px_solid_transparent]"
      >
        My recordings
      </GovukHeading>

      {offlineRecordingsEnabled && <OfflineRecordings />}
      <RecordingsSort />
      <SearchRecordings />
      <UnlabelledTranscriptions />
      <PaginatedLabelledTranscriptions focusHeading={focusHeading} />
    </>
  )
}
