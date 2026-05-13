"use client";

type CitationLike = {
  citation_id: string;
};

type InlineCitationTextProps<TCitation extends CitationLike> = {
  text: string;
  citations: TCitation[];
  onCitationClick: (citation: TCitation) => void;
  className?: string;
};

function buildCitationLookup<TCitation extends CitationLike>(citations: TCitation[]) {
  const lookup = new Map<string, TCitation>();

  for (const citation of citations) {
    const rawId = citation.citation_id.trim();
    const digits = rawId.match(/\d+/)?.[0] ?? null;

    lookup.set(rawId, citation);

    if (digits) {
      lookup.set(digits, citation);
      lookup.set(`[${digits}]`, citation);
    }
  }

  return lookup;
}

export function InlineCitationText<TCitation extends CitationLike>({
  text,
  citations,
  onCitationClick,
  className,
}: InlineCitationTextProps<TCitation>) {
  const citationLookup = buildCitationLookup(citations);
  const segments: Array<
    | { type: "text"; value: string }
    | { type: "citation"; marker: string; citation: TCitation | null }
  > = [];
  const markerPattern = /\[(\d+)\]/g;
  let lastIndex = 0;

  for (const match of text.matchAll(markerPattern)) {
    const matchIndex = match.index ?? -1;

    if (matchIndex < 0) {
      continue;
    }

    if (matchIndex > lastIndex) {
      segments.push({
        type: "text",
        value: text.slice(lastIndex, matchIndex),
      });
    }

    const marker = match[0];
    segments.push({
      type: "citation",
      marker,
      citation: citationLookup.get(marker) ?? citationLookup.get(match[1]) ?? null,
    });

    lastIndex = matchIndex + marker.length;
  }

  if (lastIndex < text.length) {
    segments.push({
      type: "text",
      value: text.slice(lastIndex),
    });
  }

  if (segments.length === 0) {
    return <p className={className}>{text}</p>;
  }

  return (
    <p className={className}>
      {segments.map((segment, index) => {
        if (segment.type === "text") {
          return <span key={`text-${index}`}>{segment.value}</span>;
        }

        if (!segment.citation) {
          return <span key={`citation-${index}`}>{segment.marker}</span>;
        }

        return (
          <button
            key={`citation-${index}`}
            type="button"
            className="inline-citation-chip"
            onClick={() => onCitationClick(segment.citation)}
          >
            {segment.marker}
          </button>
        );
      })}
    </p>
  );
}
