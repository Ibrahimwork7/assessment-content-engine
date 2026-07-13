import { useEffect } from 'react'
import { useTimerStore } from '../store/timerStore'

export function useTimer(active = true) {
  const seconds = useTimerStore((state) => state.seconds)
  const running = useTimerStore((state) => state.running)
  const start = useTimerStore((state) => state.start)
  const pause = useTimerStore((state) => state.pause)
  const tick = useTimerStore((state) => state.tick)
  const reset = useTimerStore((state) => state.reset)
  useEffect(() => {
    reset()
    if (active) start()
    const interval = window.setInterval(tick, 1000)
    return () => { window.clearInterval(interval); pause() }
  }, [active, pause, reset, start, tick])
  return { seconds, running, start, pause, tick, reset }
}
