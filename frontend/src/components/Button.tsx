import type { ButtonHTMLAttributes, ReactNode } from 'react'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'danger'
  icon?: ReactNode
}

export function Button({ variant = 'primary', icon, className = '', children, ...props }: ButtonProps) {
  const styles = variant === 'primary' ? 'primary-button' : variant === 'danger'
    ? 'secondary-button border-rose-500/40 text-rose-200 hover:bg-rose-500/10'
    : 'secondary-button'
  return <button className={`${styles} ${className}`} {...props}>{icon}{children}</button>
}
