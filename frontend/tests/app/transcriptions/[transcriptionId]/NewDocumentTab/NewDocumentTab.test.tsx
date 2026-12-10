import { render, screen, fireEvent, within } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { NewDocumentTab } from '@/app/transcriptions/[transcriptionId]/NewDocumentTab/NewDocumentTab'
import type { TranscriptionGetResponse } from '@/lib/client'

const setBannerMock = vi.hoisted(() => vi.fn())
vi.mock('@/stores/use-banner-store', () => ({
  useBannerStore: (selector?: (s: { setBanner: unknown }) => unknown) =>
    selector
      ? selector({ setBanner: setBannerMock })
      : { setBanner: setBannerMock },
}))

vi.mock('@/lib/client/@tanstack/react-query.gen', () => ({
  getTemplatesTemplatesGetOptions: () => ({ queryKey: ['default-templates'] }),
  getUserTemplatesUserTemplatesGetOptions: () => ({ queryKey: ['templates'] }),
  listMinuteVersionsMinutesMinuteIdVersionsGetOptions: () => ({
    queryKey: ['versions'],
  }),
  listMinuteVersionsMinutesMinuteIdVersionsGetQueryKey: () => ['versions'],
  getGuardrailWarningMinuteVersionsMinuteVersionIdGuardrailsGetOptions: () => ({
    queryKey: ['guardrail-warning'],
  }),
  getMinuteMinutesMinutesIdGetOptions: () => ({
    queryKey: ['minute'],
  }),
  listMinutesForTranscriptionTranscriptionTranscriptionIdMinutesGetQueryKey:
    () => ['minutes'],
  createMinuteTranscriptionTranscriptionIdMinutesPostMutation: () => ({
    mutationKey: ['create-minute'],
  }),
  deleteMinuteVersionMinuteVersionsMinuteVersionIdDeleteMutation: () => ({
    mutationKey: ['delete-minute-version'],
  }),
  createMinuteVersionMinutesMinuteIdVersionsPostMutation: () => ({
    mutationKey: ['create-minute-version'],
  }),
  recordSummaryInteractionEventMinuteVersionsMinuteVersionIdAnalyticsEventsPostMutation:
    () => ({
      mutationKey: ['record-summary-interaction'],
    }),
}))

vi.mock('@tanstack/react-query', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@tanstack/react-query')>()
  return {
    ...actual,
    useQuery: vi.fn(),
    useMutation: vi.fn(),
    useQueryClient: vi.fn(),
  }
})

const transcription = { id: 'transcription-1' } as TranscriptionGetResponse

const defaultTemplates = [
  {
    id: 'default-default-meeting-summary',
    name: 'Default meeting summary',
    description: 'Standard default meeting summary',
    category: 'Common',
    agenda_usage: 'optional',
  },
]

const templates = [
  { id: 't1', name: 'General summary', description: 'Standard summary' },
  { id: 't2', name: 'Triage assessment', description: 'Standardised form' },
]

const configureQueries = (
  overrides: {
    defaultTemplates?: unknown
    templates?: unknown
    versions?: unknown
    minute?: unknown
    useDisabledQueryData?: boolean
  } = {}
) => {
  const defaultTemplatesResult = overrides.defaultTemplates ?? {
    data: defaultTemplates,
    isLoading: false,
    isError: false,
    refetch: vi.fn(),
  }
  const templatesResult = overrides.templates ?? {
    data: templates,
    isLoading: false,
    isError: false,
    refetch: vi.fn(),
  }
  const versionsResult = overrides.versions ?? { data: [] }
  const minuteResult = overrides.minute ?? {
    data: {
      id: '1',
      transcription_id: '1',
    },
  }

  const queryKeyToResponse = (key: string, enabled = true) => {
    switch (key) {
      case 'default-templates':
        return defaultTemplatesResult
      case 'versions':
        if (!enabled && !overrides.useDisabledQueryData) return { data: [] }
        return versionsResult
      case 'templates':
        return templatesResult
      case 'minute':
        if (!enabled && !overrides.useDisabledQueryData) return { data: null }
        return minuteResult
      case 'guardrail-warning':
        return { data: { message: null } }
    }
    return undefined
  }
  vi.mocked(useQuery).mockImplementation(((opts: {
    queryKey?: unknown[]
    enabled?: boolean
  }) =>
    queryKeyToResponse(
      opts?.queryKey?.[0] as string,
      opts?.enabled
    )) as unknown as typeof useQuery)
}

const mutateMock = vi.fn()

const renderTab = (
  props: Partial<React.ComponentProps<typeof NewDocumentTab>> = {}
) =>
  render(
    <NewDocumentTab
      transcription={transcription}
      onCancel={vi.fn()}
      onCreated={vi.fn()}
      onFailedResultRemoved={vi.fn()}
      {...props}
    />
  )

