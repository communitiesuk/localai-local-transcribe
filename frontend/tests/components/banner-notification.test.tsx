import { render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, beforeEach, vi } from 'vitest'
import {
  BannerNotification,
  useClearDisplayedBannerOnRouteChange,
} from '@/components/banner-notification'
import { useBannerStore } from '@/stores/use-banner-store'

let pathname = '/user-management'

vi.mock('next/navigation', () => ({
  usePathname: () => pathname,
}))

function TestRouteChangeBannerCleanup() {
  useClearDisplayedBannerOnRouteChange()
  return null
}

describe('<BannerNotification />', () => {
  beforeEach(() => {
    pathname = '/user-management'
    useBannerStore.getState().clearBanner()
    Element.prototype.scrollIntoView = vi.fn()
  })

  it('keeps a banner available across remounts', () => {
    useBannerStore.getState().setBanner({
      variant: 'success',
      title: 'Approved domains updated',
      message: 'Successfully updated approved domains',
    })

    const { unmount } = render(<BannerNotification />)
    expect(screen.getByText('Approved domains updated')).toBeInTheDocument()

    unmount()
    render(<BannerNotification />)

    expect(screen.getByText('Approved domains updated')).toBeInTheDocument()
    expect(
      screen.getByText('Successfully updated approved domains')
    ).toBeInTheDocument()
  })

  it('clears a banner after navigating away from the path that displayed it', async () => {
    useBannerStore.getState().setBanner({
      variant: 'success',
      title: 'Approved domains updated',
      message: 'Successfully updated approved domains',
    })

    const { unmount } = render(<BannerNotification />)
    expect(screen.getByText('Approved domains updated')).toBeInTheDocument()

    unmount()
    pathname = '/templates'
    render(<BannerNotification />)

    expect(
      screen.queryByText('Approved domains updated')
    ).not.toBeInTheDocument()
    await waitFor(() => {
      expect(useBannerStore.getState().banner).toBeNull()
    })
  })

  it('renders the message and its link inside the notification banner heading', () => {
    useBannerStore.getState().setBanner({
      variant: 'success',
      title: 'Success',
      message: 'Recording saved - ',
      link: { text: 'click to view', href: '/transcriptions/1' },
    })

    const { container } = render(<BannerNotification />)

    const heading = container.querySelector(
      '.govuk-notification-banner__heading'
    )
    expect(heading).toHaveTextContent('Recording saved - click to view')
    expect(screen.getByRole('link', { name: 'click to view' })).toHaveClass(
      'govuk-notification-banner__link'
    )
  })

  it('clears a displayed banner when navigating to a route without a banner notification', async () => {
    useBannerStore.getState().setBanner({
      variant: 'success',
      title: 'Approved domains updated',
      message: 'Successfully updated approved domains',
    })

    const { unmount } = render(<BannerNotification />)
    expect(screen.getByText('Approved domains updated')).toBeInTheDocument()

    unmount()
    pathname = '/route-without-banner-notification'
    render(<TestRouteChangeBannerCleanup />)

    await waitFor(() => {
      expect(useBannerStore.getState().banner).toBeNull()
    })
  })
})
