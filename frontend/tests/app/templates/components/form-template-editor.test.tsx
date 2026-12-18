import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useQuery } from '@tanstack/react-query'
import { FormProvider, useForm } from 'react-hook-form'
import { beforeEach, describe, expect, vi, it } from 'vitest'

import { FormTemplateEditor } from '@/app/templates/components/form-template-editor'
import { useFeatureFlag } from '@/hooks/use-feature-flags'
import { UserRole } from '@/lib/utils'
import { TemplateData } from '@/types/templates'

vi.mock('@tanstack/react-query', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@tanstack/react-query')>()
  return { ...actual, useQuery: vi.fn() }
})

vi.mock('@/hooks/use-feature-flags', async (importOriginal) => {
  const actual =
    await importOriginal<typeof import('@/hooks/use-feature-flags')>()
  return { ...actual, useFeatureFlag: vi.fn() }
})

const mockUser = (roles: UserRole[] | undefined, isLoading = false) => {
  vi.mocked(useQuery).mockReturnValue({
    data: roles ? { roles } : undefined,
    isLoading,
    isError: false,
  } as never)
}

beforeEach(() => {
  mockUser([UserRole.STANDARD_USER])
  vi.mocked(useFeatureFlag).mockReturnValue({
    enabled: true,
    isLoading: false,
    isError: false,
  })
})

const makeQuestions = (count: number) =>
  Array.from({ length: count }, (_, index) => ({
    title: `Section ${index + 1}`,
    description: `Description ${index + 1}`,
    format_instructions: '',
    position: index,
  }))

const TestWrapper = ({
  questionCount,
  scope,
  onSubmit = () => {},
}: {
  questionCount: number
  scope?: TemplateData['scope']
  onSubmit?: (data: TemplateData) => void
}) => {
  const form = useForm<TemplateData>({
    defaultValues: {
      name: 'Template',

      content: '',
      description: 'A description',
      scope,
      type: 'form' as TemplateData['type'],
      questions: makeQuestions(questionCount),
    },
  })

  return (
    <FormProvider {...form}>
      <FormTemplateEditor
        onSubmit={onSubmit}
        actions={<button type="submit">Save template</button>}
      />
    </FormProvider>
  )
}

