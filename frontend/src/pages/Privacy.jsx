import { Link } from 'react-router-dom'

const CONTACT = import.meta.env.VITE_CONTACT_EMAIL

function Part({ title, children }) {
  return (
    <section className="mt-10">
      <h2 className="text-xl font-bold mb-2">{title}</h2>
      <div className="space-y-3">{children}</div>
    </section>
  )
}

export default function Privacy() {
  return (
    <main className="page">
      <Link to="/" className="font-extrabold tracking-tight" style={{ fontStretch: '115%' }}>Running Stats</Link>
      <div className="max-w-prose mt-10">
        <h1 className="title">Privacy</h1>
        <p className="mt-3 text-lg">
          Runs can show where you live and when you’re out, so this site keeps as little as it can. Nothing is sold, there
          are no ads, and nobody else using the site can see your runs.
        </p>

        <Part title="What is kept">
          <ul className="list-disc pl-5 space-y-2">
            <li>Your email address, your name if you gave it, and a scrambled form of your password that can’t be read back.</li>
            <li>Your runs: title, times, distance, climbing, splits and best times, and the GPS points of outdoor runs.</li>
            <li>If you connect Garmin, your Garmin key, stored encrypted. It is only used to read your runs.</li>
          </ul>
          <p>Whoever runs this site could look at the data on the server, as with any website.</p>
        </Part>

        <Part title="Who else is involved">
          <ul className="list-disc pl-5 space-y-2">
            <li>Render and Vercel host the site, so everything above passes through or is stored on their computers.</li>
            <li>Garmin is contacted with your key, only if you connect it.</li>
            <li>
              Map pictures come from MapTiler or OpenFreeMap. Opening a run tells them which area you are looking at and
              your internet address, but not your route or who you are.
            </li>
            <li>Brevo sends the email if you ask to reset your password, so it sees your email address.</li>
          </ul>
        </Part>

        <Part title="In your browser">
          <p>The site saves one thing on your device: what keeps you signed in. There are no tracking cookies.</p>
        </Part>

        <Part title="Deleting your data">
          <p>
            You can delete one run on its page, or everything under <Link to="/account" className="link">Your account</Link>.
            It goes from the site at once. Backups made by the hosting company can hold a copy for a while longer.
          </p>
          <p>Deleting your account here doesn’t cancel your Garmin key. You can do that in Garmin Connect.</p>
        </Part>

        {CONTACT && (
          <Part title="Questions">
            <p>Write to <a href={`mailto:${CONTACT}`} className="link">{CONTACT}</a>.</p>
          </Part>
        )}
        <p className="mt-10 text-muted">Last changed December 17, 2026.</p>
      </div>
    </main>
  )
}
