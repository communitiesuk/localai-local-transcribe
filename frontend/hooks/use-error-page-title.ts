import { useEffect } from 'react'

export function useErrorPageTitle(hasError: boolean) {
  useEffect(() => {
    if (!hasError) return

    const baseTitle = document.title.replace(/^Error: /, '')
    const errorTitle = `Error: ${baseTitle}`
    document.title = errorTitle

    return () => {
      // prevent overwriting non-error title on page change
      if (document.title === errorTitle) {
        document.title = baseTitle
      }
    }
  }, [hasError])
}
