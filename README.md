# PaperPilot：学术 PDF 智能阅读工作台

PaperPilot 是一个面向学术论文阅读场景的本地 AI 阅读工作台。用户可以上传学术 PDF，系统会完成论文解析、AI 检索准备、基于论文内容的问答、论文地图生成，并支持在同一界面中对照 PDF 原文阅读。

项目围绕“真实论文阅读流程”设计：从上传论文、理解论文结构、提出问题、查看回答，到回到 PDF 原文进行对照阅读，尽量减少用户在 PDF、笔记、聊天工具和检索结果之间来回切换的成本。

---

## 功能特性

### 论文库与多论文管理

- 支持上传多篇 PDF 论文。
- 每篇论文拥有独立的解析状态、AI 检索状态、问答历史和论文地图。
- 切换论文时只展示当前论文自己的内容，避免不同论文之间的数据串扰。
- 支持删除论文，并同步清理后端数据与本地上传文件。

### PDF 原文阅读

- 在工作台中直接查看 PDF 原文。
- 论文地图、问答结果与 PDF 阅读区域位于同一产品界面中。
- 用户可以在“论文地图”和“原文 PDF”之间切换，便于对照阅读。

### AI 检索准备

- 使用 PyMuPDF 解析 PDF 文本。
- 按页保留论文内容，并切分为可检索的 passages。
- 使用 DashScope `text-embedding-v4` 生成向量。
- 使用 PostgreSQL + pgvector 持久化存储向量。
- 支持 hybrid retrieval，将向量检索与词法检索结合。

### 论文问答

- 支持中文提问。
- 系统会先从当前论文中检索相关内容，再调用 Qwen 生成回答。
- 回答面向论文阅读任务组织，而不是简单返回检索片段。
- 问答历史按论文独立保存，刷新页面后仍可恢复。

### 论文地图

论文地图用于帮助用户快速建立对论文的整体理解，包含：

- 一句话总结
- 研究问题
- 核心贡献
- 方法流程
- 实验与结论
- 局限性与不确定点
- 阅读建议

论文地图会被持久化保存，避免重复生成带来的 token 消耗。

---

## 界面预览

请将项目截图放在以下目录：

```text
docs/assets/screenshots/
```

推荐截图文件：

```text
docs/assets/screenshots/1.png
docs/assets/screenshots/2.png
docs/assets/screenshots/3.png
docs/assets/screenshots/4.png
```

### 论文工作台

![论文工作台](docs/assets/screenshots/1.png)

### PDF 原文阅读

![PDF 原文阅读](docs/assets/screenshots/2.png)

### 论文问答

![论文问答](docs/assets/screenshots/3.png)

### 论文地图

![论文地图](docs/assets/screenshots/4.png)

---

## 技术栈

### 前端

- Next.js
- React
- TypeScript
- 原生 CSS / CSS Modules 风格组织

### 后端

- FastAPI
- SQLAlchemy
- Alembic
- Pydantic Settings

### 数据库与任务队列

- PostgreSQL
- pgvector
- Redis
- RQ Worker

### PDF 与 RAG

- PyMuPDF：PDF 文本解析
- 自定义 chunking：保留页码范围与段落内容
- PostgreSQL full-text search：词法检索
- pgvector：向量检索
- Hybrid Retrieval：融合向量检索与词法检索

### 大模型与 Embedding

- DashScope / Qwen
- QA 模型：`qwen-plus`
- Paper Map 模型：`qwen-plus`
- Embedding 模型：`text-embedding-v4`
- 向量维度：1536

---

## 本地运行指南

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd paperpilot
```

### 2. 检查基础环境

推荐环境：

```text
Ubuntu 22.04
Python 3.11
Node.js 20+
npm 10+
Docker
Docker Compose v2
```

检查版本：

```bash
python --version
node -v
npm -v
docker --version
docker compose version
```

### 3. 创建 Python 环境

后端要求 Python 3.11。你可以任选一种方式准备环境：

```bash
# 方式 A：conda
conda create -n paperpilot-py311 python=3.11 -y
conda activate paperpilot-py311

# 方式 B：venv
python3.11 -m venv .venv
source .venv/bin/activate
```

只要最终 `python --version` 显示 3.11 即可。

### 4. 配置环境变量

在项目根目录复制环境变量模板：

```bash
cp .env.example .env
```

打开 `.env`，确认至少包含以下配置：

```env
PAPERPILOT_ACCESS_TOKEN=change-me-local-beta-token

