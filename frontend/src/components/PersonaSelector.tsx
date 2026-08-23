import type { PersonaInfo } from "../api";

export function PersonaSelector({
  personas,
  value,
  onChange,
  disabled,
}: {
  personas: PersonaInfo[];
  value: string;
  onChange: (persona: string) => void;
  disabled: boolean;
}) {
  return (
    <select
      className="persona-selector"
      value={value}
      disabled={disabled || personas.length === 0}
      onChange={(event) => onChange(event.target.value)}
      title="Persona"
    >
      {personas.map((persona) => (
        <option key={persona.key} value={persona.key} title={persona.description}>
          {persona.name}
        </option>
      ))}
    </select>
  );
}
