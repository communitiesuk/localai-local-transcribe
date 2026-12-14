import { DialogueEntryForm } from '@/app/transcriptions/[transcriptionId]/TranscriptionTab/TranscriptionTab'
import { Control, Controller } from 'react-hook-form'
import { GovukTextarea } from '@/components/govuk'

export const TranscriptionTextArea = ({
  index,
  control,
  editing,
  onTextInput,
  speaker,
}: {
  index: number
  control: Control<DialogueEntryForm>
  editing: boolean
  onTextInput?: () => void
  speaker: string
}) => {
  const resizeTextArea = (textArea: HTMLTextAreaElement) => {
    textArea.style.height = 'auto'
    textArea.style.height = `${textArea.scrollHeight + textArea.offsetHeight - textArea.clientHeight}px`
  }

  return (
    <div className="flex-1">
      <Controller
        render={({ field }) =>
          editing ? (
            <GovukTextarea
              {...field}
              id={`transcription-line-${index}`}
              rows={2}
              ref={(element) => {
                field.ref(element)

                if (element) {
                  resizeTextArea(element)
                }
              }}
              aria-label={`${speaker}, line ${index + 1}`}
              onChange={(event) => {
                field.onChange(event)
                resizeTextArea(event.currentTarget)
                onTextInput?.()
              }}
              className="govuk-!-margin-bottom-0"
            />
          ) : (
            <p className="govuk-body govuk-!-margin-bottom-0 flex-1 px-2">
              {field.value}
            </p>
          )
        }
        control={control}
        name={`entries.${index}.text`}
      />
    </div>
  )
}
