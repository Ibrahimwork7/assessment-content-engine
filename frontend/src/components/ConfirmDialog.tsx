import { AlertTriangle } from 'lucide-react'
import { Button } from './Button'

export function ConfirmDialog({ open, onCancel, onConfirm }: { open: boolean; onCancel: () => void; onConfirm: () => void }) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/70 p-4" role="presentation">
      <section className="panel w-full max-w-md p-6" role="dialog" aria-modal="true" aria-labelledby="finish-title">
        <AlertTriangle className="mb-4 text-amber-300" size={30} />
        <h2 id="finish-title" className="text-xl font-extrabold">Finish assessment?</h2>
        <p className="mt-2 text-sm leading-6 text-slate-400">Your current answers will be submitted and the attempt will end.</p>
        <div className="mt-6 flex justify-end gap-3">
          <Button variant="secondary" onClick={onCancel}>Continue</Button>
          <Button onClick={onConfirm}>Finish</Button>
        </div>
      </section>
    </div>
  )
}
