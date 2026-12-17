'use client'

import { cn } from '@/lib/utils'
import { Fragment, Ref, ReactNode, HTMLAttributes } from 'react'
import { GovukLabel } from './label'

export type RadioOption<T> = {
  label: ReactNode
  value: T
  hint?: ReactNode
  conditional?: ReactNode
}

type RadiosProps<T> = {
  name: string
  value?: T
  onChange?: (value: T) => void
  disabled?: boolean
  className?: string
  options: RadioOption<T>[]
  ref?: Ref<HTMLDivElement>
} & Omit<HTMLAttributes<HTMLDivElement>, 'className' | 'onChange'>

export function GovukRadios<T>({
  name,
  value,
  onChange,
  disabled,
  className,
  options,
  ref,
  ...rest
}: RadiosProps<T>) {
  return (
    <div {...rest} ref={ref} className={cn('govuk-radios', className)}>
      {options.map((option, index) => {
        // Canonical GDS ids: first item → `${name}`, rest → `${name}-2`, …
        const resolvedId = index === 0 ? name : `${name}-${index + 1}`
        const hintId = `${resolvedId}-hint`
        const conditionalId = `${resolvedId}-conditional`

        return (
          <Fragment key={String(option.value)}>
            <div className="govuk-radios__item">
              <input
                className="govuk-radios__input"
                id={resolvedId}
                name={name}
                type="radio"
                value={String(option.value)}
                checked={value === option.value}
                onChange={(event) => {
                  if (event.target.checked) {
                    onChange?.(option.value)
                  }
                }}
                disabled={disabled}
                aria-describedby={option.hint ? hintId : undefined}
                aria-controls={option.conditional ? conditionalId : undefined}
              />
              <GovukLabel
                className="govuk-radios__label break-words"
                htmlFor={resolvedId}
              >
                {option.label}
              </GovukLabel>
              {option.hint && (
                <div
                  className="govuk-hint govuk-radios__hint break-words"
                  id={hintId}
                >
                  {option.hint}
                </div>
              )}
            </div>
            {option.conditional && (
              <div
                id={conditionalId}
                className={cn(
                  'govuk-radios__conditional',
                  value !== option.value && 'govuk-radios__conditional--hidden'
                )}
                hidden={value !== option.value}
              >
                {option.conditional}
              </div>
            )}
          </Fragment>
        )
      })}
    </div>
  )
}
