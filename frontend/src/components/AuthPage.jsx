import Track from './Track'
import { ErrorNotice } from './Notice'

export default function AuthPage({ title, error, onSubmit, children }) {
  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      <div className="h-40 md:h-auto md:w-1/2 relative overflow-hidden">
        <Track className="absolute inset-0 w-full h-full" />
      </div>
      <main className="flex-1 flex items-center px-6 py-10 sm:px-14">
        <form onSubmit={onSubmit} className="w-full max-w-sm space-y-5">
          <div>
            <p className="font-extrabold tracking-tight mb-8" style={{ fontStretch: '115%' }}>Running Stats</p>
            <h1 className="title">{title}</h1>
          </div>
          {error && <ErrorNotice>{error}</ErrorNotice>}
          {children}
        </form>
      </main>
    </div>
  )
}
