import { render } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

vi.mock('next/font/google', () => ({
  Inter: () => ({ className: 'inter' }),
}))
vi.mock('@/app/globals.css', () => ({}))
vi.mock('@/app/govuk.scss', () => ({}))
vi.mock('next/navigation', () => ({
  usePathname: () => '/',
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  useSearchParams: () => new URLSearchParams(),
}))

const { default: RootLayout } = await import('@/app/layout')

describe('<RootLayout />', () => {
  it('keeps the skip link inside the container that modals make inert', () => {
    const { container } = render(<RootLayout>{null}</RootLayout>)
    const inertContainer = container.querySelector(
      '.govuk-modal-dialogue-inert-container'
    )
    expect(inertContainer?.querySelector('.govuk-skip-link')).not.toBeNull()
  })
})
