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
          <p className="eyebrow">正在进入工作台</p>
          <h1>PaperPilot</h1>
          <p className="support-copy">正在读取本地访问状态。</p>
        </section>
      </main>
    );
  }

  return (
    <main className="gate-shell">
      <section className="gate-card">
        <h1>PaperPilot</h1>
        <p className="gate-subtitle">论文阅读工作台</p>
        <p className="support-copy">
          输入访问令牌后即可上传论文、查看解析内容、提问并生成论文地图。
        </p>
        <form className="gate-form" onSubmit={onSubmit}>
          <label className="field">
            <span>访问令牌</span>
            <input
              type="password"
              value={tokenInput}
              onChange={(event) => onTokenInputChange(event.target.value)}
              placeholder="输入 PAPERPILOT_ACCESS_TOKEN"
            />
          </label>
          <button type="submit" className="primary-action">
            进入工作台
          </button>
        </form>
        {errorMessage ? <p className="banner error">{errorMessage}</p> : null}
        <div className="gate-signals">
          <div>
            <strong>上传论文</strong>
            <p>支持 PDF 上传与论文库管理。</p>
          </div>
          <div>
            <strong>AI 提问</strong>
            <p>基于当前论文进行引用式回答。</p>
          </div>
          <div>
            <strong>论文地图</strong>
            <p>生成结构化阅读指引。</p>
          </div>
        </div>
      </section>
    </main>
  );
}
