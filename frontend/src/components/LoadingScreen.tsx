export function LoadingScreen({ label = 'Preparing assessment' }: { label?: string }) {
  return (
    <div className="flex min-h-[55vh] items-center justify-center">
      <div className="w-full max-w-sm text-center" role="status">
        <div className="mx-auto mb-5 h-10 w-10 animate-spin rounded-full border-4 border-line border-t-accent" />
        <p className="font-semibold text-slate-200">{label}</p>
        <div className="mt-5 h-1.5 overflow-hidden rounded-full bg-line">
          <div className="h-full w-1/2 animate-pulse rounded-full bg-accent" />
        </div>
      </div>
    </div>
  )
}
