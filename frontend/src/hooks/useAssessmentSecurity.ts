import { useEffect, useRef } from 'react'

export type SecurityViolation = 'page_hidden' | 'window_blur' | 'page_closed' | 'browser_refresh'

export function useAssessmentSecurity(active: boolean, onViolation: (reason: SecurityViolation) => void) {
  const submitted = useRef(false)
  const handler = useRef(onViolation)
  handler.current = onViolation

  useEffect(() => {
    if (!active) return
    submitted.current = false
    const finish = (reason: SecurityViolation) => {
      if (submitted.current) return
      submitted.current = true
      handler.current(reason)
    }
    const visibility = () => { if (document.hidden) finish('page_hidden') }
    const blur = () => finish('window_blur')
    const pagehide = () => finish('page_closed')
    const beforeunload = (event: BeforeUnloadEvent) => {
      event.preventDefault()
      finish('browser_refresh')
    }
    document.addEventListener('visibilitychange', visibility)
    window.addEventListener('blur', blur)
    window.addEventListener('pagehide', pagehide)
    window.addEventListener('beforeunload', beforeunload)
    return () => {
      document.removeEventListener('visibilitychange', visibility)
      window.removeEventListener('blur', blur)
      window.removeEventListener('pagehide', pagehide)
      window.removeEventListener('beforeunload', beforeunload)
    }
  }, [active])
}
