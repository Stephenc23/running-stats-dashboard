export function ErrorNotice({ children }) {
  return (
    <p role="alert" className="px-4 py-3 rounded bg-[#fbeae6] text-track-dark font-medium">
      {children}
    </p>
  )
}

/** The footer stays hidden while one of these is up, so it doesn't jump when the page arrives. */
export function Loading() {
  return <p role="status" data-loading className="text-muted">Loading…</p>
}

/** Shown in place of a page until its data arrives. */
export function PageStatus({ error }) {
  return (
    <div className="page">
      {error ? (
        <>
          <ErrorNotice>{error}</ErrorNotice>
          <button onClick={() => window.location.reload()} className="btn mt-6">Try again</button>
        </>
      ) : (
        <Loading />
      )}
    </div>
  )
}
