import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { FormProvider, useForm } from 'react-hook-form'
import { describe, expect, it } from 'vitest'

import { FormTemplateEditor } from '@/app/templates/components/form-template-editor'
import { TemplateData } from '@/types/templates'

const makeQuestions = (count: number) =>
  Array.from({ length: count }, (_, index) => ({
    title: `Section ${index + 1}`,
    description: `Description ${index + 1}`,
    format_instructions: '',
    position: index,
  }))

const TestWrapper = ({ questionCount }: { questionCount: number }) => {
  const form = useForm<TemplateData>({
    defaultValues: {
      name: 'Template',
      content: '',
      description: 'A description',
      type: 'form' as TemplateData['type'],
      questions: makeQuestions(questionCount),
    },
  })

  return (
    <FormProvider {...form}>
      <FormTemplateEditor onSubmit={() => {}} actions={null} />
    </FormProvider>
  )
}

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
