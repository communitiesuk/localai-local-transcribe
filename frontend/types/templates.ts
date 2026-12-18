import {
  CreateQuestion,
  Question,
  TemplateScope,
  TemplateType,
} from '@/lib/client'

export type TemplateData = {
  name: string
  content: string
  description: string
  scope?: TemplateScope
  heading?: string
  type: TemplateType
  questions: (Question | CreateQuestion)[] | null
}