DATABASE_URL=postgresql+psycopg://paperpilot:paperpilot@localhost:5432/paperpilot
REDIS_URL=redis://localhost:6379/0
UPLOAD_DIR=./storage/uploads

DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
DASHSCOPE_API_KEY=your_dashscope_api_key

QA_PROVIDER=dashscope
PAPER_MAP_PROVIDER=dashscope
EMBEDDING_PROVIDER=dashscope

QA_MODEL=qwen-plus
PAPER_MAP_MODEL=qwen-plus
EMBEDDING_MODEL=text-embedding-v4
EMBEDDING_DIMENSION=1536
```

说明：

- `PAPERPILOT_ACCESS_TOKEN` 是本地访问令牌。前端首次进入时需要输入该 token。
- `DASHSCOPE_API_KEY` 需要从阿里云百炼 / DashScope 控制台获取。
- 后端 API 进程和 RQ Worker 都需要加载同一个 `.env`。

### 5. 启动 PostgreSQL 和 Redis

在项目根目录执行：

```bash
docker compose up -d postgres redis
```

检查服务状态：

```bash
docker compose ps
```

正常情况下应看到：

```text
paperpilot-postgres   Up   healthy
paperpilot-redis      Up
```

### 6. 安装后端依赖

```bash
cd backend
conda activate paperpilot-py311
pip install -e .
```

### 7. 执行数据库迁移

```bash
alembic upgrade head
```

检查当前 migration：

```bash
alembic current
```

### 8. 启动后端 API

新开一个终端：

```bash
cd paperpilot/backend
conda activate paperpilot-py311

set -a
source ../.env
set +a

uvicorn app.main:app --reload
```

后端默认运行在：

```text
http://127.0.0.1:8000
```

健康检查：

```bash
curl -i http://127.0.0.1:8000/api/health
```

### 9. 启动后台 Worker

再开一个终端：

```bash
cd paperpilot/backend
conda activate paperpilot-py311

set -a
source ../.env
set +a

rq worker --url redis://localhost:6379/0 paperpilot
```

Worker 负责执行 PDF 解析、embedding 生成等后台任务。

### 10. 安装并启动前端

再开一个终端：

```bash
cd paperpilot/frontend
npm install
npm run dev
```

前端默认运行在：

```text
http://127.0.0.1:3000
```

打开浏览器访问：

```bash
xdg-open http://127.0.0.1:3000
```

---

## 使用流程

### 1. 输入访问令牌

进入页面后输入 `.env` 中配置的：

```text
PAPERPILOT_ACCESS_TOKEN
```

默认示例：

```text
change-me-local-beta-token
```

### 2. 上传论文 PDF

在左侧论文库上传 PDF。上传成功后，系统会创建论文记录并进入解析流程。

### 3. 等待解析完成

解析完成后，论文会进入可阅读状态。系统会保存论文页文本和 passages，为后续 AI 检索做准备。

### 4. 准备 AI 检索

点击“准备 AI 检索”。系统会调用 DashScope `text-embedding-v4` 为论文 passages 生成 embedding，并写入 PostgreSQL + pgvector。

### 5. 进行论文问答

在右侧问答区域输入中文问题，例如：

```text
这篇论文主要解决什么问题？
这篇论文的核心方法是什么？
这篇论文相比已有方法的创新点在哪里？
实验结果说明了什么？
这篇论文有哪些局限性？
```

系统会基于当前论文内容进行检索，并调用 Qwen 生成回答。

### 6. 生成论文地图

点击“生成论文地图”。系统会生成中文论文阅读指引，帮助用户快速理解论文结构和重点。

### 7. 对照 PDF 原文阅读

中间区域支持查看 PDF 原文。用户可以在论文地图、问答结果和 PDF 原文之间切换，完成更自然的论文阅读流程。

---

## 常见问题

### 1. `401 invalid_beta_access_token`

前端输入的访问令牌与 `.env` 中的 `PAPERPILOT_ACCESS_TOKEN` 不一致。

检查：

```bash
grep PAPERPILOT_ACCESS_TOKEN .env
```

重新输入相同 token。

### 2. `beta_access_not_configured`

后端进程没有读取到 `PAPERPILOT_ACCESS_TOKEN`。

重新加载 `.env` 并启动后端：

```bash
cd backend
set -a
source ../.env
set +a

