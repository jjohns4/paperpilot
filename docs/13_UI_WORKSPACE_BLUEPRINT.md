# UI Workspace Blueprint

## 1. Product UI Identity

PaperPilot should feel like a calm, focused academic reading workspace.

It should feel like:

- a serious paper-reading tool
- a structured research reading assistant
- a place to read, inspect evidence, and understand a paper step by step

It should not feel like:

- a backend admin panel
- a RAG debugging console
- a generic PDF chat demo
- a metrics dashboard

The interface should foreground reading outcomes:

- what the paper is about
- what problem it solves
- what the contributions are
- how the method works
- what experiments support it
- what limitations remain
- where the evidence comes from

## 2. Layout Model

PaperPilot uses a three-area workspace:

### Left: Library and Upload

Purpose:

- upload a new academic PDF
- browse the paper library
- switch between papers quickly

Contents:

- upload action
- library list
- paper readiness summary

### Center: Reading Workspace / Selected Paper Context

Purpose:

- anchor the user in the selected paper
- show paper metadata and current preparation status
- host the PDF reading surface later
- show parsed pages and passages for now

Contents:

- selected paper title
- file/context summary
- preparing paper / ready / failed state
- PDF area placeholder now, real PDF reader later
- pages preview
- passages preview

### Right: AI Assistant Panel

Purpose:

- provide structured understanding and grounded QA
- keep AI outputs adjacent to the paper, not detached like chat

Tabs:

- `Paper Map`
- `Ask`
- `Read`
- later `Notes`

## 3. User Journey

Primary journey:

1. Open the app.
2. Enter the private beta token.
3. Upload a PDF or select one from the library.
4. Wait while the paper is prepared.
5. Prepare AI search.
6. Ask grounded questions.
7. Generate Paper Map.
8. Inspect citations and evidence.
9. Later save notes.
10. Later export Markdown.

What the user should understand quickly:

- this app is for academic PDFs
- the selected paper is the center of the experience
- Ask and Paper Map depend on prepared paper evidence
- sources are visible

## 4. User-Facing Language

Use these product-facing terms:

| Internal term | User language |
| --- | --- |
| `embedding` | `AI search` / `AI reading index` |
| `retrieval` | `evidence search` |
| `chunk` | `passage` |
| `paper.status=parsing` | `Preparing paper` |
| `embedding_status=embedding` | `Preparing AI search` |
| `paper_map_not_found` | `No Paper Map generated yet` |
| `failed` | `Could not complete this step` |

Wording rule:

- primary UI should use user language
- advanced details may mention technical terms only when necessary

## 5. Internal Details Blacklist

These must not appear in the primary UI:

- `chunk_id`
- raw UUIDs
- `embedding_status`
- `retrieval_trace_json`
- `vector_score`
- `lexical_score`
- `final_score`
- `provider`
- `pgvector`
- `Redis`
- `RQ`
- backend route names
- raw JSON

These may appear only in collapsed advanced details if useful:

- passage index
- evidence scores
- retrieval task/query
- technical grounding trace

## 6. Ask Panel Hierarchy

### Primary

- question input
- answer card
- citations / sources

### Secondary collapsed

- evidence passages
- evidence scores
- retrieval details

Ask should feel like:

- a paper question tool
- grounded and source-aware

Ask should not feel like:

- a free-form chatbot
- an ops/debug console

## 7. Paper Map Hierarchy

### Primary

- one-sentence summary hero card
- `Research Problem`
- `Contributions`
- `Method Pipeline`
- `Experiments`
- `Limitations`
- `Suggested Reading Path`
- `Key Terms`

### Secondary

- `Sources`
- `How this map was grounded` collapsed details

Paper Map should feel like:

- a structured reading guide
- a paper-understanding surface

It should not look like:

- a JSON payload rendered into cards
- a trace console with summaries attached

## 8. Visual System

Use the existing Next.js + TypeScript + Tailwind/CSS stack only.

### Background

- warm, quiet, low-contrast workspace background
- should support long reading sessions
- avoid dashboard-like harsh contrast

### Card style

- layered paper/tool surfaces
- soft borders
- moderate depth
- clear separation between primary and secondary cards

### Border radius

- rounded but not playful
- large enough to feel modern
- consistent across panels, cards, and controls

### Spacing scale

- generous vertical spacing between major areas
- tighter spacing inside metadata/details
- repeated rhythm across:
  - headers
  - cards
  - lists
  - controls

### Typography hierarchy

- workspace title: strong but not hero-page marketing
- section titles: readable, editorial, paper-oriented
- body text: calm and scan-friendly
- secondary metadata: visibly muted

### Button style

- one obvious primary action per context
- secondary actions should read as supportive, not competing
- generation / retry actions should be visually clear

### Badge style

- compact
- status-signaling
- consistent across panels
- not overloaded with internal state names

### Citation chip style

- small inline chips
- readable but lightweight
- should support scanning without dominating the section text

### Empty / loading / error states

- readable, calm, and product-facing
- explain what to do next
- keep backend-specific wording secondary

## 9. Stage 4C-1 Implementation Checklist

- extract `PaperMapPanel`
- extract `PaperMapSectionCard`
- extract `CitationChip` / `SourceCard` style building blocks
- extract or polish `AskAnswerPanel`
- move retrieval trace into collapsed details
- move evidence passages into collapsed details
- remove internal fields from primary UI
- normalize buttons, badges, and cards
- tighten spacing and section hierarchy
- improve empty / loading / error states
- preserve all real API functionality

## 10. Non-goals

- no `Notes`
- no `Export`
- no `PDF.js`
- no backend changes
- no fake data
- no new libraries
- no metrics
