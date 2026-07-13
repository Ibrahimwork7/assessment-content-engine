import type { ReactNode } from 'react'
import { CheckCircle2, Clock3 } from 'lucide-react'
import { Button } from './Button'
import { formatTime, titleCase } from '../utils/format'
import type { Difficulty, GameName } from '../types'

export function GameFrame({ game, difficulty, seconds, onFinish, children, side }: {
  game: GameName; difficulty: Difficulty; seconds: number; onFinish: () => void; children: ReactNode; side?: ReactNode
}) {
  return (
    <div className="mx-auto max-w-[1500px] px-4 py-5 sm:px-6 lg:px-8">
      <header className="mb-5 flex flex-wrap items-center justify-between gap-4 border-b border-line pb-5">
        <div>
          <p className="eyebrow">{titleCase(difficulty)} assessment</p>
          <h1 className="mt-1 text-2xl font-extrabold sm:text-3xl">{titleCase(game)}</h1>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex h-12 items-center gap-2 border border-line bg-surface px-4 font-bold" style={{ borderRadius: 8 }}>
            <Clock3 size={18} className="text-accent-bright" /><span>{formatTime(seconds)}</span>
          </div>
          <Button onClick={onFinish} icon={<CheckCircle2 size={18} />}>Finish assessment</Button>
        </div>
      </header>
      <main className={side ? 'grid min-w-0 gap-5 xl:grid-cols-[minmax(0,1fr)_360px]' : ''}>
        <section className="min-w-0">{children}</section>{side && <aside className="min-w-0">{side}</aside>}
      </main>
    </div>
  )
}