uvicorn app.main:app --reload
```

### 3. `database_unavailable`

常见原因：

- PostgreSQL 容器未启动
- `DATABASE_URL` 配置错误
- 数据库 migration 未执行

检查容器：

```bash
docker compose ps
```

执行 migration：

```bash
cd backend
alembic upgrade head
```

### 4. 上传后一直处于解析中

通常是 RQ Worker 没有启动。

启动 worker：

```bash
cd backend
conda activate paperpilot-py311

set -a
source ../.env
set +a

rq worker --url redis://localhost:6379/0 paperpilot
```

### 5. `embedding failed`

常见原因：

- `DASHSCOPE_API_KEY` 错误
- DashScope 账号未开通对应模型
- `EMBEDDING_PROVIDER` 未设置为 `dashscope`
- Worker 启动时没有加载 `.env`
- 网络代理配置错误

检查当前后端配置：

```bash
cd backend
conda activate paperpilot-py311

set -a
source ../.env
set +a

python - <<'PY'
from app.core.config import get_settings

s = get_settings()
print("qa_provider =", s.qa_provider)
print("paper_map_provider =", s.paper_map_provider)
print("embedding_provider =", s.embedding_provider)
print("qa_model =", s.qa_model)
print("paper_map_model =", s.paper_map_model)
print("embedding_model =", s.embedding_model)
print("embedding_dimension =", s.embedding_dimension)
print("dashscope_key_present =", s.dashscope_api_key is not None)
PY
```

### 6. DashScope `invalid_api_key`

API Key 不正确，或当前账号没有对应模型访问权限。

建议确认：

- 使用阿里云百炼 / DashScope 控制台生成的 API Key。
- `.env` 中没有多余空格、引号或换行。
- 后端 API 和 RQ Worker 都已经重新加载 `.env`。
- 国内版和国际版账号、地域、计费状态保持一致。

### 7. 代理报错：`Unknown scheme for proxy URL URL('socks://...')`

当前 HTTP client 不接受 `socks://` 形式的代理地址。可以使用 HTTP 代理格式：

```bash
export HTTP_PROXY=http://127.0.0.1:7897
export HTTPS_PROXY=http://127.0.0.1:7897
export NO_PROXY=localhost,127.0.0.1
```

如果不需要代理，清理代理变量：

```bash
unset HTTP_PROXY
unset HTTPS_PROXY
unset ALL_PROXY
unset http_proxy
unset https_proxy
unset all_proxy
```

然后重新启动后端和 worker。

### 8. 前端无法连接后端

确认后端正在运行：

```bash
curl -i http://127.0.0.1:8000/api/health
```

默认前端访问后端地址：

```text
http://127.0.0.1:8000
```

---

## 项目目录

```text
paperpilot/
├── backend/                 # FastAPI 后端
│   ├── app/
│   │   ├── api/             # API 路由
│   │   ├── core/            # 配置
│   │   ├── db/              # 数据库连接
│   │   ├── models/          # SQLAlchemy 模型
│   │   ├── parsers/         # PDF 解析
│   │   ├── providers/       # LLM / Embedding Provider
│   │   ├── rag/             # chunking / retrieval / prompt 逻辑
│   │   ├── repositories/    # 数据访问层
│   │   ├── schemas/         # Pydantic Schema
│   │   ├── services/        # 业务服务
│   │   └── workers/         # RQ 后台任务
│   ├── alembic/             # 数据库迁移
│   ├── scripts/             # 脚本
│   └── tests/               # 后端测试
├── frontend/                # Next.js 前端
│   └── src/
│       ├── app/
│       ├── components/
│       └── lib/
├── docs/                    # 项目文档与截图
├── storage/                 # 本地上传文件目录
├── docker-compose.yml       # Postgres / Redis 本地基础设施
├── .env.example             # 环境变量模板
└── README.md
```

---

## 开发检查命令

### 后端检查

```bash
cd backend
conda activate paperpilot-py311

python -m compileall app scripts
pytest tests
```

### 前端检查

```bash
cd frontend
npm run lint
```

### Docker Compose 检查

```bash
docker compose config
```

---

## License

本项目用于学术 PDF 阅读、RAG 应用工程与 AI 产品化实践。
