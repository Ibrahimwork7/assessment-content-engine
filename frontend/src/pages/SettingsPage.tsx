import { useState } from 'react'
import { PageHeader } from '../components/PageHeader'

export function SettingsPage() {
  const [sound, setSound] = useState(() => localStorage.getItem('ace-sound') !== 'off'); const [motion, setMotion] = useState(() => localStorage.getItem('ace-motion') !== 'off')
  const toggle = (key: string, value: boolean, set: (next: boolean) => void) => { const next = !value; set(next); localStorage.setItem(key, next ? 'on' : 'off') }
  return <main className="mx-auto max-w-3xl px-4 py-10 sm:px-6"><PageHeader eyebrow="Preferences" title="Settings" /><section className="panel divide-y divide-line">{[['Sound effects', sound, () => toggle('ace-sound', sound, setSound)], ['Interface motion', motion, () => toggle('ace-motion', motion, setMotion)]].map(([label, checked, onClick]) => <div key={String(label)} className="flex items-center justify-between p-6"><span className="font-semibold">{String(label)}</span><button role="switch" aria-checked={Boolean(checked)} onClick={onClick as () => void} className={`relative h-7 w-12 rounded-full transition ${checked ? 'bg-accent' : 'bg-slate-700'}`}><span className={`absolute top-1 h-5 w-5 rounded-full bg-white transition ${checked ? 'left-6' : 'left-1'}`} /></button></div>)}</section></main>
}
