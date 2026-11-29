import type { ModelChoices } from '../../api/agents'

type ModelSelectProps = {
  choices: ModelChoices | null
  value: string // a model id, or '' for the server's default
  onChange: (id: string) => void
}

/**
 * "AI model" dropdown on Plan a trip. Shows only the models the server allows.
 * Hidden while loading, in stub mode, or when there is only one model to choose.
 */
export function ModelSelect({ choices, value, onChange }: ModelSelectProps) {
  if (!choices || choices.mode !== 'ai' || choices.models.length < 2) return null

  return (
    <label className="label sm:col-span-2">
      AI model
      <select className="input" value={value || choices.default} onChange={(e) => onChange(e.target.value)}>
        {choices.models.map((choice) => (
          <option key={choice.id} value={choice.id}>
            {choice.label}
            {choice.default ? ' (default)' : ''}
          </option>
        ))}
      </select>
      <span className="text-xs font-normal text-slate-500">If this model is busy, a backup model takes over.</span>
    </label>
  )
}