const selectAndCreate = () => {
  fireEvent.click(screen.getByRole('radio', { name: /General summary/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Create' }))
}

beforeEach(() => {
  vi.clearAllMocks()
  configureQueries()
  vi.mocked(useMutation).mockReturnValue({
    mutate: mutateMock,
    isPending: false,
  } as unknown as ReturnType<typeof useMutation>)
  vi.mocked(useQueryClient).mockReturnValue({
    invalidateQueries: vi.fn(),
  } as unknown as ReturnType<typeof useQueryClient>)
})

describe('<NewDocumentTab />', () => {
  it('groups the radios under the heading and links the help text to the group', () => {
    renderTab()

    const group = screen.getByRole('group', {
      name: 'Choose a document template',
    })

    expect(group).toHaveAccessibleDescription(
      'Choose a template style for your conversation'
    )
    expect(
      within(group).getByRole('radio', { name: /General summary/ })
    ).toBeInTheDocument()
  })

  it('keeps the radios separate when two new document tabs are open', () => {
    renderTab()
    renderTab()

    const [first, second] = screen.getAllByRole('radio', {
      name: /General summary/,
    })

    expect(first.getAttribute('name')).not.toBe(second.getAttribute('name'))
    expect(first.id).not.toBe(second.id)
  })

  it('renders the template chooser with heading, help text and the templates', () => {
    renderTab()
    expect(
      screen.getByRole('heading', { name: 'Choose a document template' })
    ).toBeInTheDocument()
    expect(
      screen.getByText('Choose a template style for your conversation')
    ).toBeInTheDocument()
    expect(
      screen.getByRole('radio', { name: /Default meeting summary/ })
    ).toBeInTheDocument()
    expect(
      screen.getByRole('radio', { name: /General summary/ })
    ).toBeInTheDocument()
    expect(
      screen.getByRole('radio', { name: /Triage assessment/ })
    ).toBeInTheDocument()
  })

  it('disables Create until a template is selected', () => {
    renderTab()
    expect(screen.getByRole('button', { name: 'Create' })).toBeDisabled()
    fireEvent.click(screen.getByRole('radio', { name: /General summary/ }))
    expect(screen.getByRole('button', { name: 'Create' })).toBeEnabled()
  })

  it('calls onCancel when Cancel is clicked', () => {
    const onCancel = vi.fn()
    renderTab({ onCancel })
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(onCancel).toHaveBeenCalledOnce()
  })

  it('shows an error with a retry action when templates fail to load', () => {
    const refetchDefaultTemplates = vi.fn()
    const refetchUserTemplates = vi.fn()
    configureQueries({
      defaultTemplates: {
        data: undefined,
        isLoading: false,
        isError: true,
        refetch: refetchDefaultTemplates,
      },
      templates: {
        data: templates,
        isLoading: false,
        isError: false,
        refetch: refetchUserTemplates,
      },
    })
    renderTab()
    expect(
      screen.getByText('Something went wrong fetching your templates.')
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(refetchDefaultTemplates).toHaveBeenCalledOnce()
    expect(refetchUserTemplates).toHaveBeenCalledOnce()
  })

  it('does not render the chooser while templates are loading', () => {
    configureQueries({
      templates: {
        data: undefined,
        isLoading: true,
        isError: false,
        refetch: vi.fn(),
      },
    })
    renderTab()
    expect(
      screen.queryByRole('heading', { name: 'Choose a document template' })
    ).not.toBeInTheDocument()
  })

  it('creates the minute and shows the creating spinner while generating', () => {
    mutateMock.mockImplementation((_vars, opts) =>
      opts?.onSuccess?.({ minute_id: 'm1' }, _vars, undefined)
    )
    configureQueries({ versions: { data: [{ status: 'in_progress' }] } })
    renderTab()

    selectAndCreate()

    expect(mutateMock).toHaveBeenCalledWith(
      {
        path: { transcription_id: 'transcription-1' },
        body: { template_name: 'General summary', template_id: 't1' },
      },
      expect.anything()
    )
    expect(screen.getByText('Creating ‘General summary’…')).toBeInTheDocument()
  })

  it('creates a minute from a default template without a template id', () => {
    mutateMock.mockImplementation((_vars, opts) =>
      opts?.onSuccess?.({ minute_id: 'm1' }, _vars, undefined)
    )
    renderTab()

    fireEvent.click(
      screen.getByRole('radio', { name: /Default meeting summary/ })
    )
    fireEvent.click(screen.getByRole('button', { name: 'Create' }))

    expect(mutateMock).toHaveBeenCalledWith(
      {
        path: { transcription_id: 'transcription-1' },
        body: {
          template_name: 'Default meeting summary',
          template_id: null,
        },
      },
      expect.anything()
    )
  })

  it('renames the tab and shows the document view when generation completes', () => {
    mutateMock.mockImplementation((_vars, opts) =>
      opts?.onSuccess?.({ minute_id: 'm1' }, _vars, undefined)
    )
    configureQueries({
      versions: {
        data: [
          {
            status: 'completed',
            created_datetime: '2024-01-01T00:00:00Z',
            html_content: 'Generated version content',
          },
        ],
      },
    })
    const onCreated = vi.fn()
    renderTab({ onCreated })

    selectAndCreate()

    expect(onCreated).toHaveBeenCalledWith('General summary')
    expect(screen.getByText('Generated version content')).toBeInTheDocument()
  })

  it('shows the standard failed document state when generation fails', () => {
    const onCreated = vi.fn()
    mutateMock.mockImplementation((_vars, opts) =>
      opts?.onSuccess?.({ minute_id: 'm1' }, _vars, undefined)
    )
    configureQueries({ versions: { data: [{ id: 'v1', status: 'failed' }] } })
    renderTab({ onCreated })

    selectAndCreate()

    expect(onCreated).not.toHaveBeenCalled()
    expect(screen.getByText('There is a problem')).toBeInTheDocument()
    expect(
      screen.getByText(
        'There was a problem processing your request. Create a new document to try again.'
      )
    ).toBeInTheDocument()
    expect(
      screen.queryByRole('heading', { name: 'Document generation failed' })
    ).not.toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'Try again' })
    ).not.toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Remove failed document' })
    ).toBeInTheDocument()
  })

  it('shows an error banner when the create request fails', () => {
    mutateMock.mockImplementation((_vars, opts) =>
      opts?.onError?.(new Error('boom'), _vars, undefined)
    )
    renderTab()

    selectAndCreate()

    expect(setBannerMock).toHaveBeenCalledWith(
      expect.objectContaining({ variant: 'important' })
    )
    expect(
      screen.getByRole('heading', { name: 'Choose a document template' })
    ).toBeInTheDocument()
  })

  it('reports it is busy while the chooser is open', () => {
    const onActivityChange = vi.fn()
    renderTab({ onActivityChange })
    expect(onActivityChange).toHaveBeenLastCalledWith(true)
  })

  it('reports it is no longer busy when generation fails', () => {
    mutateMock.mockImplementation((_vars, opts) =>
      opts?.onSuccess?.({ minute_id: 'm1' }, _vars, undefined)
    )
    configureQueries({ versions: { data: [{ status: 'failed' }] } })
    const onActivityChange = vi.fn()
    renderTab({ onActivityChange })

    selectAndCreate()

    expect(onActivityChange).toHaveBeenLastCalledWith(false)
  })

  it('shows the document view from the created minute id when generation completes', () => {
    mutateMock.mockImplementation((_vars, opts) =>
      opts?.onSuccess?.({ minute_id: 'm1' }, _vars, undefined)
    )
    configureQueries({
      versions: {
        data: [
          { status: 'completed', html_content: 'Generated version content' },
        ],
      },
    })
    const onActivityChange = vi.fn()
    renderTab({ onActivityChange })

    selectAndCreate()

    expect(
      screen.queryByText('Creating ‘General summary’…')
    ).not.toBeInTheDocument()
    expect(
      screen.queryByRole('heading', { name: 'Choose a document template' })
    ).not.toBeInTheDocument()
    expect(screen.getByText('Generated version content')).toBeInTheDocument()
    expect(vi.mocked(useQuery)).not.toHaveBeenCalledWith(
      expect.objectContaining({ queryKey: ['minute'] })
    )
    expect(onActivityChange).toHaveBeenLastCalledWith(false)
  })

  it('shows the failed document state from the created minute id when generation fails', () => {
    mutateMock.mockImplementation((_vars, opts) =>
      opts?.onSuccess?.({ minute_id: 'm1' }, _vars, undefined)
    )
    configureQueries({
      versions: { data: [{ id: 'v1', status: 'failed' }] },
    })
    const onActivityChange = vi.fn()
    renderTab({ onActivityChange })

    selectAndCreate()

    expect(
      screen.queryByText('Creating ‘General summary’…')
    ).not.toBeInTheDocument()
    expect(
      screen.queryByRole('heading', { name: 'Choose a document template' })
    ).not.toBeInTheDocument()
    expect(
      screen.getByText(
        'There was a problem processing your request. Create a new document to try again.'
      )
    ).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'Remove failed document' })
    ).toBeInTheDocument()
    expect(onActivityChange).toHaveBeenLastCalledWith(false)
  })

  it('stops creating when generation completes without a created minute id', () => {
    vi.mocked(useMutation).mockReturnValue({
      mutate: mutateMock,
      isPending: true,
    } as unknown as ReturnType<typeof useMutation>)
    configureQueries({
      versions: { data: [{ status: 'completed' }] },
      minute: { data: null },
      useDisabledQueryData: true,
    })
    const onActivityChange = vi.fn()
    renderTab({ onActivityChange })

    expect(screen.queryByText(/Creating/)).not.toBeInTheDocument()
    expect(onActivityChange).toHaveBeenLastCalledWith(false)
  })
})
