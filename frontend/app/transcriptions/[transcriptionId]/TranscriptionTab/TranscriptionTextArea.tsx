import { DialogueEntryForm } from '@/app/transcriptions/[transcriptionId]/TranscriptionTab/TranscriptionTab'
import { Control, Controller } from 'react-hook-form'

export const TranscriptionTextArea = ({
  index,
  control,
  editing,
  onTextInput,
  speaker,
}: {
  index: number
  control: Control<DialogueEntryForm>
  onSaveText: (
    index: number,
    newText: string,
    previousText: string
  ) => Promise<void>
  editing: boolean
  lineEditMode?: boolean
  onTextInput?: () => void
  speaker: string
}) => {
  return (
    <div className="flex-1">
      <Controller
        render={({ field }) =>
          editing ? (
            <textarea
              {...field}
              aria-label={`${speaker}, line ${index + 1}`}
              readOnly={!editing}
              onChange={(event) => {
                field.onChange(event)
                onTextInput?.()
              }}
              className="govuk-textarea govuk-!-margin-bottom-0 w-full"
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
