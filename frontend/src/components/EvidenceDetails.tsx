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
        <div className="evidence-summary-copy">
          <h3>{title}</h3>
          <span className="panel-note">{subtitle}</span>
        </div>
        <span className="panel-note evidence-summary-action">点击展开</span>
      </summary>
      {children}
    </details>
  );
}
