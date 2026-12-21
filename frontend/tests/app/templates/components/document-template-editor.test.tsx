import { DocumentTemplateEditor } from '@/app/templates/components/document-template-editor'
import { TemplateData } from '@/types/templates'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { FormProvider, useForm } from 'react-hook-form'
import { beforeAll, describe, expect, it } from 'vitest'

beforeAll(() => {
  const rect = () => new DOMRect(0, 0, 0, 0)
  const rects = () => [rect()] as unknown as DOMRectList
  Range.prototype.getClientRects = rects
  Range.prototype.getBoundingClientRect = rect
  Element.prototype.getClientRects = rects
})

const Harness = () => {
  const form = useForm<TemplateData>({
    defaultValues: {
      name: 'A template',
      description: 'A description',
      heading: '',
      content: '<p>Some content</p>',
      type: 'document',
      questions: null,
    },
  })

  return (
    <FormProvider {...form}>
      <DocumentTemplateEditor onSubmit={() => {}} actions={null} />
    </FormProvider>
  )
}

const editorContent = () =>
  screen
    .getByTestId('template-content-editor')
    .querySelector('[contenteditable]')

describe('<DocumentTemplateEditor />', () => {
  it('lets the keyboard reach the toolbar before the editor content', async () => {
    const user = userEvent.setup()
    render(<Harness />)

    const headingInput = await screen.findByLabelText(
      'Template heading (optional)'
    )
    const boldButton = screen.getByRole('button', { name: 'Bold' })

    headingInput.focus()
    await user.tab()

    expect(boldButton).toHaveFocus()
  })

  it('applies a format from the toolbar with the keyboard alone', async () => {
    const user = userEvent.setup()
    render(<Harness />)

    const headingInput = await screen.findByLabelText(
      'Template heading (optional)'
    )
    const strikethroughButton = screen.getByRole('button', {
      name: 'Strikethrough',
    })

    headingInput.focus()
    await user.tab()
    await user.tab()
    await user.tab()

    expect(strikethroughButton).toHaveFocus()

    await user.keyboard('{Enter}')

    await waitFor(() => {
      expect(strikethroughButton).toHaveAttribute('aria-pressed', 'true')
    })

    // Tiptap focuses the editor on the next animation frame, not synchronously.
    await waitFor(() => {
      expect(editorContent()).toHaveFocus()
    })
  })

  it('lets the keyboard reach the toolbar from the editor content', async () => {
    const user = userEvent.setup()
    render(<Harness />)

    const numberedListButton = await screen.findByRole('button', {
      name: 'Numbered list',
    })
    const content = editorContent() as HTMLElement

    content.focus()
    await user.tab({ shift: true })

    expect(numberedListButton).toHaveFocus()
  })

  it('moves focus into the editor content when the wrapper itself is focused', async () => {
    render(<Harness />)

    await screen.findByRole('button', { name: 'Bold' })
    const wrapper = screen
      .getByTestId('template-content-editor')
      .closest('#template-content') as HTMLElement

    wrapper.focus()

    await waitFor(() => {
      expect(editorContent()).toHaveFocus()
    })
  })
})
