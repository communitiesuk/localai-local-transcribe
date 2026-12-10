import type { Metadata } from 'next'
import { PaginatedLabelledTranscriptions } from '@/components/recent-meetings/paginated-labelled-transcriptions'
import { Loader2 } from 'lucide-react'
import { Suspense } from 'react'
import { OfflineRecordings } from '@/components/recent-meetings/offline-recordings'
import { RecordingsSort } from '@/components/recent-meetings/recordings-sort'
import { UnlabelledTranscriptions } from '@/components/recent-meetings/unlabelled-transcriptions'
import { BannerNotification } from '@/components/banner-notification'
import { SearchRecordings } from '@/components/recent-meetings/search-recordings'
import { getServerFeatureFlag } from '@/lib/feature-flags'

export const metadata: Metadata = {
  title: 'Recordings',
}

export default async function TranscriptionsPage() {
  const offlineRecordingsEnabled = await getServerFeatureFlag(
    'offline_recordings_enabled'
  )

  return (
    <div>
      <BannerNotification />
      <Suspense
        fallback={
          <div className="flex w-full items-center justify-center">
            <Loader2 className="animate-spin" />
          </div>
        }
      >
        {offlineRecordingsEnabled && <OfflineRecordings />}
        <RecordingsSort />
        <SearchRecordings />
        <UnlabelledTranscriptions />
        <PaginatedLabelledTranscriptions />
      </Suspense>
    </div>
  )
}
