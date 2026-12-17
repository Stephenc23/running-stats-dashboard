export default function Field({ label, id, ...input }) {
  return (
    <div>
      <label htmlFor={id} className="block font-medium mb-1.5">{label}</label>
      <input id={id} className="input" {...input} />
    </div>
  )
}
