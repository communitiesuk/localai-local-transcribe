import { TranscriptionsPageClient } from '@/app/transcriptions/transcriptions-page-client'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

vi.mock('@/components/recent-meetings/offline-recordings', () => ({
  OfflineRecordings: () => null,
}))

vi.mock('@/components/recent-meetings/recordings-sort', () => ({
  RecordingsSort: () => null,
}))

vi.mock('@/components/recent-meetings/search-recordings', () => ({
  SearchRecordings: () => null,
}))

vi.mock('@/components/recent-meetings/unlabelled-transcriptions', () => ({
  UnlabelledTranscriptions: () => null,
}))

vi.mock(
  '@/components/recent-meetings/paginated-labelled-transcriptions',
  () => ({
    PaginatedLabelledTranscriptions: ({
      focusHeading,
    }: {
      focusHeading: () => void
    }) => <button onClick={focusHeading}>Update results</button>,
  })
)

describe('<TranscriptionsPageClient />', () => {
  it('moves focus to the heading without adding it to the tab order', async () => {
    const user = userEvent.setup()

    render(<TranscriptionsPageClient offlineRecordingsEnabled={false} />)

    const heading = screen.getByRole('heading', {
      level: 1,
      name: 'My recordings',
    })
    const updateResults = screen.getByRole('button', {
      name: 'Update results',
    })

    expect(heading).toHaveAttribute('tabindex', '-1')

    await user.click(updateResults)

    expect(heading).toHaveFocus()

    await user.tab()

    expect(updateResults).toHaveFocus()
  })
})
