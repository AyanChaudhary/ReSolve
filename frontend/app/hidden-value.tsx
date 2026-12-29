import { useState } from "react";

export function HiddenValue({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  const [visible, setVisible] = useState(false);
  return (
    <button
      type="button"
      className="plain hidden-value"
      aria-label={visible ? "Hide " + label + " " + value : "Show " + label}
      aria-expanded={visible}
      onClick={() => setVisible(!visible)}
    >
      <span aria-hidden={!visible}>{value}</span>
    </button>
  );
}
