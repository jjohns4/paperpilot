import type { PaperMapCitation, PaperMapResponse, PaperMapSection } from "@/lib/types";

type PaperReadingGuideProps = {
  paperMap: PaperMapResponse;
  onSelectCitation: (citation: PaperMapCitation) => void;
  onAddSectionToNote: (section: PaperMapSection) => void;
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
  if (
    normalized === "experiments" ||
    normalized === "experiments and findings" ||
    normalized === "experiment results"
  ) {
    return "实验与结论";
  }
  if (normalized === "limitations" || normalized === "limitations and uncertainties") {
    return "局限性与不确定点";
  }
  if (
    normalized === "suggested reading path" ||
    normalized === "suggested reading" ||
    normalized === "reading suggestions"
  ) {
    return "阅读建议";
  }
  if (normalized === "key terms" || normalized === "keywords") {
    return "关键术语";
  }

  return title;
}

function citationById(
  paperMap: PaperMapResponse,
  citationId: string,
): PaperMapCitation | null {
  return paperMap.citations.find((citation) => citation.citation_id === citationId) ?? null;
}

function getPaperMapCitationQualityWarning(paperMap: PaperMapResponse): string | null {
  const referencedCitationIds = new Set<string>();
  const sections = [
    paperMap.one_sentence_summary,
    paperMap.research_problem,
    paperMap.contributions,
    paperMap.method_pipeline,
    paperMap.experiments,
    paperMap.limitations,
    paperMap.suggested_reading_path,
  ];

  for (const section of sections) {
    for (const citationId of section.citation_ids) {
      referencedCitationIds.add(citationId);
    }
    for (const item of section.items) {
      for (const citationId of item.citation_ids) {
        referencedCitationIds.add(citationId);
      }
    }
  }

  const hasMissingCitationRecord = [...referencedCitationIds].some(
    (citationId) => !paperMap.citations.some((citation) => citation.citation_id === citationId),
  );
  const hasIncompleteLocator = paperMap.citations.some(
    (citation) =>
      !citation.quote_preview?.trim() ||
      typeof citation.page_start !== "number" ||
      citation.page_start <= 0,
  );

  if (hasMissingCitationRecord || hasIncompleteLocator) {
    return "该论文地图由旧版本生成，来源页定位可能不完整。可重新生成以获得更好的来源页定位。";
  }

  return null;
}

function CitationChip({
  citationId,
  paperMap,
  onSelectCitation,
}: {
  citationId: string;
  paperMap: PaperMapResponse;
  onSelectCitation: (citation: PaperMapCitation) => void;
}) {
  const citation = citationById(paperMap, citationId);

  if (!citation) {
    return <span className="chip muted">{citationId}</span>;
  }

  return (
    <button
      type="button"
      className="chip muted citation-chip-button"
      onClick={() => onSelectCitation(citation)}
    >
      {citationId}
    </button>
  );
}

function GuideSection({
  section,
  paperMap,
  onSelectCitation,
  onAddSectionToNote,
  highlight = false,
}: {
  section: PaperMapSection;
  paperMap: PaperMapResponse;
  onSelectCitation: (citation: PaperMapCitation) => void;
  onAddSectionToNote: (section: PaperMapSection) => void;
  highlight?: boolean;
}) {
  return (
    <section className={highlight ? "reading-guide-section reading-guide-section-highlight" : "reading-guide-section"}>
      <div className="reading-guide-section-header">
        <h3>{translateSectionTitle(section.title)}</h3>
        <div className="reading-guide-section-actions">
          {section.citation_ids.length > 0 ? (
            <div className="citation-chip-row">
              {section.citation_ids.map((citationId) => (
                <CitationChip
                  key={citationId}
                  citationId={citationId}
                  paperMap={paperMap}
                  onSelectCitation={onSelectCitation}
                />
              ))}
            </div>
          ) : null}
          <button
            type="button"
            className="secondary-action compact add-to-note-inline"
            onClick={() => onAddSectionToNote(section)}
          >
            加入笔记
          </button>
        </div>
      </div>

      <p className={highlight ? "paper-map-summary hero-summary" : "paper-map-summary"}>
        {section.summary}
      </p>

      {section.items.length > 0 ? (
        <div className="reading-guide-items">
          {section.items.map((item, index) => (
            <article
              key={`${section.title}-${index}`}
              className="reading-guide-item"
            >
              <div className="paper-map-item-header">
                <strong>{highlight ? "关键信息" : "要点"}</strong>
                {item.citation_ids.length > 0 ? (
                  <div className="citation-chip-row">
                    {item.citation_ids.map((citationId) => (
                      <CitationChip
                        key={citationId}
                        citationId={citationId}
                        paperMap={paperMap}
                        onSelectCitation={onSelectCitation}
                      />
                    ))}
                  </div>
                ) : null}
              </div>
              <p>{item.text}</p>
            </article>
          ))}
        </div>
      ) : null}
    </section>
  );
}

