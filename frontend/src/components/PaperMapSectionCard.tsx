import type { PaperMapSection } from "@/lib/types";

type PaperMapSectionCardProps = {
  section: PaperMapSection;
  hero?: boolean;
};

function translateSectionTitle(title: string): string {
  const normalized = title.trim().toLowerCase();

  if (
    normalized === "one-sentence summary" ||
    normalized === "one sentence summary" ||
    normalized === "summary"
  ) {
    return "一句话总结";
  }
  if (normalized === "research problem") {
    return "研究问题";
  }
  if (normalized === "contributions") {
    return "核心贡献";
  }
  if (normalized === "method pipeline") {
    return "方法流程";
  }
  if (normalized === "experiments") {
    return "实验设置";
  }
  if (normalized === "limitations") {
    return "局限性";
  }
  if (normalized === "suggested reading path" || normalized === "suggested reading") {
    return "阅读建议";
  }

  return title;
}

export function PaperMapSectionCard({
  section,
  hero = false,
}: PaperMapSectionCardProps) {
  return (
    <article className={hero ? "surface-card paper-map-hero-card" : "surface-card paper-map-section-card"}>
      <div className="preview-card-header">
        <div>
          <h3>{translateSectionTitle(section.title)}</h3>
        </div>
        {section.citation_ids.length > 0 ? (
          <div className="citation-chip-row">
            {section.citation_ids.map((citationId) => (
              <span key={citationId} className="chip muted">
                {citationId}
              </span>
            ))}
          </div>
        ) : (
          <span className="chip muted">引用较少</span>
        )}
      </div>

      <p className={hero ? "paper-map-summary hero-summary" : "paper-map-summary"}>
        {section.summary}
      </p>

      {section.items.length > 0 ? (
        <div className="preview-list paper-map-items-list">
          {section.items.map((item, index) => (
            <article key={`${section.title}-${index}`} className="preview-entry paper-map-item">
              <div className="paper-map-item-header">
                <strong>{hero ? "关键信息" : "要点"}</strong>
                {item.citation_ids.length > 0 ? (
                  <div className="citation-chip-row">
                    {item.citation_ids.map((citationId) => (
                      <span key={citationId} className="chip muted">
                        {citationId}
                      </span>
                    ))}
                  </div>
                ) : null}
              </div>
              <p>{item.text}</p>
            </article>
          ))}
        </div>
      ) : null}
    </article>
  );
}
