# PaperPilot

PaperPilot 是一个面向学术 PDF 的 AI 阅读工作台，也是一个以真实论文阅读为核心的 RAG 产品化项目。

它帮助用户完成这条固定闭环：

上传论文 → 解析与切分 → 生成论文地图 → 基于证据问答 → 对照原文阅读 → 保存笔记 → 导出 Markdown

## 核心能力

- PDF 上传与论文库管理
- 多论文隔离，按论文独立保存问答、论文地图与笔记
- 原文 PDF 阅读与页码跳转
- 解析、chunk 持久化与 AI 检索准备
- 基于 DashScope / Qwen 的 grounded QA
- 论文地图生成与查看
- 真实评测与报告

## 技术栈

- 前端：Next.js / TypeScript / Tailwind CSS / shadcn/ui
- 后端：FastAPI / SQLAlchemy / Alembic / Pydantic v2
- 数据库：PostgreSQL 16 + pgvector
- 队列：Redis + RQ
- PDF 解析：PyMuPDF
- LLM 路线：DashScope / Qwen
- Embedding：DashScope `text-embedding-v4`，1536 维

## 本地启动

### 1. 克隆仓库

```bash
git clone <你的仓库地址>
cd paperpilot
```

### 2. 准备 Python 3.11 环境

后端使用 Python 3.11。你可以任选一种方式准备环境：

```bash
# 方式 A：conda
conda create -n paperpilot-py311 python=3.11 -y
conda activate paperpilot-py311

# 方式 B：venv
python3.11 -m venv .venv
source .venv/bin/activate
```

只要最终 `python --version` 显示 3.11 即可。

### 3. 配置环境变量

复制模板并在项目根目录生成 `.env`：

```bash
cp .env.example .env
```

至少需要配置这些字段：

```env
PAPERPILOT_ACCESS_TOKEN=change-me-local-beta-token
DASHSCOPE_API_KEY=your-dashscope-api-key

QA_PROVIDER=dashscope
PAPER_MAP_PROVIDER=dashscope
EMBEDDING_PROVIDER=dashscope

QA_MODEL=qwen-plus
PAPER_MAP_MODEL=qwen-plus
EMBEDDING_MODEL=text-embedding-v4
EMBEDDING_DIMENSION=1536

PAPERPILOT_OUTBOUND_PROXY=
PAPERPILOT_TRUST_ENV_PROXY=false
```

如果你需要本地代理，请使用 HTTP/HTTPS 代理端口，例如：

```env
PAPERPILOT_OUTBOUND_PROXY=http://127.0.0.1:7899
```

### 4. 启动基础依赖

```bash
docker compose up -d postgres redis
```

### 5. 初始化数据库

```bash
cd backend
alembic upgrade head
```

### 6. 启动后端 API

```bash
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 7. 启动后台 worker

另开一个终端：

```bash
cd backend
rq worker
```

### 8. 启动前端

另开一个终端：

```bash
cd frontend
npm install
npm run dev
```

### 9. 打开浏览器

访问：

```text
http://127.0.0.1:3000
```

## 截图

下面这些截图路径已预留，图片可按相同文件名放入对应目录：

- 工作台：![workspace](docs/assets/screenshots/workspace.png)
- PDF 阅读器：![pdf_viewer](docs/assets/screenshots/pdf_viewer.png)
- QA 面板：![qa](docs/assets/screenshots/qa.png)
- 论文地图：![paper_map](docs/assets/screenshots/paper_map.png)
- 评测报告：![eval_report](docs/assets/screenshots/eval_report.png)

## 真实评测结果

真实评测输入、输出和报告规范见 `eval/README.md` 与 `docs/14_REAL_EVALUATION_PLAN.md`。
评测结果应来自真实论文、真实问题集和真实输出，不应把合成 smoke 结果写成产品结论。

## 常见问题排查

### 401 `invalid_beta_access_token`

- 检查 `PAPERPILOT_ACCESS_TOKEN` 是否与前端请求头中的 beta token 一致。
- 确认浏览器和后端使用的是同一个 token。

### `beta_access_not_configured`

- 检查后端 `.env` 中是否配置了 `PAPERPILOT_ACCESS_TOKEN`。
- 修改后重启后端进程。

### `database_unavailable`

- 检查 PostgreSQL 容器是否已启动。
- 执行 `docker compose ps` 查看 `postgres` 状态。
- 确认 `DATABASE_URL` 指向当前本机数据库。

### Redis / worker 未启动

- PaperPilot 的后台任务依赖 Redis 和 RQ worker。
- 先确认 `docker compose up -d redis` 已成功，再启动 `rq worker`。

### `embedding failed`

- 检查 `DASHSCOPE_API_KEY` 是否有效。
- 检查 `EMBEDDING_PROVIDER=dashscope`、`EMBEDDING_MODEL=text-embedding-v4`、`EMBEDDING_DIMENSION=1536` 是否一致。

### `DashScope invalid_api_key`

- 通常是 API Key 填错、过期或未生效。
- 重新确认 `.env` 中的 `DASHSCOPE_API_KEY`。

### 代理 `socks://` 问题

- PaperPilot 的出站代理只推荐 HTTP/HTTPS 代理。
- 不要把 `ALL_PROXY=socks://...` 直接继承给模型服务。
- 推荐写法：

```env
PAPERPILOT_OUTBOUND_PROXY=http://127.0.0.1:7899
PAPERPILOT_TRUST_ENV_PROXY=false
```

- 如果你使用系统代理，请确保 `HTTP_PROXY` / `HTTPS_PROXY` 是可用的 HTTP(S) 代理地址。

## 目录说明

- `backend/`：FastAPI 后端、任务队列、RAG、评测脚本
- `frontend/`：Next.js 前端工作台
- `docs/`：产品、架构、评测与部署文档
- `eval/`：真实评测输入与输出
- `storage/`：本地 PDF、chunk、笔记与持久化文件
