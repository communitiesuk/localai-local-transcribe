import { GovukFormGroup, GovukRadios } from '@/components/govuk'
import { Controller, useFormContext } from 'react-hook-form'
import { TemplateScope } from '@/lib/client'

type ChooseTemplateScopeRadioButtonsProps = {
  required?: boolean
}

export const ChooseTemplateScopeRadioButtons = ({
  required = true,
}: ChooseTemplateScopeRadioButtonsProps) => {
  const { control } = useFormContext()
  return (
    <>
      <h2
        id="template-scope-heading"
        className="govuk-heading-m govuk-!-margin-bottom-0"
      >
        Who is this template for?
      </h2>

      <Controller
        name={'scope'}
        control={control}
        rules={{
          required: {
            value: required,
            message: 'Select who this template is for',
          },
        }}
        render={({ field, fieldState }) => {
          return (
            <>
              <GovukFormGroup
                hasError={!!fieldState.error}
                className="govuk-!-margin-bottom-0"
              >
                {fieldState.error?.message && (
                  <p id="template-name-error" className="govuk-error-message">
                    <span className="govuk-visually-hidden">Error:</span>{' '}
                    {fieldState.error?.message}
                  </p>
                )}
                <GovukRadios<TemplateScope>
                  id="template-scope"
                  name={field.name}
                  value={field.value}
                  aria-describedby={'template-scope-heading'}
                  aria-invalid={!!fieldState.error}
                  onChange={field.onChange}
                  options={[
                    {
                      label: 'Template for my organisation',
                      value: 'organisational',
                    },
                    { label: 'My own template', value: 'individual' },
                  ]}
                />
              </GovukFormGroup>
            </>
          )
        }}
      />
    </>
  )
}
