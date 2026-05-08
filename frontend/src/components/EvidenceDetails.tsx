import type { ReactNode } from "react";

type EvidenceDetailsProps = {
  eyebrow: string;
  title: string;
  subtitle: string;
  children: ReactNode;
};

export function EvidenceDetails({
  eyebrow,
  title,
  subtitle,
  children,
}: EvidenceDetailsProps) {
  return (
    <details className="surface-card evidence-details">
      <summary className="evidence-summary">
        <div>
          <p className="section-kicker">{eyebrow}</p>
          <h3>{title}</h3>
        </div>
        <span className="chip muted">{subtitle}</span>
      </summary>
      {children}
    </details>
  );
}
