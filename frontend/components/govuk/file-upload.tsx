'use client'

import { cn } from '@/lib/utils'

type Props = {
  fileName?: string
  isDragging?: boolean
  onChoose: () => void
  buttonId: string
  labelId: string
  className?: string
  children?: React.ReactNode
} & Omit<React.HTMLAttributes<HTMLDivElement>, 'className' | 'children'>

export function GovukFileUpload({
  fileName,
  isDragging,
  onChoose,
  buttonId,
  labelId,
  className,
  children,
  ...rest
}: Props) {
  return (
    <div {...rest} className={cn('govuk-file-upload-wrapper', className)}>
      <button
        type="button"
        id={buttonId}
        aria-labelledby={`${labelId} ${buttonId}-comma ${buttonId}`}
        onClick={onChoose}
        className={cn(
          'govuk-file-upload-button',
          !fileName && 'govuk-file-upload-button--empty',
          isDragging && 'govuk-file-upload-button--dragging'
        )}
      >
        <span
          className="govuk-body govuk-file-upload-button__status"
          aria-live="polite"
        >
          {fileName ?? 'No file chosen'}
        </span>
        <span id={`${buttonId}-comma`} className="govuk-visually-hidden">
          {', '}
        </span>
        <span className="govuk-file-upload-button__pseudo-button-container">
          <span className="govuk-button govuk-button--secondary govuk-file-upload-button__pseudo-button">
            Choose file
          </span>{' '}
          <span className="govuk-body govuk-file-upload-button__instruction">
            or drop file
          </span>
        </span>
      </button>
      {children}
    </div>
  )
}
