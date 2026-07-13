import { motion } from 'framer-motion'

export function PageHeader({ eyebrow, title, subtitle }: { eyebrow?: string; title: string; subtitle?: string }) {
  return (
    <motion.header initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
      {eyebrow && <p className="eyebrow mb-2">{eyebrow}</p>}
      <h1 className="text-3xl font-extrabold text-white sm:text-4xl">{title}</h1>
      {subtitle && <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-400 sm:text-base">{subtitle}</p>}
    </motion.header>
  )
}
