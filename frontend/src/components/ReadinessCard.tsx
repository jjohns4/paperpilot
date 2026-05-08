import type { ReactNode } from "react";

type ReadinessTone = "default" | "progress" | "ready" | "error";

type ReadinessCardProps = {
  eyebrow: string;
  title: string;
  message: string;
  tone: ReadinessTone;
  statusChip?: string | null;
  actions?: ReactNode;
};

function getToneClassName(tone: ReadinessTone): string {
  if (tone === "ready") {
    return "status-banner status-banner-ready readiness-card";
  }
  if (tone === "progress") {
    return "status-banner status-banner-progress readiness-card";
  }
  if (tone === "error") {
    return "status-banner status-banner-error readiness-card";
  }
  return "status-banner status-banner-default readiness-card";
}

export function ReadinessCard({
  eyebrow,
  title,
  message,
  tone,
  statusChip,
  actions,
}: ReadinessCardProps) {
  return (
    <div className={getToneClassName(tone)}>
      <div className="readiness-header">
        <div>
          <p className="section-kicker">{eyebrow}</p>
          <h3>{title}</h3>
          <p>{message}</p>
        </div>
        {statusChip ? <span className="chip">{statusChip}</span> : null}
      </div>

      {actions ? <div className="readiness-actions">{actions}</div> : null}
    </div>
  );
}
