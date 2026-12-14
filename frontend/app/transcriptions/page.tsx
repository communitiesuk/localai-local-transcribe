import type { Metadata } from 'next'
import { Loader2 } from 'lucide-react'
import { Suspense } from 'react'
import { TranscriptionsPageClient } from './transcriptions-page-client'
import { BannerNotification } from '@/components/banner-notification'
import { getServerFeatureFlag } from '@/lib/feature-flags'

export const metadata: Metadata = {
  title: 'My recordings',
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
        <TranscriptionsPageClient
          offlineRecordingsEnabled={offlineRecordingsEnabled}
        />
      </Suspense>
    </div>
  )
}
