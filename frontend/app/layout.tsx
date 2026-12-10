import Footer from '@/components/layout/footer'
import { GovukInit } from '@/components/layout/govuk-init'
import { Header } from '@/components/layout/header'
import { ServiceNav } from '@/components/layout/service-nav'
import { PhaseBanner } from '@/components/layout/phase-banner'
import { PlausibleInit } from '@/components/layout/plausible-init'
import { RouteWatcher } from '@/components/route-watcher'
import { LockNavigationProvider } from '@/hooks/use-lock-navigation-context'
import { getServerFeatureFlag } from '@/lib/feature-flags'
import { TanstackQueryProvider } from '@/providers/TanstackQueryProvider'
import { RecordingDbProvider } from '@/providers/transcription-db-provider'
import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import { Toaster } from 'sonner'
import './globals.css'
import './govuk.scss'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: {
    default: 'Local Transcribe - GOV.UK',
    template: '%s - Local Transcribe - GOV.UK',
  },
  description: 'Summaries and transcriptions',
}

export default async function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  const offlineRecordingsEnabled = await getServerFeatureFlag(
    'offline_recordings_enabled'
  )

  const appContent = (
    <div className="govuk-modal-dialogue-inert-container">
      <a
        href="#main-content"
        className="govuk-skip-link"
        data-module="govuk-skip-link"
      >
        Skip to main content
      </a>

      <Header />
      <ServiceNav />
      <div className="govuk-width-container">
        <PhaseBanner />
      </div>

      <div className="govuk-width-container">
        <main id="main-content" className="govuk-main-wrapper">
          {children}
        </main>
      </div>

      <Footer />
      <Toaster />
      <GovukInit />
      <PlausibleInit />
    </div>
  )

  return (
    <html lang="en" className={`govuk-template ${inter.className}`}>
      <body className="govuk-template__body js-enabled govuk-frontend-supported">
        <TanstackQueryProvider>
          <LockNavigationProvider>
            <RouteWatcher />
            {offlineRecordingsEnabled ? (
              <RecordingDbProvider>{appContent}</RecordingDbProvider>
            ) : (
              appContent
            )}
          </LockNavigationProvider>
        </TanstackQueryProvider>
      </body>
    </html>
  )
}
