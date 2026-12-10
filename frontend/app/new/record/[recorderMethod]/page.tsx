import type { Metadata } from 'next'
import RecordPage from './record-page-client'

export const metadata: Metadata = {
  title: 'Record',
}

export default function SettingsPage() {
  return <RecordPage />
}
