import { GovukFormGroup, GovukRadios } from '@/components/govuk'
import { Controller, UseFormReturn } from 'react-hook-form'
import {TemplateScope} from "@/lib/client";

type ChooseTemplateScopeRadioButtonsProps = {
    form: UseFormReturn<any, any, any>
    required?: boolean
}

export const ChooseTemplateScopeRadioButtons = ({
  form, required = true
}: ChooseTemplateScopeRadioButtonsProps) => {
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
          control={form.control}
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