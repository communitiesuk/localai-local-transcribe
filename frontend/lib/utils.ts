import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'
import isFQDN from 'validator/lib/isFQDN'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export const formatLabel = (str: string) => {
  if (!str) return ''
  const spaced = str.replace(/_/g, ' ').toLowerCase()
  return spaced.charAt(0).toUpperCase() + spaced.slice(1)
}

export enum UserRole {
  STANDARD_USER = 'standard_user',
  LOCAL_AUTHORITY_ADMIN = 'local_authority_admin',
  MHCLG_SUPPORT_ADMIN = 'mhclg_support_admin',
}

export function hasAnyRole(
  userRolesList: string[] | undefined,
  allowedRoles: string[]
): boolean {
  if (!userRolesList?.length) return false

  return userRolesList.some((role) => allowedRoles.includes(role))
}

export function conditionalPluralSuffix(count: number): string {
  return count === 1 ? '' : 's'
}

export function parseDomains(value: string): string[] {
  return value
    .split('\n')
    .map((domain) => domain.trim())
    .filter(Boolean)
}

export function isValidFQDN(domain: string): boolean {
  return isFQDN(domain)
}

const DATE_TIME_TEXT_DATE_OPTIONS: Intl.DateTimeFormatOptions = {
  day: '2-digit',
  month: 'long',
  year: 'numeric',
}

const DATE_TIME_TEXT_TIME_OPTIONS: Intl.DateTimeFormatOptions = {
  hour: '2-digit',
  minute: '2-digit',
  hour12: false,
}

/**
 * Shared formatting core for `formatCurrentDateTime` and
 * `formatRecordedDateText`, so both produce date/time text using the same
 * options.
 */
function formatDateTimeParts(date: Date) {
  return {
    date: date.toLocaleDateString('en-GB', DATE_TIME_TEXT_DATE_OPTIONS),
    time: date.toLocaleTimeString('en-GB', DATE_TIME_TEXT_TIME_OPTIONS),
  }
}

export function formatCurrentDateTime() {
  const { date, time } = formatDateTimeParts(new Date())
  return `${time} on ${date}`
}

/**
 *
 * @param date - The date to be formatted to string
 * @returns Returns the date using "dd-mm-yyyy" format
 */
export function formatDate(date: string): string {
  return new Date(date).toLocaleDateString('en-GB').replaceAll('/', '-')
}

/**
 * Formats a date as a plain "dd Month yyyy hh:mm" string, suitable for
 * visually-hidden accessible link labels where block elements (e.g.
 * <div>/<br>) would be invalid nested content. Returns null when no date
 * is provided.
 */
export function formatRecordedDateText(
  date: string | null | undefined
): string | null {
  if (!date) return null
  const { date: formattedDate, time } = formatDateTimeParts(new Date(date))
  return `${formattedDate} ${time}`
}

function stripHtmlTags(html: string) {
  const tmp = document.createElement('DIV')
  tmp.innerHTML = html
  return tmp.textContent || tmp.innerText || ''
}

export async function copyHTML(textToCopy: string) {
  try {
    // Try to copy as rich text first
    await navigator.clipboard.write([
      new ClipboardItem({
        'text/html': new Blob([textToCopy], { type: 'text/html' }),
        'text/plain': new Blob([stripHtmlTags(textToCopy)], {
          type: 'text/plain',
        }),
      }),
    ])
  } catch {
    // Fallback for browsers that don't support clipboard.write
    await navigator.clipboard.writeText(stripHtmlTags(textToCopy))
  }
  return true
}
