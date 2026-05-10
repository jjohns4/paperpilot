import type { ReactNode } from "react";

type EvidenceDetailsProps = {
  title: string;
  subtitle: string;
  children: ReactNode;
};

export function EvidenceDetails({
  title,
  subtitle,
  children,
}: EvidenceDetailsProps) {
  return (
    <details className="surface-card evidence-details">
      <summary className="evidence-summary">
        <h3>{title}</h3>
        <span className="panel-note">{subtitle}</span>
      </summary>
      {children}
    </details>
  );
}