describe('FormTemplateEditor template scope', () => {
  it('waits for the feature flag before rendering the form', () => {
    vi.mocked(useFeatureFlag).mockReturnValue({
      enabled: false,
      isLoading: true,
      isError: false,
    })
    render(<TestWrapper questionCount={1} />)

    expect(useFeatureFlag).toHaveBeenCalledWith(
      'organisational_templates_enabled'
    )
    expect(screen.getByRole('status', { name: 'Loading' })).toBeInTheDocument()
    expect(screen.queryByLabelText('Title')).not.toBeInTheDocument()
  })

  it.each([false, true])(
    'hides scope controls when the flag is disabled',
    async (isError) => {
      const user = userEvent.setup()
      const onSubmit = vi.fn()
      mockUser([UserRole.LOCAL_AUTHORITY_ADMIN])
      vi.mocked(useFeatureFlag).mockReturnValue({
        enabled: false,
        isLoading: false,
        isError,
      })
      render(<TestWrapper questionCount={1} onSubmit={onSubmit} />)

      expect(
        screen.queryByLabelText('Template for my organisation')
      ).not.toBeInTheDocument()
      await user.click(screen.getByRole('button', { name: 'Save template' }))
      expect(onSubmit).toHaveBeenCalledTimes(1)
      expect(onSubmit.mock.calls[0][0].scope).toBeUndefined()
    }
  )

  it('preserves a selected scope if the flag is switched off', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn()
    mockUser([UserRole.LOCAL_AUTHORITY_ADMIN])
    const { rerender } = render(
      <TestWrapper questionCount={1} onSubmit={onSubmit} />
    )
    await user.click(screen.getByLabelText('Template for my organisation'))

    vi.mocked(useFeatureFlag).mockReturnValue({
      enabled: false,
      isLoading: false,
      isError: false,
    })
    rerender(<TestWrapper questionCount={1} onSubmit={onSubmit} />)
    await user.click(screen.getByRole('button', { name: 'Save template' }))

    expect(onSubmit).toHaveBeenCalledTimes(1)
    expect(onSubmit.mock.calls[0][0].scope).toBe('organisational')
  })

  it('shows a loading indicator until the user role is known', () => {
    mockUser(undefined, true)

    render(<TestWrapper questionCount={1} />)

    expect(screen.getByRole('status', { name: 'Loading' })).toBeInTheDocument()
    expect(screen.queryByLabelText('Title')).not.toBeInTheDocument()
  })

  it.each([
    [[UserRole.LOCAL_AUTHORITY_ADMIN], true],
    [[UserRole.MHCLG_SUPPORT_ADMIN], true],
    [[UserRole.STANDARD_USER], false],
    [[], false],
  ])('shows scope choices only for admin roles', (roles, visible) => {
    mockUser(roles)
    render(<TestWrapper questionCount={1} />)

    const heading = screen.queryByRole('heading', {
      name: 'Who is this template for?',
    })
    if (visible) {
      expect(heading).toBeInTheDocument()
      expect(
        screen.getByLabelText('Template for my organisation')
      ).toBeInTheDocument()
      expect(screen.getByLabelText('My own template')).toBeInTheDocument()
    } else {
      expect(heading).not.toBeInTheDocument()
      expect(
        screen.queryByLabelText('Template for my organisation')
      ).not.toBeInTheDocument()
      expect(screen.queryByLabelText('My own template')).not.toBeInTheDocument()
    }
  })

  it('allows standard users to submit without choosing a scope', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn()
    render(<TestWrapper questionCount={1} onSubmit={onSubmit} />)

    expect(
      screen.queryByRole('heading', { name: 'Who is this template for?' })
    ).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Save template' }))
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ scope: undefined }),
      expect.anything()
    )
  })

  it('requires an admin to select a scope and submits the selection', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn()
    mockUser([UserRole.LOCAL_AUTHORITY_ADMIN])
    render(<TestWrapper questionCount={1} onSubmit={onSubmit} />)

    await user.click(screen.getByRole('button', { name: 'Save template' }))
    expect(onSubmit).not.toHaveBeenCalled()
    expect(screen.getByTestId('error-summary')).toHaveTextContent(
      'Select who this template is for'
    )
    expect(
      screen.getByRole('link', { name: 'Select who this template is for' })
    ).toHaveAttribute('href', '#template-scope')

    await user.click(screen.getByLabelText('Template for my organisation'))
    await user.click(screen.getByRole('button', { name: 'Save template' }))
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ scope: 'organisational' }),
      expect.anything()
    )
  })

  it('restores a saved scope and allows changing it', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn()
    mockUser([UserRole.LOCAL_AUTHORITY_ADMIN])
    render(
      <TestWrapper
        questionCount={1}
        scope="organisational"
        onSubmit={onSubmit}
      />
    )

    expect(screen.getByLabelText('Template for my organisation')).toBeChecked()
    await user.click(screen.getByLabelText('My own template'))
    expect(
      screen.getByLabelText('Template for my organisation')
    ).not.toBeChecked()
    await user.click(screen.getByRole('button', { name: 'Save template' }))
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ scope: 'individual' }),
      expect.anything()
    )
  })
})