export function PaperReadingGuide({
  paperMap,
  onSelectCitation,
  onAddSectionToNote,
}: PaperReadingGuideProps) {
  const citationQualityWarning = getPaperMapCitationQualityWarning(paperMap);

  return (
    <section className="surface-card reading-guide-card">
      <div className="reading-guide-header">
        <div>
          <p className="eyebrow subtle-kicker">论文地图</p>
          <h3>阅读路线</h3>
          <p className="paper-subtitle">
            先看总结，再按研究问题、贡献、方法、实验、局限和建议阅读。
          </p>
        </div>
      </div>

      {citationQualityWarning ? (
        <div className="paper-map-compat-note">
          <p>{citationQualityWarning}</p>
        </div>
      ) : null}

      <GuideSection
        section={paperMap.one_sentence_summary}
        paperMap={paperMap}
        onSelectCitation={onSelectCitation}
        onAddSectionToNote={onAddSectionToNote}
        highlight
      />
      <GuideSection
        section={paperMap.research_problem}
        paperMap={paperMap}
        onSelectCitation={onSelectCitation}
        onAddSectionToNote={onAddSectionToNote}
      />
      <GuideSection
        section={paperMap.contributions}
        paperMap={paperMap}
        onSelectCitation={onSelectCitation}
        onAddSectionToNote={onAddSectionToNote}
      />
      <GuideSection
        section={paperMap.method_pipeline}
        paperMap={paperMap}
        onSelectCitation={onSelectCitation}
        onAddSectionToNote={onAddSectionToNote}
      />
      <GuideSection
        section={paperMap.experiments}
        paperMap={paperMap}
        onSelectCitation={onSelectCitation}
        onAddSectionToNote={onAddSectionToNote}
      />
      <GuideSection
        section={paperMap.limitations}
        paperMap={paperMap}
        onSelectCitation={onSelectCitation}
        onAddSectionToNote={onAddSectionToNote}
      />
      <GuideSection
        section={paperMap.suggested_reading_path}
        paperMap={paperMap}
        onSelectCitation={onSelectCitation}
        onAddSectionToNote={onAddSectionToNote}
      />

      {paperMap.key_terms.length > 0 ? (
        <section className="reading-guide-section">
          <div className="reading-guide-section-header">
            <h3>关键术语</h3>
          </div>
          <div className="reading-guide-key-terms">
            {paperMap.key_terms.map((item, index) => (
              <article
                key={`${item.text}-${index}`}
                className="reading-guide-item reading-guide-term-item"
              >
                <div className="paper-map-item-header">
                  <strong>{item.text}</strong>
                  {item.citation_ids.length > 0 ? (
                    <div className="citation-chip-row">
                      {item.citation_ids.map((citationId) => (
                        <CitationChip
                          key={citationId}
                          citationId={citationId}
                          paperMap={paperMap}
                          onSelectCitation={onSelectCitation}
                        />
                      ))}
                    </div>
                  ) : null}
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : null}
    </section>
  );
}
