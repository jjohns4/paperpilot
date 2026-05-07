type TokenGateProps = {
  isHydrated: boolean;
  tokenInput: string;
  errorMessage: string | null;
  onTokenInputChange: (value: string) => void;
  onSubmit: (event: React.FormEvent<HTMLFormElement>) => void;
};

export function TokenGate({
  isHydrated,
  tokenInput,
  errorMessage,
  onTokenInputChange,
  onSubmit,
}: TokenGateProps) {
  if (!isHydrated) {
    return (
      <main className="gate-shell">
        <section className="gate-card">
          <p className="eyebrow">Preparing workspace</p>
          <h1>AI Reading Workspace for Academic PDFs</h1>
          <p className="support-copy">
            Loading the local private beta access state for this browser.
          </p>
        </section>
      </main>
    );
  }

  return (
    <main className="gate-shell">
      <section className="gate-card">
        <p className="eyebrow">Private beta access</p>
        <h1>AI Reading Workspace for Academic PDFs</h1>
        <p className="support-copy">
          PaperPilot is a private beta reading workspace for academic PDFs.
          This gate is not full authentication. It stores a beta access token
          locally so the app can call protected paper APIs.
        </p>
        <form className="gate-form" onSubmit={onSubmit}>
          <label className="field">
            <span>Beta access token</span>
            <input
              type="password"
              value={tokenInput}
              onChange={(event) => onTokenInputChange(event.target.value)}
              placeholder="Enter PAPERPILOT_ACCESS_TOKEN"
            />
          </label>
          <button type="submit" className="primary-action">
            Enter private beta
          </button>
        </form>
        {errorMessage ? <p className="banner error">{errorMessage}</p> : null}
        <div className="gate-signals">
          <div>
            <strong>Current stage</strong>
            <p>Protected upload, parsing, pages, and chunks preview.</p>
          </div>
          <div>
            <strong>Data boundary</strong>
            <p>Do not upload sensitive or private documents.</p>
          </div>
          <div>
            <strong>Road ahead</strong>
            <p>Citation-grounded QA comes after retrieval and answer grounding.</p>
          </div>
        </div>
      </section>
    </main>
  );
}