describe('FormTemplateEditor move focus', () => {
  it('keeps focus on the move down button after moving a section down', async () => {
    const user = userEvent.setup()
    render(<TestWrapper questionCount={3} />)

    const moveDownSection1 = screen.getByRole('button', {
      name: 'Move down - section 1',
    })
    moveDownSection1.focus()
    await user.click(moveDownSection1)

    expect(
      screen.getByRole('button', { name: 'Move down - section 2' })
    ).toHaveFocus()
  })

  it('focuses the opposite button when the moved section reaches the top', async () => {
    const user = userEvent.setup()
    render(<TestWrapper questionCount={3} />)

    const moveUpSection2 = screen.getByRole('button', {
      name: 'Move up - section 2',
    })
    moveUpSection2.focus()
    await user.click(moveUpSection2)

    // The moved section is now section 1, where "Move up" is disabled, so
    // focus should fall back to "Move down" for that same section instead.
    expect(
      screen.getByRole('button', { name: 'Move down - section 1' })
    ).toHaveFocus()
  })

  it('focuses the opposite button when the moved section reaches the bottom', async () => {
    const user = userEvent.setup()
    render(<TestWrapper questionCount={3} />)

    const moveDownSection2 = screen.getByRole('button', {
      name: 'Move down - section 2',
    })
    moveDownSection2.focus()
    await user.click(moveDownSection2)

    // The moved section is now section 3, where "Move down" is disabled, so
    // focus should fall back to "Move up" for that same section instead.
    expect(
      screen.getByRole('button', { name: 'Move up - section 3' })
    ).toHaveFocus()
  })
})

describe('FormTemplateEditor remove focus', () => {
  it('moves focus to the move button of the next section after removing', async () => {
    const user = userEvent.setup()
    render(<TestWrapper questionCount={3} />)

    const removeSection1 = screen.getByRole('button', {
      name: 'Remove section 1',
    })
    removeSection1.focus()
    await user.click(removeSection1)

    // Section 2 has shifted into position 1, where "Move up" is
    // disabled, so focus falls back to "Move down" for that section.
    expect(
      screen.getByRole('button', { name: 'Move down - section 1' })
    ).toHaveFocus()
  })

  it('moves focus to the move up button of the previous section when removing the last section', async () => {
    const user = userEvent.setup()
    render(<TestWrapper questionCount={3} />)

    const removeSection3 = screen.getByRole('button', {
      name: 'Remove section 3',
    })
    removeSection3.focus()
    await user.click(removeSection3)

    expect(
      screen.getByRole('button', { name: 'Move up - section 2' })
    ).toHaveFocus()
  })

  it('moves focus to the lone remaining section heading input when both move buttons end up disabled', async () => {
    const user = userEvent.setup()
    const { container } = render(<TestWrapper questionCount={2} />)

    const removeSection2 = screen.getByRole('button', {
      name: 'Remove section 2',
    })
    removeSection2.focus()
    await user.click(removeSection2)

    // Only one section remains, so both move buttons are disabled - focus
    // should land on that section's heading input.
    expect(container.querySelector('#section-heading-0')).toHaveFocus()
  })
})

describe('FormTemplateEditor add section focus', () => {
  it('moves focus to the new section heading field after adding a section', async () => {
    const user = userEvent.setup()
    const { container } = render(<TestWrapper questionCount={1} />)

    await user.click(screen.getByRole('button', { name: 'Add section' }))

    expect(container.querySelector('#section-heading-1')).toHaveFocus()
  })
})

describe('FormTemplateEditor announcements', () => {
  it('announces a section moving down', async () => {
    const user = userEvent.setup()
    render(<TestWrapper questionCount={3} />)

    await user.click(
      screen.getByRole('button', { name: 'Move down - section 1' })
    )

    expect(screen.getByRole('status')).toHaveTextContent(
      'Section 1 moved down to section 2 of 3'
    )
  })

  it('announces a section moving up', async () => {
    const user = userEvent.setup()
    render(<TestWrapper questionCount={3} />)

    await user.click(
      screen.getByRole('button', { name: 'Move up - section 2' })
    )

    expect(screen.getByRole('status')).toHaveTextContent(
      'Section 2 moved up to section 1 of 3'
    )
  })

  it('announces a section being removed', async () => {
    const user = userEvent.setup()
    render(<TestWrapper questionCount={3} />)

    await user.click(screen.getByRole('button', { name: 'Remove section 2' }))

    expect(screen.getByRole('status')).toHaveTextContent(
      'Section 2 removed. 2 sections remaining'
    )
  })

  it('announces a section being added', async () => {
    const user = userEvent.setup()
    render(<TestWrapper questionCount={2} />)

    await user.click(screen.getByRole('button', { name: 'Add section' }))

    expect(screen.getByRole('status')).toHaveTextContent(
      'Section 3 added. 3 sections total'
    )
  })
})
