# 教育知识库 RAG 系统 — 可实施技术文档

> 版本：v1.0  
> 日期：2026-05-08  
> 适用范围：MVP 版本开发实施

---

## 1. 项目概述

### 1.1 项目背景与目标

建设面向教育培训场景的智能知识库系统，接入课程资料、项目文档、教学讲义、题库与题目等内容，提供课程介绍检索、文档片段检索、题库检索与知识问答能力。系统支持多轮对话、流式输出、历史记录管理，并具备良好的扩展性。

### 1.2 核心功能范围

| 功能模块 | 功能描述 |
|---------|---------|
| 内容导入 | 支持多格式文件导入，任务状态追踪，元数据管理 |
| 课程检索 | 按课程名、项目名、知识点查找，返回列表、详情、章节结构 |
| 文档检索 | 定位课程/项目文档片段，返回来源信息 |
| 题库检索 | 查询题目详情，返回内容、题型、选项、答案与解析 |
| 知识问答 | 基于知识库生成答案，标明来源；无结果时联网搜索并标注 |
| 交互能力 | 单轮问答、多轮对话、SSE 流式输出、24h 历史记录 |

---

## 2. 总体架构设计

### 2.1 架构全景

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              用户层 (User Layer)                              │
│  ┌──────────────────────┐              ┌──────────────────────┐              │
│  │   资料导入页面        │              │   知识查询页面        │              │
│  │   (Vue 3 + Element   │              │   (Vue 3 + Element   │              │
│  │    Plus)             │              │    Plus + SSE)       │              │
│  └──────────┬───────────┘              └──────────┬───────────┘              │
└─────────────┼─────────────────────────────────────┼──────────────────────────┘
              │                                     │
              │  HTTPS / SSE                        │
              ▼                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            接入层 (Gateway Layer)                             │
│                      Nginx (反向代理 / 静态资源托管)                            │
└─────────────────────────────────────────────────────────────────────────────┘
              │                                     │
              ▼                                     ▼
┌─────────────────────────┐              ┌─────────────────────────┐
│      导入服务            │              │      查询服务            │
│   (FastAPI / Python)     │              │   (FastAPI / Python)     │
│   • 文件接收             │              │   • 检索路由             │
│   • 格式解析             │              │   • RAG 编排             │
│   • 任务调度             │              │   • LLM 调用             │
│   • 向量化入库           │              │   • 多轮对话管理         │
│   • 进度推送             │              │   • 历史记录管理         │
└───────────┬─────────────┘              └───────────┬─────────────┘
            │                                        │
            │         ┌──────────────────┐           │
            │         │   用户服务        │◄──────────┘
            │         │  (FastAPI)        │
            │         │  • 注册/登录      │
            │         │  • JWT 鉴权       │
            │         │  • 用户信息       │
            │         └──────────────────┘
            │                                        │
            ▼                                        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           数据与基础设施层                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │
│  │  MySQL   │  │  Milvus  │  │ MongoDB  │  │  MinIO   │  │  Redis       │  │
│  │  (关系   │  │  (向量   │  │ (对话    │  │ (对象    │  │ (缓存/       │  │
│  │   数据)  │  │   检索)  │  │  历史)   │  │  存储)   │  │  会话状态)   │  │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
              ▲
              │
┌─────────────────────────────────────────────────────────────────────────────┐
│                          外部依赖层 (External Layer)                           │
│  ┌──────────────────────────────┐    ┌────────────────────────────────────┐  │
│  │   Moonshot API (kimi-k2.6)    │    │   搜索引擎 / MCP 工具              │  │
│  │   • Embedding API             │    │   • 联网搜索（无结果时兜底）        │  │
│  │   • Chat Completion API       │    │   • 结果标注为"网上资料查找"       │  │
│  └──────────────────────────────┘    └────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 服务拆分与职责

| 服务名 | 职责 | 部署形态 | 端口 |
|-------|------|---------|------|
| `ingestion-service` | 文件上传、格式解析、文档分块、Embedding 生成、Milvus 写入、任务状态管理 | Docker 容器 | 8001 |
| `query-service` | 查询路由、混合检索、Rerank、Prompt 组装、LLM 流式调用、SSE 输出、历史记录读写 | Docker 容器 | 8002 |
| `auth-service` | 用户注册、登录、JWT 签发与校验、用户信息管理 | Docker 容器 | 8003 |
| `nginx-gateway` | 反向代理、负载均衡（预留）、前端静态资源托管、CORS 处理 | Docker 容器 | 80 / 443 |
| `frontend` | Vue 3 编译产物，由 Nginx 托管 | 静态资源 | 80 |

### 2.3 核心数据流

#### 2.3.1 导入数据流

```
用户上传文件 → Nginx → ingestion-service
    → 1. 写入 MinIO (原始文件)
    → 2. 写入 MySQL (文件元数据、任务记录)
    → 3. 异步解析 (Celery / 线程池)
        → 格式转换 → 段落切分 → 语义切分 → 生成 Embedding
        → 写入 Milvus (向量 + 元数据)
        → 更新 MySQL (分块记录、任务进度)
    → 4. 失败重试机制 (任务完成后自动重试失败项)
    → 5. WebSocket / 轮询 返回进度给前端
```

#### 2.3.2 查询数据流

```
用户提问 → Nginx → query-service
    → 1. 鉴权 (JWT 校验)
    → 2. 检索模式路由 (课程检索 / 文档检索 / 题库检索 / 知识问答)
    → 3. 知识问答模式：
        → 查询改写（结合历史对话，从 MongoDB 读取）
        → 混合检索 (Milvus 向量检索 + MySQL 全文检索)
        → 元数据过滤 (如指定课程/章节)
        → Rerank 重排序
        → 组装 Prompt (标注来源类型)
        → 调用 Moonshot API (SSE 流式)
        → 接收流式结果 → SSE 推送给前端
        → 保存对话历史到 MongoDB
    → 4. 无检索结果时：
        → 调用搜索引擎 / MCP 工具联网搜索
        → 标注来源为"网上资料查找回答"
        → 流式返回
```

---

## 3. 技术栈选型与版本

### 3.1 技术栈清单

| 层级 | 组件 | 版本 | 选型理由 |
|-----|------|------|---------|
| 前端 | Vue 3 | ^3.4.x | 组合式 API，性能优异，生态成熟 |
| 前端 | Element Plus | ^2.7.x | 与 Vue 3 深度适配，组件丰富 |
| 前端 | Pinia | ^2.1.x | 状态管理，TypeScript 友好 |
| 前端 | Axios | ^1.6.x | HTTP 客户端 |
| 前端 | marked | ^12.x | Markdown 渲染（题目、文档展示） |
| 后端 | Python | 3.11 | 性能与生态平衡 |
| 后端 | FastAPI | ^0.110.x | 异步原生、自动 Swagger、性能高 |
| 后端 | Uvicorn | ^0.29.x | ASGI 服务器，支持 HTTP/2、WebSocket |
| 后端 | SQLAlchemy | ^2.0.x | ORM，支持异步 (asyncpg) |
| 后端 | Celery | ^5.3.x | 异步任务队列（文档解析、向量化） |
| 后端 | Redis | ^7.x | Celery Broker + 缓存 + 会话状态 |
| 关系数据库 | MySQL | 8.0 | 稳定成熟，支持全文检索 (InnoDB + ngram) |
| 向量数据库 | Milvus | 2.4.x | 高性能分布式向量检索，支持混合检索、标量过滤 |
| 文档数据库 | MongoDB | 7.0.x | 灵活 schema，适合对话历史存储 |
| 对象存储 | MinIO | RELEASE.2024 | S3 兼容 API，私有化部署 |
| 文档解析 | python-docx | ^1.1.x | Word 解析 |
| 文档解析 | PyPDF2 / pdfplumber | ^3.0.x / ^0.10.x | PDF 文本与表格提取 |
| 文档解析 | python-pptx | ^1.0.x | PPT 解析 |
| 文档解析 | BeautifulSoup4 | ^4.12.x | HTML 解析 |
| 文档解析 | Pillow | ^10.x | 图片元数据提取（OCR 可选） |
| Embedding | Moonshot API | - | 统一使用 kimi-k2.6 的 embedding 能力，或使用开源模型 bge-large-zh-v1.5 |
| Rerank | bge-reranker-large | - | 开源中文重排序模型，通过 HuggingFace Transformers 本地部署 |
| LLM | Moonshot API | - | kimi-k2.6，SSE 流式输出 |
| 搜索兜底 | MCP / SerpAPI | - | 联网搜索能力（知识库无结果时） |
| 部署 | Docker | ^25.x | 容器化标准方案 |
| 部署 | Docker Compose | ^2.24.x | 单机多服务编排 |
| 反向代理 | Nginx | ^1.25.x | 高性能反向代理与静态资源服务 |

### 3.2 关键外部接口

#### 3.2.1 Moonshot API 配置

```yaml
# 配置项
llm:
  provider: moonshot
  base_url: "https://api.moonshot.cn/anthropic"
  api_key: "${MOONSHOT_API_KEY}"  # 环境变量注入，禁止硬编码
  model: "kimi-k2.6"
  embedding_model: "kimi-embedding-v1"  # 若 Moonshot 提供 embedding 接口；否则使用本地 bge
  max_tokens: 4096
  temperature: 0.3
  top_p: 0.9
  timeout: 60
```

> **安全注意**：API Key 必须通过 Docker 环境变量或 Docker Secrets 注入，禁止提交到代码仓库。

---

## 4. 数据模型设计

### 4.1 MySQL 关系模型

#### 4.1.1 数据库：`edu_rag`

**用户表 `users`**

```sql
CREATE TABLE users (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    username        VARCHAR(64) NOT NULL UNIQUE COMMENT '用户名',
    email           VARCHAR(128) NOT NULL UNIQUE COMMENT '邮箱',
    password_hash   VARCHAR(255) NOT NULL COMMENT 'bcrypt 哈希密码',
    role            ENUM('student', 'assistant', 'operator', 'admin') DEFAULT 'student' COMMENT '角色',
    is_active       TINYINT(1) DEFAULT 1 COMMENT '是否启用',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_username (username),
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';
```

**课程表 `courses`**

```sql
CREATE TABLE courses (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    course_name     VARCHAR(255) NOT NULL COMMENT '课程名称',
    course_code     VARCHAR(64) NOT NULL UNIQUE COMMENT '课程编码',
    description     TEXT COMMENT '课程简介',
    target_audience VARCHAR(255) COMMENT '适用人群',
    prerequisites   TEXT COMMENT '先修要求',
    chapter_structure JSON COMMENT '章节结构（JSON数组）',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_course_name (course_name),
    INDEX idx_course_code (course_code),
    FULLTEXT INDEX ft_description (description) WITH PARSER ngram
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='课程表';
```

**项目表 `projects`**

```sql
CREATE TABLE projects (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    project_name    VARCHAR(255) NOT NULL COMMENT '项目名称',
    project_code    VARCHAR(64) NOT NULL UNIQUE COMMENT '项目编码',
    course_id       BIGINT UNSIGNED COMMENT '关联课程ID',
    description     TEXT COMMENT '项目简介',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_project_name (project_name),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目表';
```

**导入任务表 `ingestion_tasks`**

```sql
CREATE TABLE ingestion_tasks (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    task_name       VARCHAR(255) NOT NULL COMMENT '任务名称',
    created_by      BIGINT UNSIGNED NOT NULL COMMENT '创建人用户ID',
    status          ENUM('pending', 'processing', 'partial_success', 'success', 'failed') DEFAULT 'pending' COMMENT '任务状态',
    total_files     INT DEFAULT 0 COMMENT '总文件数',
    success_files   INT DEFAULT 0 COMMENT '成功文件数',
    failed_files    INT DEFAULT 0 COMMENT '失败文件数',
    retry_files     INT DEFAULT 0 COMMENT '待重试文件数',
    error_log       JSON COMMENT '错误记录（文件级）',
    started_at      DATETIME COMMENT '开始时间',
    completed_at    DATETIME COMMENT '完成时间',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_status (status),
    INDEX idx_created_by (created_by),
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='导入任务表';
```

**文件元数据表 `documents`**

```sql
CREATE TABLE documents (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    task_id         BIGINT UNSIGNED NOT NULL COMMENT '所属导入任务',
    file_name       VARCHAR(500) NOT NULL COMMENT '原始文件名',
    file_type       ENUM('pdf', 'word', 'ppt', 'markdown', 'txt', 'html', 'image') NOT NULL COMMENT '文件类型',
    file_size       BIGINT NOT NULL COMMENT '文件大小（字节）',
    minio_path      VARCHAR(1000) NOT NULL COMMENT 'MinIO 存储路径',
    minio_url       VARCHAR(1000) COMMENT 'MinIO 访问 URL',
    content_type    ENUM('course_intro', 'doc_fragment', 'project_material', 'question') NOT NULL COMMENT '内容类型',
    course_id       BIGINT UNSIGNED COMMENT '关联课程ID',
    project_id      BIGINT UNSIGNED COMMENT '关联项目ID',
    chapter_name    VARCHAR(255) COMMENT '章节名称',
    question_bank_name VARCHAR(255) COMMENT '题库名称',
    source_path     VARCHAR(1000) COMMENT '来源路径或资源链接',
    parse_status    ENUM('pending', 'parsing', 'chunking', 'embedding', 'success', 'failed', 'retrying') DEFAULT 'pending' COMMENT '解析状态',
    parse_error     TEXT COMMENT '解析错误信息',
    retry_count     INT DEFAULT 0 COMMENT '重试次数',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_task_id (task_id),
    INDEX idx_file_type (file_type),
    INDEX idx_content_type (content_type),
    INDEX idx_course_id (course_id),
    INDEX idx_project_id (project_id),
    INDEX idx_parse_status (parse_status),
    FOREIGN KEY (task_id) REFERENCES ingestion_tasks(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文件元数据表';
```

**文档分块表 `chunks`**

```sql
CREATE TABLE chunks (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    document_id     BIGINT UNSIGNED NOT NULL COMMENT '所属文档',
    chunk_index     INT NOT NULL COMMENT '分块序号',
    chunk_text      LONGTEXT NOT NULL COMMENT '分块文本内容',
    char_start      INT COMMENT '在原文中的起始字符位置',
    char_end        INT COMMENT '在原文中的结束字符位置',
    milvus_id       VARCHAR(64) COMMENT 'Milvus 中的主键 ID',
    embedding_status ENUM('pending', 'success', 'failed') DEFAULT 'pending' COMMENT '向量化状态',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_document_id (document_id),
    INDEX idx_milvus_id (milvus_id),
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文档分块表';
```

**题目表 `questions`**

```sql
CREATE TABLE questions (
    id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    document_id     BIGINT UNSIGNED NOT NULL COMMENT '关联原始文件',
    question_code   VARCHAR(128) NOT NULL COMMENT '题目编码',
    question_type   ENUM('single_choice', 'multiple_choice', 'true_false', 'fill_blank', 'short_answer') NOT NULL COMMENT '题型',
    content         TEXT NOT NULL COMMENT '题目内容',
    options         JSON COMMENT '选项（JSON数组，适用于选择题）',
    answer          TEXT COMMENT '答案',
    explanation     TEXT COMMENT '解析',
    course_id       BIGINT UNSIGNED COMMENT '归属课程',
    question_bank_name VARCHAR(255) COMMENT '题库名称',
    difficulty      TINYINT COMMENT '难度等级 1-5',
    knowledge_points JSON COMMENT '知识点标签',
    milvus_id       VARCHAR(64) COMMENT 'Milvus 向量 ID',
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_question_code (question_code),
    INDEX idx_question_type (question_type),
    INDEX idx_course_id (course_id),
    INDEX idx_question_bank (question_bank_name),
    FULLTEXT INDEX ft_content (content) WITH PARSER ngram,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='题目表';
```

#### 4.1.2 全文检索配置

```sql
-- 配置 ngram 分词（最小词长 2，最大词长 4，适合中文）
SET GLOBAL innodb_ft_min_token_size=2;

-- 已有表重建全文索引（如需要）
ALTER TABLE courses ADD FULLTEXT INDEX ft_description (description) WITH PARSER ngram;
ALTER TABLE chunks ADD FULLTEXT INDEX ft_chunk_text (chunk_text) WITH PARSER ngram;
ALTER TABLE questions ADD FULLTEXT INDEX ft_content (content) WITH PARSER ngram;
```

### 4.2 Milvus Collection 设计

使用 Milvus 2.4 及以上版本，采用 **Collection-per-content-type** 或 **统一 Collection + 分区键** 策略。推荐采用 **统一 Collection + `content_type` 分区键**，简化管理。

#### 4.2.1 Collection：`edu_knowledge`

| 字段名 | 数据类型 | 说明 |
|-------|---------|------|
| `id` | VARCHAR(64) | 主键，UUID 生成 |
| `chunk_id` | VARCHAR(64) | 关联 MySQL chunks.id 或 questions.id |
| `content_type` | VARCHAR(32) | 内容类型：`course_intro` / `doc_fragment` / `project_material` / `question` |
| `course_id` | VARCHAR(32) | 课程 ID（字符串形式，便于过滤） |
| `project_id` | VARCHAR(32) | 项目 ID |
| `chapter_name` | VARCHAR(255) | 章节名 |
| `question_bank_name` | VARCHAR(255) | 题库名 |
| `question_type` | VARCHAR(32) | 题型（仅题目类型） |
| `file_name` | VARCHAR(500) | 来源文件名 |
| `text` | VARCHAR(65535) | 原始文本（存储用于重排序和展示） |
| `embedding` | FLOAT_VECTOR(1024) | 向量（维度取决于 Embedding 模型；如使用 bge-large-zh 为 1024） |

**Schema 定义（Python SDK）**：

```python
from pymilvus import FieldSchema, CollectionSchema, DataType

fields = [
    FieldSchema(name="id", dtype=DataType.VARCHAR, max_length=64, is_primary=True),
    FieldSchema(name="chunk_id", dtype=DataType.VARCHAR, max_length=64),
    FieldSchema(name="content_type", dtype=DataType.VARCHAR, max_length=32),
    FieldSchema(name="course_id", dtype=DataType.VARCHAR, max_length=32),
    FieldSchema(name="project_id", dtype=DataType.VARCHAR, max_length=32),
    FieldSchema(name="chapter_name", dtype=DataType.VARCHAR, max_length=255),
    FieldSchema(name="question_bank_name", dtype=DataType.VARCHAR, max_length=255),
    FieldSchema(name="question_type", dtype=DataType.VARCHAR, max_length=32),
    FieldSchema(name="file_name", dtype=DataType.VARCHAR, max_length=500),
    FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=65535),
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=1024),
]

schema = CollectionSchema(fields, description="教育知识库向量存储", enable_dynamic_field=True)
```

**索引配置**：

```python
from pymilvus import Collection

collection = Collection("edu_knowledge")

# IVF_FLAT 索引，适合 10万 以内数据量，查询精度高
index_params = {
    "metric_type": "COSINE",
    "index_type": "IVF_FLAT",
    "params": {"nlist": 128}
}
collection.create_index(field_name="embedding", index_params=index_params)

# 为标量字段创建索引以加速过滤
collection.create_index(field_name="content_type")
collection.create_index(field_name="course_id")
```

### 4.3 MongoDB 数据模型

数据库：`edu_rag_chat`

Collection：`chat_histories`

```json
{
  "_id": "ObjectId",
  "user_id": "bigint_string",
  "session_id": "uuid_v4",
  "messages": [
    {
      "role": "user",
      "content": "用户提问内容",
      "timestamp": "2026-05-08T10:00:00Z",
      "retrieval_mode": "knowledge_qa",
      "sources": []
    },
    {
      "role": "assistant",
      "content": "助手回答内容（完整内容，非流式片段）",
      "timestamp": "2026-05-08T10:00:05Z",
      "source_type": "system_knowledge",
      "citations": [
        {
          "chunk_id": "xxx",
          "file_name": "课程介绍.md",
          "course_name": "Python 入门",
          "chapter_name": "第一章"
        }
      ]
    }
  ],
  "created_at": "2026-05-08T10:00:00Z",
  "updated_at": "2026-05-08T10:05:00Z",
  "ttl": "2026-05-09T10:00:00Z"
}
```

**TTL 索引配置**：

```javascript
db.chat_histories.createIndex({ "ttl": 1 }, { expireAfterSeconds: 0 });
```

> 说明：写入时计算 `ttl = created_at + 24h`，MongoDB 自动清理过期数据。

### 4.4 MinIO Bucket 设计

| Bucket 名 | 用途 | 生命周期策略 |
|----------|------|------------|
| `edu-rag-raw` | 存储用户上传的原始文件 | 长期保留 |
| `edu-rag-parsed` | 存储解析后的文本/中间产物 | 保留 30 天后清理 |

**对象路径规范**：

```
edu-rag-raw/
  └── {task_id}/
      └── {document_id}_{original_filename}

edu-rag-parsed/
  └── {task_id}/
      └── {document_id}.json    # 解析后的结构化内容
```

---

## 5. 服务层详细设计

### 5.1 导入服务 (ingestion-service)

#### 5.1.1 模块结构

```
ingestion-service/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI 入口
│   ├── config.py               # 配置管理 (pydantic-settings)
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py             # 依赖注入
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── upload.py       # 上传接口
│   │       └── tasks.py        # 任务查询接口
│   ├── core/
│   │   ├── security.py         # JWT 校验（仅验证，不生成）
│   │   └── exceptions.py       # 自定义异常
│   ├── models/                 # SQLAlchemy ORM 模型
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── task.py
│   │   ├── document.py
│   │   ├── chunk.py
│   │   └── question.py
│   ├── schemas/                # Pydantic 模型
│   │   ├── __init__.py
│   │   ├── upload.py
│   │   └── task.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── upload_service.py   # 上传逻辑
│   │   ├── parse_service.py    # 解析编排
│   │   ├── chunk_service.py    # 分块逻辑
│   │   ├── embed_service.py    # Embedding 生成
│   │   └── task_service.py     # 任务状态管理
│   ├── parsers/                # 各类文件解析器
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── pdf_parser.py
│   │   ├── word_parser.py
│   │   ├── ppt_parser.py
│   │   ├── markdown_parser.py
│   │   ├── html_parser.py
│   │   ├── txt_parser.py
│   │   └── image_parser.py     # 提取元数据，可选 OCR
│   ├── workers/
│   │   ├── __init__.py
│   │   └── celery_app.py       # Celery 配置
│   ├── db/
│   │   ├── __init__.py
│   │   └── session.py          # 异步数据库会话
│   └── clients/
│       ├── __init__.py
│       ├── minio_client.py
│       ├── milvus_client.py
│       └── moonshot_client.py
├── alembic/                    # 数据库迁移
├── tests/
├── Dockerfile
├── requirements.txt
└── celery_worker.sh            # Celery 启动脚本
```

#### 5.1.2 核心接口

**POST /api/v1/upload** — 单文件/多文件上传

```python
class UploadRequest(BaseModel):
    task_name: str
    content_type: ContentTypeEnum  # 内容类型
    course_id: Optional[int] = None
    project_id: Optional[int] = None
    chapter_name: Optional[str] = None
    question_bank_name: Optional[str] = None

# Response
class UploadResponse(BaseModel):
    task_id: int
    uploaded_files: List[DocumentSchema]
    message: str
```

**POST /api/v1/upload/batch** — 批量导入（API/脚本方式）

```python
class BatchUploadRequest(BaseModel):
    task_name: str
    files: List[FileUrlSchema]     # 预上传的 MinIO URL 或 Base64
    metadata: BatchMetadataSchema
```

**GET /api/v1/tasks/{task_id}** — 查询任务状态与进度

```python
class TaskStatusResponse(BaseModel):
    task_id: int
    task_name: str
    status: TaskStatusEnum
    total_files: int
    success_files: int
    failed_files: int
    retry_files: int
    file_details: List[FileProgressSchema]  # 每个文件的详细状态
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
```

#### 5.1.3 文档解析流程

```
文件上传 → 保存 MinIO → 创建 document 记录 (status=pending)
  → Celery Task: parse_document
    → 根据 file_type 选择 Parser
    → 提取纯文本和结构化信息
    → 更新 document.parse_status = 'parsing'
    → 保存解析结果到 MinIO (edu-rag-parsed)
    → 触发 chunk_document Task
      → 读取解析结果
      → 段落切分（按换行、标题标记）
      → 语义切分（对超长段落按语义边界切分，chunk_size=512, overlap=50）
      → 写入 chunks 表
      → 更新 document.parse_status = 'chunking'
      → 触发 embed_document Task
        → 读取所有 chunks
        → 批量调用 Embedding API (batch=32)
        → 写入 Milvus (edu_knowledge collection)
        → 更新 chunk.embedding_status = 'success'
        → 更新 document.parse_status = 'success'
        → 更新 task 进度计数
```

#### 5.1.4 分块策略细节

**阶段一：段落切分**

- 按 Markdown 标题（`#`, `##` 等）切分
- 按空行切分（适用于 TXT、HTML 转换后文本）
- 按 PPT 单页切分
- 按 PDF 段落切分（保持段落完整性）

**阶段二：语义切分**

- 对阶段一产生的 chunk，若长度超过 `MAX_CHUNK_SIZE=512 tokens`，进行语义切分
- 使用语义边界检测（句号、分号、列表项结尾）寻找最佳切分点
- 相邻 chunk 之间保留 `OVERLAP_SIZE=50 tokens` 重叠，保证上下文连续性

**阶段三：元数据注入**

- 每个 chunk 关联元数据：`course_id`, `project_id`, `chapter_name`, `file_name`, `content_type`
- 题目类型 chunk 额外注入：`question_type`, `question_bank_name`, `question_code`

#### 5.1.5 失败重试机制

```python
class RetryPolicy:
    max_retries = 3
    retry_delays = [30, 120, 300]  # 秒：第一次30s后，第二次2min后，第三次5min后

# 流程：
# 1. 初次解析失败 → document.parse_status = 'failed', retry_count = 1
# 2. 任务整体完成（所有文件处理完毕）后，扫描 retry_count < max_retries 的 failed 记录
# 3. 自动发起重试任务（Celery delay）
# 4. 重试成功 → status = 'success'
# 5. 重试仍失败 → status = 'failed', 标记为最终失败，更新 task.failed_files
# 6. 前端通过 task 接口获取最终失败列表
```

### 5.2 查询服务 (query-service)

#### 5.2.1 模块结构

```
query-service/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── query.py        # 查询接口（含 SSE）
│   │       ├── history.py      # 历史记录接口
│   │       └── search.py       # 检索接口（非流式，供直接检索场景）
│   ├── core/
│   │   ├── security.py
│   │   ├── prompts.py          # Prompt 模板管理
│   │   └── exceptions.py
│   ├── models/
│   │   └── __init__.py         # 仅引用 ingestion-service 的公共 schema（或独立定义）
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── query.py
│   │   └── history.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── query_service.py    # 查询编排核心
│   │   ├── retrieval_service.py # 检索服务（混合检索）
│   │   ├── rerank_service.py   # 重排序服务
│   │   ├── llm_service.py      # LLM 调用封装
│   │   ├── history_service.py  # 历史记录读写
│   │   └── web_search_service.py # 联网搜索兜底
│   ├── retrievers/
│   │   ├── __init__.py
│   │   ├── milvus_retriever.py
│   │   └── mysql_fulltext.py   # MySQL 全文检索
│   ├── db/
│   │   ├── __init__.py
│   │   ├── mysql_session.py
│   │   └── mongo_session.py
│   └── clients/
│       ├── __init__.py
│       ├── milvus_client.py
│       ├── mongo_client.py
│       ├── moonshot_client.py
│       └── search_client.py    # MCP / SerpAPI 客户端
├── tests/
├── Dockerfile
└── requirements.txt
```

#### 5.2.2 核心接口

**POST /api/v1/query/chat** — 知识问答（SSE 流式）

```python
class ChatRequest(BaseModel):
    query: str
    mode: RetrievalModeEnum = "knowledge_qa"  # course_search / doc_search / question_search / knowledge_qa
    session_id: Optional[str] = None           # 多轮对话必填
    filters: Optional[SearchFilters] = None    # 元数据过滤条件
    stream: bool = True                        # 默认流式

class SearchFilters(BaseModel):
    course_id: Optional[int] = None
    project_id: Optional[int] = None
    chapter_name: Optional[str] = None
    question_bank_name: Optional[str] = None
    content_type: Optional[List[str]] = None
```

**SSE 响应格式**：

```
event: start
data: {"session_id": "uuid", "status": "retrieving"}

event: retrieval
data: {"sources": [{"file_name": "...", "course_name": "...", "text": "..."}], "source_type": "system_knowledge"}

event: delta
data: {"content": "这是", "finish_reason": null}

event: delta
data: {"content": "回答的第一部分", "finish_reason": null}

event: done
data: {"content": "", "finish_reason": "stop", "citations": [...]}
```

**GET /api/v1/history** — 查询当前用户历史会话列表

```python
class HistoryListResponse(BaseModel):
    sessions: List[SessionSummary]
    total: int
```

**GET /api/v1/history/{session_id}** — 查询单会话详情

```python
class SessionDetailResponse(BaseModel):
    session_id: str
    messages: List[MessageSchema]
    created_at: datetime
```

### 5.3 RAG 检索流程设计

#### 5.3.1 混合检索流程

```
用户提问
  ├── 1. 查询改写（Query Rewriting）
  │     → 结合 MongoDB 中的历史对话（最近 5 轮）
  │     → 生成独立查询（消除指代和省略）
  │     → 例："它是什么意思？" → "RAG 中的 Embedding 是什么意思？"
  │
  ├── 2. 并行检索
  │     ├── 2a. Milvus 向量检索
  │     │     → Embedding 生成（与入库时同一模型）
  │     │     → search_vectors(top_k=20, filters=...)
  │     │     → 返回 [{id, text, score, metadata}]
  │     │
  │     └── 2b. MySQL 全文检索
  │           → MATCH(chunk_text) AGAINST('+关键词' IN BOOLEAN MODE)
  │           → 或 ngram 全文检索（如配置）
  │           → 返回 [{chunk_id, text, score}]
  │
  ├── 3. 结果融合（Fusion）
  │     → RRF (Reciprocal Rank Fusion): score = Σ 1/(k + rank)
  │     → 合并去重，取 Top 20
  │
  ├── 4. Rerank 重排序
  │     → 使用 bge-reranker-large
  │     → 输入：query + 每个候选 chunk 的 text
  │     → 输出：相关性分数
  │     → 取 Top 5 作为最终上下文
  │
  └── 5. Prompt 组装
        → 系统 Prompt + 检索上下文 + 用户问题
        → 标注 source_type: "system_knowledge"
```

#### 5.3.2 Prompt 模板设计

**系统 Prompt（知识库问答）**：

```
你是教育知识库的智能助教，基于系统检索到的资料回答问题。

【回答要求】
1. 严格基于以下提供的参考资料回答，不要编造信息。
2. 如果参考资料不足以回答问题，请明确说明"知识库中未找到相关信息"。
3. 回答时引用来源，格式为 [^1^]、[^2^]。
4. 在回答末尾标注："本回答基于系统知识库检索"

【参考资料】
{context}

【历史对话】
{history}
```

**系统 Prompt（联网搜索兜底）**：

```
知识库中未检索到与该问题直接相关的内容，以下为通过网络搜索获取的参考信息。

【网络参考】
{web_search_results}

【回答要求】
1. 基于网络资料组织回答，需客观准确。
2. 在回答开头明确标注："【网上资料查找回答】以下内容来自网络搜索，仅供参考。"
3. 在回答末尾标注信息来源网址。
```

#### 5.3.3 联网搜索兜底流程

```
混合检索结果为空（或最高 rerank 分数 < 阈值 0.5）
  → 触发 web_search_service.search(query)
    → 方式 A：MCP 工具调用（如配置了 search-mcp-server）
    → 方式 B：SerpAPI / Bing Search API
    → 获取 Top 3 搜索结果摘要
    → 组装 Prompt（网上资料查找回答模板）
    → 调用 LLM 生成答案
    → SSE 流式返回，标注 source_type: "web_search"
```

---

## 6. 用户服务 (auth-service)

### 6.1 职责

- 用户注册（用户名/邮箱 + 密码）
- 用户登录（返回 JWT Access Token + Refresh Token）
- JWT 校验（被 ingestion-service 和 query-service 依赖）
- 用户信息查询

### 6.2 接口设计

**POST /api/v1/auth/register**

```python
class RegisterRequest(BaseModel):
    username: str          # 3-64字符，字母数字下划线
    email: str             # 有效邮箱格式
    password: str          # 8-32字符，包含字母和数字

class RegisterResponse(BaseModel):
    user_id: int
    username: str
    message: str
```

**POST /api/v1/auth/login**

```python
class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    access_token: str      # JWT, 有效期 2 小时
    refresh_token: str     # JWT, 有效期 7 天
    token_type: str = "bearer"
    user: UserInfoSchema
```

**POST /api/v1/auth/refresh**

```python
class RefreshRequest(BaseModel):
    refresh_token: str

class RefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
```

**GET /api/v1/auth/me** — 获取当前登录用户信息

### 6.3 JWT 设计

```python
# Payload
{
  "sub": "user_id",
  "username": "xxx",
  "role": "student",
  "iat": 1715155200,
  "exp": 1715162400  # 2h
}
```

### 6.4 密码安全

- 使用 `bcrypt` 算法哈希存储，cost factor = 12
- 禁止明文传输密码（全站 HTTPS）
- 登录失败 5 次后锁定账号 15 分钟（Redis 计数）

---

## 7. 前端设计

### 7.1 技术栈

| 技术 | 版本 | 用途 |
|-----|------|------|
| Vue 3 | ^3.4.x | 框架 |
| Element Plus | ^2.7.x | UI 组件库 |
| Pinia | ^2.1.x | 状态管理 |
| Vue Router | ^4.3.x | 路由 |
| Axios | ^1.6.x | HTTP 客户端 |
| marked | ^12.x | Markdown 渲染 |
| highlight.js | ^11.x | 代码高亮 |
| @element-plus/icons-vue | ^2.3.x | 图标 |

### 7.2 页面结构

```
┌─────────────────────────────────────────────────────────────────┐
│  Layout (带侧边栏)                                               │
│  ┌────────────┬──────────────────────────────────────────────┐  │
│  │  Sidebar   │  Main Content                                │  │
│  │            │                                              │  │
│  │  🏠 首页    │  ┌────────────────────────────────────────┐  │  │
│  │  📤 导入    │  │  Header (模式切换 Tab)                  │  │  │
│  │  💬 查询    │  │  [课程检索] [文档检索] [题库检索] [知识问答] │  │  │
│  │  📜 历史    │  └────────────────────────────────────────┘  │  │
│  │  ⚙️ 设置    │                                              │  │
│  │            │  ┌────────────────────────────────────────┐  │  │
│  │            │  │  Chat Area / Search Results            │  │  │
│  │            │  │                                        │  │  │
│  │            │  │  ┌──────────┐                          │  │  │
│  │            │  │  │ 用户消息  │                          │  │  │
│  │            │  │  └──────────┘                          │  │  │
│  │            │  │  ┌──────────────────────────────────┐  │  │  │
│  │            │  │  │ 助手消息 (Markdown + 引用卡片)     │  │  │  │
│  │            │  │  │ [来源: 课程A > 第一章 > xxx.md]    │  │  │  │
│  │            │  │  └──────────────────────────────────┘  │  │  │
│  │            │  └────────────────────────────────────────┘  │  │
│  │            │                                              │  │
│  │            │  ┌────────────────────────────────────────┐  │  │
│  │            │  │  Input Area                             │  │  │
│  │            │  │  [输入框...              ] [发送] [停止] │  │  │
│  │            │  └────────────────────────────────────────┘  │  │
│  │            │                                              │  │
│  └────────────┴──────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### 7.3 路由设计

| 路由 | 页面 | 说明 |
|-----|------|------|
| `/login` | 登录页 | 用户名/密码登录，支持跳转注册 |
| `/register` | 注册页 | 用户名/邮箱/密码注册 |
| `/` | 查询页（默认） | 知识问答主界面，含模式切换 |
| `/ingest` | 资料导入页 | 文件上传、任务进度、历史任务 |
| `/history` | 历史记录页 | 会话列表、会话详情 |

### 7.4 资料导入页面设计

#### 7.4.1 页面布局

```
┌──────────────────────────────────────────────────────────────┐
│  资料导入                                                    │
├──────────────────────────────────────────────────────────────┤
│  ┌────────────────────────────────────────────────────────┐  │
│  │  上传区域 (el-upload, drag + drop)                      │  │
│  │  支持：拖拽上传 / 点击选择 / 文件夹批量上传                │  │
│  │  文件类型：PDF, Word, PPT, MD, TXT, HTML, 图片          │  │
│  │  限制：单文件 ≤ 50MB，单次 ≤ 20 个文件                   │  │
│  └────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  元数据配置表单                                         │  │
│  │  • 内容类型 [下拉：课程介绍/文档片段/项目资料/题目]       │  │
│  │  • 关联课程 [下拉选择 / 搜索]                            │  │
│  │  • 关联项目 [下拉选择 / 搜索]                            │  │
│  │  • 章节名称 [输入框]                                     │  │
│  │  • 题库名称 [输入框，题目类型时必填]                      │  │
│  └────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  当前任务进度                                           │  │
│  │  ┌────────────┬────────────┬────────────┬───────────┐  │  │
│  │  │ 文件名      │ 状态        │ 阶段        │ 操作      │  │  │
│  │  ├────────────┼────────────┼────────────┼───────────┤  │  │
│  │  │ a.pdf      │ 处理中      │ 向量化      │ -         │  │  │
│  │  │ b.md       │ 成功        │ 已完成      │ 查看      │  │  │
│  │  │ c.docx     │ 失败        │ 解析错误    │ 重试/详情 │  │  │
│  │  └────────────┴────────────┴────────────┴───────────┘  │  │
│  │  总体进度: [████████████████░░░░] 75% (3/4 完成)         │  │
│  └────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  历史任务列表                                           │  │
│  │  • 支持分页、按状态筛选、按时间排序                       │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

#### 7.4.2 进度展示粒度

每个文件的详细阶段：

| 阶段 | 状态图标 | 说明 |
|-----|---------|------|
| 待处理 | ⏳ | 已上传，等待处理 |
| 文件保存 | 📥 | 写入 MinIO 中 |
| 格式解析 | 🔍 | PDF/Word 等解析中 |
| 段落切分 | ✂️ | 按段落切分 |
| 语义切分 | 🧩 | 语义边界切分 |
| 向量化 | 🧬 | Embedding 生成中 |
| 入库 | 💾 | 写入 Milvus |
| 完成 | ✅ | 全部成功 |
| 失败 | ❌ | 某阶段出错，显示错误信息 |
| 重试中 | 🔄 | 自动重试中 |

前端通过轮询（每 2s）`GET /api/v1/tasks/{task_id}` 获取最新进度。

### 7.5 查询页面设计

#### 7.5.1 模式切换

顶部 Tab 切换四种检索模式：

1. **课程检索**：输入课程名/关键词，返回课程列表卡片（课程名、简介、适合人群、章节数）
2. **文档检索**：输入知识点，返回文档片段卡片（来源文件、课程、章节、匹配片段高亮）
3. **题库检索**：输入题目关键词/题型，返回题目卡片（题干、题型、选项、展开查看答案解析）
4. **知识问答**：对话式交互，支持流式输出、引用来源展示、重新生成

#### 7.5.2 对话界面组件

```
┌──────────────────────────────────────────────────────────────┐
│  知识问答                                                    │
├──────────────────────────────────────────────────────────────┤
│  ┌────────────────────────────────────────────────────────┐  │
│  │  系统提示：我是你的智能学习助手，可以帮你查询课程、文档和题目 │  │
│  └────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  💬 用户：Python 有哪些入门课程？                        │  │
│  └────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  🤖 助手：                                              │  │
│  │  以下是 Python 相关的入门课程：                          │  │
│  │  1. Python 编程入门 ...                                 │  │
│  │  2. Python 数据分析基础 ...                             │  │
│  │                                                         │  │
│  │  📚 来源：[课程介绍.md] [Python 入门 > 第一章]           │  │
│  │  🏷️ 本回答基于系统知识库检索                             │  │
│  └────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  💬 用户：它适合什么人群？                               │  │
│  └────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  🤖 助手：                                              │  │
│  │  该课程适合编程零基础的学生...                           │  │
│  │  （多轮对话，携带上下文）                                │  │
│  └────────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  [输入框...                        ] [发送] [清空]      │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

#### 7.5.3 SSE 接收处理

```typescript
// 前端 SSE 处理示例
const eventSource = new EventSource(`/api/v1/query/chat?token=${jwt}`);

eventSource.addEventListener('start', (e) => {
    // 显示"检索中..."
});

eventSource.addEventListener('retrieval', (e) => {
    // 展示引用来源卡片
    const data = JSON.parse(e.data);
    showCitations(data.sources);
});

eventSource.addEventListener('delta', (e) => {
    // 追加流式文本
    const data = JSON.parse(e.data);
    appendMessage(data.content);
});

eventSource.addEventListener('done', (e) => {
    // 结束，保存会话
    eventSource.close();
});

eventSource.addEventListener('error', (e) => {
    // 显示错误提示
    showError('服务暂时不可用，请稍后重试');
    eventSource.close();
});
```

---

## 8. Docker 部署方案

### 8.1 服务编排 (docker-compose.yml)

```yaml
version: "3.8"

services:
  # ── 前端 & 网关 ──
  nginx:
    image: nginx:1.25-alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./frontend/dist:/usr/share/nginx/html:ro
    depends_on:
      - ingestion-service
      - query-service
      - auth-service
    networks:
      - edu-rag-net

  # ── 后端服务 ──
  ingestion-service:
    build:
      context: ./ingestion-service
      dockerfile: Dockerfile
    container_name: ingestion-service
    ports:
      - "8001:8000"
    environment:
      - DATABASE_URL=mysql+aiomysql://edu_user:edu_pass@mysql:3306/edu_rag
      - MILVUS_HOST=milvus-standalone
      - MILVUS_PORT=19530
      - MINIO_ENDPOINT=minio:9000
      - MINIO_ACCESS_KEY=minioadmin
      - MINIO_SECRET_KEY=minioadmin
      - REDIS_URL=redis://redis:6379/0
      - MOONSHOT_API_KEY=${MOONSHOT_API_KEY}
      - MOONSHOT_BASE_URL=https://api.moonshot.cn/anthropic
    depends_on:
      - mysql
      - milvus-standalone
      - minio
      - redis
    networks:
      - edu-rag-net
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000

  ingestion-worker:
    build:
      context: ./ingestion-service
      dockerfile: Dockerfile
    container_name: ingestion-worker
    environment:
      - DATABASE_URL=mysql+aiomysql://edu_user:edu_pass@mysql:3306/edu_rag
      - MILVUS_HOST=milvus-standalone
      - MILVUS_PORT=19530
      - MINIO_ENDPOINT=minio:9000
      - MINIO_ACCESS_KEY=minioadmin
      - MINIO_SECRET_KEY=minioadmin
      - REDIS_URL=redis://redis:6379/0
      - MOONSHOT_API_KEY=${MOONSHOT_API_KEY}
      - MOONSHOT_BASE_URL=https://api.moonshot.cn/anthropic
    depends_on:
      - mysql
      - milvus-standalone
      - minio
      - redis
    networks:
      - edu-rag-net
    command: celery -A app.workers.celery_app worker --loglevel=info --concurrency=4

  query-service:
    build:
      context: ./query-service
      dockerfile: Dockerfile
    container_name: query-service
    ports:
      - "8002:8000"
    environment:
      - DATABASE_URL=mysql+aiomysql://edu_user:edu_pass@mysql:3306/edu_rag
      - MONGO_URL=mongodb://mongo:27017/edu_rag_chat
      - MILVUS_HOST=milvus-standalone
      - MILVUS_PORT=19530
      - REDIS_URL=redis://redis:6379/0
      - MOONSHOT_API_KEY=${MOONSHOT_API_KEY}
      - MOONSHOT_BASE_URL=https://api.moonshot.cn/anthropic
      - WEB_SEARCH_API_KEY=${WEB_SEARCH_API_KEY}  # 如使用 SerpAPI
    depends_on:
      - mysql
      - mongo
      - milvus-standalone
      - redis
    networks:
      - edu-rag-net
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000

  auth-service:
    build:
      context: ./auth-service
      dockerfile: Dockerfile
    container_name: auth-service
    ports:
      - "8003:8000"
    environment:
      - DATABASE_URL=mysql+aiomysql://edu_user:edu_pass@mysql:3306/edu_rag
      - REDIS_URL=redis://redis:6379/1
      - JWT_SECRET=${JWT_SECRET}
    depends_on:
      - mysql
      - redis
    networks:
      - edu-rag-net
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000

  # ── 数据层 ──
  mysql:
    image: mysql:8.0
    container_name: edu-mysql
    environment:
      - MYSQL_ROOT_PASSWORD=rootpass
      - MYSQL_DATABASE=edu_rag
      - MYSQL_USER=edu_user
      - MYSQL_PASSWORD=edu_pass
    volumes:
      - mysql_data:/var/lib/mysql
      - ./mysql/init:/docker-entrypoint-initdb.d:ro
    ports:
      - "3306:3306"
    networks:
      - edu-rag-net
    command: --default-authentication-plugin=mysql_native_password --innodb-ft-min-token-size=2

  mongo:
    image: mongo:7.0
    container_name: edu-mongo
    environment:
      - MONGO_INITDB_DATABASE=edu_rag_chat
    volumes:
      - mongo_data:/data/db
    ports:
      - "27017:27017"
    networks:
      - edu-rag-net

  redis:
    image: redis:7-alpine
    container_name: edu-redis
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    networks:
      - edu-rag-net

  minio:
    image: minio/minio:RELEASE.2024-05-01T01-11-10Z
    container_name: edu-minio
    environment:
      - MINIO_ROOT_USER=minioadmin
      - MINIO_ROOT_PASSWORD=minioadmin
    volumes:
      - minio_data:/data
    ports:
      - "9000:9000"
      - "9001:9001"  # Console
    networks:
      - edu-rag-net
    command: server /data --console-address ":9001"

  # ── Milvus 依赖 ──
  etcd:
    image: quay.io/coreos/etcd:v3.5.5
    container_name: milvus-etcd
    environment:
      - ETCD_AUTO_COMPACTION_MODE=revision
      - ETCD_AUTO_COMPACTION_RETENTION=1000
      - ETCD_QUOTA_BACKEND_BYTES=4294967296
    volumes:
      - etcd_data:/etcd
    networks:
      - edu-rag-net
    command: etcd -advertise-client-urls=http://127.0.0.1:2379 -listen-client-urls http://0.0.0.0:2379 --data-dir /etcd

  minio-milvus:
    image: minio/minio:RELEASE.2024-05-01T01-11-10Z
    container_name: milvus-minio
    environment:
      - MINIO_ROOT_USER=minioadmin
      - MINIO_ROOT_PASSWORD=minioadmin
    volumes:
      - minio_milvus_data:/data
    networks:
      - edu-rag-net
    command: server /data
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 30s
      timeout: 20s
      retries: 3

  milvus-standalone:
    image: milvusdb/milvus:v2.4.1
    container_name: milvus-standalone
    command: ["milvus", "run", "standalone"]
    environment:
      - ETCD_ENDPOINTS=etcd:2379
      - MINIO_ADDRESS=minio-milvus:9000
    volumes:
      - milvus_data:/var/lib/milvus
    ports:
      - "19530:19530"
      - "9091:9091"
    depends_on:
      - etcd
      - minio-milvus
    networks:
      - edu-rag-net

volumes:
  mysql_data:
  mongo_data:
  redis_data:
  minio_data:
  etcd_data:
  minio_milvus_data:
  milvus_data:

networks:
  edu-rag-net:
    driver: bridge
```

### 8.2 Nginx 配置

```nginx
upstream ingestion_backend {
    server ingestion-service:8000;
}

upstream query_backend {
    server query-service:8000;
}

upstream auth_backend {
    server auth-service:8000;
}

server {
    listen 80;
    server_name localhost;
    client_max_body_size 100M;

    # 前端静态资源
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }

    # API 路由
    location /api/v1/upload {
        proxy_pass http://ingestion_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 300s;
    }

    location /api/v1/tasks {
        proxy_pass http://ingestion_backend;
        proxy_set_header Host $host;
    }

    location /api/v1/query {
        proxy_pass http://query_backend;
        proxy_set_header Host $host;
        proxy_buffering off;  # SSE 必须关闭缓冲
        proxy_cache off;
    }

    location /api/v1/history {
        proxy_pass http://query_backend;
        proxy_set_header Host $host;
    }

    location /api/v1/auth {
        proxy_pass http://auth_backend;
        proxy_set_header Host $host;
    }

    # 开发环境可选：直接代理到前端 dev server
    # location /dev {
    #     proxy_pass http://host.docker.internal:5173;
    # }
}
```

### 8.3 环境变量模板 (.env)

```bash
# Moonshot LLM
MOONSHOT_API_KEY=sk-Z2PuBZPf9CyCj1TL1XlDPgBhX4lhpWSfdEnKEDhjVxiCe8l0
MOONSHOT_BASE_URL=https://api.moonshot.cn/anthropic

# JWT
JWT_SECRET=your-super-secret-jwt-key-change-in-production

# Web Search (Optional)
WEB_SEARCH_API_KEY=your-serpapi-key

# MySQL
MYSQL_ROOT_PASSWORD=rootpass
MYSQL_USER=edu_user
MYSQL_PASSWORD=edu_pass

# MinIO
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin
```

### 8.4 启动步骤

```bash
# 1. 克隆代码
cd /path/to/edu-rag

# 2. 创建环境变量文件
cp .env.example .env
# 编辑 .env，填入真实密钥

# 3. 构建并启动所有服务
docker-compose up -d --build

# 4. 初始化数据库（首次启动后执行）
docker-compose exec ingestion-service alembic upgrade head

# 5. 创建 MinIO Bucket
docker-compose exec minio mc alias set local http://localhost:9000 minioadmin minioadmin
docker-compose exec minio mc mb local/edu-rag-raw
docker-compose exec minio mc mb local/edu-rag-parsed

# 6. 初始化 Milvus Collection
docker-compose exec query-service python -m scripts.init_milvus

# 7. 验证服务
# 访问 http://localhost 打开前端
# Swagger API 文档：http://localhost:8001/docs (ingestion)
#                  http://localhost:8002/docs (query)
#                  http://localhost:8003/docs (auth)
```

---

## 9. 项目目录结构

```
edu-rag/
├── doc/                                    # 文档目录
│   ├── 需求说明.md
│   ├── ai交互回答.md
│   └── 教育RAG项目可实施技术文档.md       # 本文档
│
├── frontend/                               # 前端 (Vue 3)
│   ├── public/
│   ├── src/
│   │   ├── api/                            # API 接口封装
│   │   ├── assets/
│   │   ├── components/                     # 公共组件
│   │   │   ├── ChatMessage.vue
│   │   │   ├── CitationCard.vue
│   │   │   ├── FileUploader.vue
│   │   │   ├── TaskProgress.vue
│   │   │   └── ModeSwitch.vue
│   │   ├── composables/                    # 组合式函数
│   │   ├── router/
│   │   ├── stores/                         # Pinia 状态管理
│   │   ├── views/                          # 页面视图
│   │   │   ├── LoginView.vue
│   │   │   ├── RegisterView.vue
│   │   │   ├── QueryView.vue
│   │   │   ├── IngestView.vue
│   │   │   └── HistoryView.vue
│   │   ├── App.vue
│   │   └── main.ts
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
│
├── ingestion-service/                      # 导入服务
│   ├── app/
│   │   ├── api/
│   │   ├── clients/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── parsers/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── workers/
│   │   ├── config.py
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── celery_worker.sh
│
├── query-service/                          # 查询服务
│   ├── app/
│   │   ├── api/
│   │   ├── clients/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── retrievers/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── scripts/
│       └── init_milvus.py
│
├── auth-service/                           # 用户认证服务
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
│
├── nginx/                                  # Nginx 配置
│   └── nginx.conf
│
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 10. 接口详细设计

### 10.1 认证接口 (auth-service)

#### POST /api/v1/auth/register

**Request**：

```json
{
  "username": "zhangsan",
  "email": "zhangsan@example.com",
  "password": "EduRag2024"
}
```

**Response (200)**：

```json
{
  "user_id": 1,
  "username": "zhangsan",
  "message": "注册成功"
}
```

**Response (400)**：

```json
{
  "detail": "用户名已存在"
}
```

#### POST /api/v1/auth/login

**Request**：

```json
{
  "username": "zhangsan",
  "password": "EduRag2024"
}
```

**Response (200)**：

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "username": "zhangsan",
    "email": "zhangsan@example.com",
    "role": "student"
  }
}
```

#### POST /api/v1/auth/refresh

**Request**：

```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response (200)**：

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

#### GET /api/v1/auth/me

**Headers**：`Authorization: Bearer {access_token}`

**Response (200)**：

```json
{
  "id": 1,
  "username": "zhangsan",
  "email": "zhangsan@example.com",
  "role": "student",
  "is_active": true
}
```

### 10.2 导入接口 (ingestion-service)

#### POST /api/v1/upload

**Content-Type**：`multipart/form-data`

**Headers**：`Authorization: Bearer {access_token}`

**Form Data**：

| 字段 | 类型 | 必填 | 说明 |
|-----|------|------|------|
| `files` | File[] | 是 | 上传文件，支持多选 |
| `task_name` | string | 是 | 任务名称 |
| `content_type` | string | 是 | 内容类型枚举 |
| `course_id` | int | 否 | 关联课程 ID |
| `project_id` | int | 否 | 关联项目 ID |
| `chapter_name` | string | 否 | 章节名称 |
| `question_bank_name` | string | 否 | 题库名称 |

**Response (200)**：

```json
{
  "task_id": 101,
  "uploaded_files": [
    {
      "id": 1001,
      "file_name": "Python入门.md",
      "file_type": "markdown",
      "parse_status": "pending"
    }
  ],
  "message": "文件上传成功，正在处理中"
}
```

#### POST /api/v1/upload/batch

**Headers**：`Authorization: Bearer {access_token}`  
**Content-Type**：`application/json`

**Request**：

```json
{
  "task_name": "批量导入-2024春季课程",
  "files": [
    {
      "file_url": "http://minio:9000/edu-rag-raw/2024/spring/1.md",
      "file_name": "1.md",
      "file_type": "markdown"
    }
  ],
  "metadata": {
    "content_type": "course_intro",
    "course_id": 1,
    "chapter_name": "第一章"
  }
}
```

**Response**：同单文件上传。

#### GET /api/v1/tasks/{task_id}

**Headers**：`Authorization: Bearer {access_token}`

**Response (200)**：

```json
{
  "task_id": 101,
  "task_name": "导入Python课程资料",
  "status": "processing",
  "total_files": 5,
  "success_files": 2,
  "failed_files": 0,
  "retry_files": 0,
  "file_details": [
    {
      "document_id": 1001,
      "file_name": "Python入门.md",
      "status": "success",
      "stage": "已完成",
      "progress": 100,
      "error": null
    },
    {
      "document_id": 1002,
      "file_name": "练习题.md",
      "status": "processing",
      "stage": "向量化",
      "progress": 75,
      "error": null
    }
  ],
  "created_at": "2026-05-08T10:00:00Z",
  "started_at": "2026-05-08T10:00:02Z",
  "completed_at": null
}
```

#### GET /api/v1/tasks

**Query Parameters**：

| 参数 | 类型 | 默认值 | 说明 |
|-----|------|--------|------|
| `page` | int | 1 | 页码 |
| `page_size` | int | 10 | 每页条数 |
| `status` | string | - | 按状态筛选 |

### 10.3 查询接口 (query-service)

#### POST /api/v1/query/chat

**Headers**：

- `Authorization: Bearer {access_token}`
- `Content-Type: application/json`

**Request**：

```json
{
  "query": "Python 有哪些入门课程？",
  "mode": "knowledge_qa",
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "filters": {
    "content_type": ["course_intro", "doc_fragment"]
  },
  "stream": true
}
```

**SSE Response**：

```
event: start
data: {"session_id": "550e8400-e29b-41d4-a716-446655440000", "status": "retrieving"}

event: retrieval
data: {
  "sources": [
    {
      "chunk_id": "uuid-1",
      "file_name": "Python入门.md",
      "course_name": "Python 编程入门",
      "chapter_name": "课程介绍",
      "text": "Python 编程入门是一门面向零基础学员的课程...",
      "score": 0.92
    }
  ],
  "source_type": "system_knowledge"
}

event: delta
data: {"content": "Python", "finish_reason": null}

event: delta
data: {"content": " 编程入门是一门非常适合初学者的课程", "finish_reason": null}

event: done
data: {
  "content": "",
  "finish_reason": "stop",
  "citations": [
    {"chunk_id": "uuid-1", "file_name": "Python入门.md", "course_name": "Python 编程入门"}
  ]
}
```

#### POST /api/v1/search/courses

**Request**：

```json
{
  "keyword": "Python",
  "page": 1,
  "page_size": 10
}
```

**Response**：

```json
{
  "total": 3,
  "items": [
    {
      "course_id": 1,
      "course_name": "Python 编程入门",
      "course_code": "PY101",
      "description": "面向零基础学员的 Python 课程...",
      "target_audience": "编程零基础学生",
      "chapter_count": 12
    }
  ]
}
```

#### POST /api/v1/search/documents

**Request**：

```json
{
  "query": "RAG 向量检索原理",
  "filters": {
    "course_id": 1
  },
  "top_k": 10
}
```

**Response**：

```json
{
  "total": 5,
  "items": [
    {
      "chunk_id": "uuid-xxx",
      "text": "向量检索的核心思想是将文本转换为高维向量...",
      "course_name": "RAG 实战课程",
      "project_name": "智能问答系统",
      "chapter_name": "第三章：检索技术",
      "file_name": "检索技术.md",
      "score": 0.89
    }
  ]
}
```

#### POST /api/v1/search/questions

**Request**：

```json
{
  "keyword": "函数",
  "question_type": "single_choice",
  "question_bank_name": "Python 基础题库",
  "page": 1,
  "page_size": 20
}
```

**Response**：

```json
{
  "total": 15,
  "items": [
    {
      "question_id": 1001,
      "question_code": "PY-001",
      "question_type": "single_choice",
      "content": "以下哪个是 Python 函数的正确定义方式？",
      "options": ["def func():", "function func():", "func():", "define func():"],
      "answer": "A",
      "explanation": "在 Python 中，使用 def 关键字定义函数。",
      "course_name": "Python 编程入门",
      "question_bank_name": "Python 基础题库",
      "difficulty": 2
    }
  ]
}
```

### 10.4 历史记录接口 (query-service)

#### GET /api/v1/history

**Headers**：`Authorization: Bearer {access_token}`

**Query Parameters**：

| 参数 | 类型 | 默认值 | 说明 |
|-----|------|--------|------|
| `page` | int | 1 | 页码 |
| `page_size` | int | 20 | 每页条数 |

**Response**：

```json
{
  "total": 15,
  "sessions": [
    {
      "session_id": "550e8400-e29b-41d4-a716-446655440000",
      "first_message": "Python 有哪些入门课程？",
      "last_message_time": "2026-05-08T12:00:00Z",
      "message_count": 4
    }
  ]
}
```

#### GET /api/v1/history/{session_id}

**Response**：

```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "messages": [
    {
      "role": "user",
      "content": "Python 有哪些入门课程？",
      "timestamp": "2026-05-08T12:00:00Z"
    },
    {
      "role": "assistant",
      "content": "Python 编程入门是一门非常适合初学者的课程...",
      "timestamp": "2026-05-08T12:00:05Z",
      "source_type": "system_knowledge",
      "citations": [
        {"file_name": "Python入门.md", "course_name": "Python 编程入门"}
      ]
    }
  ],
  "created_at": "2026-05-08T12:00:00Z"
}
```

#### DELETE /api/v1/history/{session_id}

**Response**：`204 No Content`

---

## 11. 核心算法与策略

### 11.1 文档分块算法

```python
class DocumentChunker:
    MAX_CHUNK_SIZE = 512  # tokens（按中文字符估算约 700-800 字）
    OVERLAP_SIZE = 50     # tokens

    def chunk(self, text: str, metadata: dict) -> List[Chunk]:
        # 阶段一：段落切分
        paragraphs = self._split_by_paragraphs(text)

        chunks = []
        for para in paragraphs:
            if self._estimate_tokens(para) <= self.MAX_CHUNK_SIZE:
                chunks.append(Chunk(text=para, metadata=metadata))
            else:
                # 阶段二：语义切分
                sub_chunks = self._semantic_split(para)
                chunks.extend([Chunk(text=sc, metadata=metadata) for sc in sub_chunks])

        return chunks

    def _split_by_paragraphs(self, text: str) -> List[str]:
        """按 Markdown 标题、空行、PPT 分页等切分"""
        # 按 \n\n+ 切分，保留标题上下文
        parts = re.split(r'\n{2,}', text.strip())
        return [p.strip() for p in parts if p.strip()]

    def _semantic_split(self, text: str) -> List[str]:
        """在 MAX_CHUNK_SIZE 限制内，优先在语义边界切分"""
        sentences = re.split(r'(?<=[。；!?.])', text)
        chunks = []
        current = ""

        for sent in sentences:
            if self._estimate_tokens(current + sent) <= self.MAX_CHUNK_SIZE:
                current += sent
            else:
                if current:
                    chunks.append(current)
                current = sent

        if current:
            chunks.append(current)

        # 添加重叠
        return self._add_overlap(chunks)

    def _add_overlap(self, chunks: List[str]) -> List[str]:
        """相邻 chunk 之间添加重叠文本"""
        overlapped = []
        for i, chunk in enumerate(chunks):
            if i > 0:
                overlap_text = self._get_tail(chunks[i-1], self.OVERLAP_SIZE)
                chunk = overlap_text + chunk
            overlapped.append(chunk)
        return overlapped
```

### 11.2 混合检索融合算法 (RRF)

```python
def reciprocal_rank_fusion(
    vector_results: List[RetrievalResult],
    keyword_results: List[RetrievalResult],
    k: int = 60,
    top_n: int = 20
) -> List[RetrievalResult]:
    """
    RRF 融合算法
    score = Σ 1 / (k + rank)
    """
    scores = defaultdict(float)
    result_map = {}

    # 向量检索结果赋分
    for rank, res in enumerate(vector_results):
        scores[res.id] += 1.0 / (k + rank + 1)
        result_map[res.id] = res

    # 关键词检索结果赋分
    for rank, res in enumerate(keyword_results):
        scores[res.id] += 1.0 / (k + rank + 1)
        result_map[res.id] = res

    # 按分数排序
    sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)

    return [result_map[id] for id in sorted_ids[:top_n]]
```

### 11.3 Rerank 服务

```python
class RerankService:
    def __init__(self):
        # 使用 bge-reranker-large（HuggingFace）
        self.tokenizer = AutoTokenizer.from_pretrained("BAAI/bge-reranker-large")
        self.model = AutoModelForSequenceClassification.from_pretrained("BAAI/bge-reranker-large")
        self.model.eval()

    def rerank(self, query: str, candidates: List[str], top_k: int = 5) -> List[RerankResult]:
        pairs = [[query, cand] for cand in candidates]

        with torch.no_grad():
            inputs = self.tokenizer(
                pairs,
                padding=True,
                truncation=True,
                return_tensors='pt',
                max_length=512
            )
            scores = self.model(**inputs).logits.squeeze(-1)

        # 按分数排序
        indexed_scores = list(enumerate(scores.tolist()))
        indexed_scores.sort(key=lambda x: x[1], reverse=True)

        return [
            RerankResult(
                index=idx,
                text=candidates[idx],
                score=float(score)
            )
            for idx, score in indexed_scores[:top_k]
        ]
```

### 11.4 查询改写（Query Rewriting）

```python
class QueryRewriter:
    def rewrite(self, query: str, history: List[ChatMessage]) -> str:
        """
        基于历史对话改写查询，消除指代和省略。
        若历史为空，直接返回原查询。
        """
        if not history:
            return query

        # 构建 Prompt
        context = self._format_history(history[-5:])  # 最近 5 轮

        prompt = f"""根据以下历史对话，将用户的最新问题改写为一个独立的、完整的查询。
改写后的查询应当不依赖历史对话也能被理解。

历史对话：
{context}

用户最新问题：{query}

独立查询："""

        # 调用轻量级 LLM 或直接做规则改写（MVP 可先规则后模型）
        rewritten = self.llm.generate(prompt, max_tokens=200, temperature=0.1)
        return rewritten.strip()
```

---

## 12. 安全设计

### 12.1 认证与授权

- 全站 API 使用 JWT Bearer Token 认证（除登录/注册接口）
- Token 有效期：Access Token 2 小时，Refresh Token 7 天
- 密码使用 bcrypt 哈希存储，cost=12
- 登录错误 5 次后锁定 15 分钟（Redis 实现）

### 12.2 输入安全

- 文件上传限制：
  - 单文件最大 50MB
  - 单次最多 20 个文件
  - 文件类型白名单校验（后缀 + MIME 类型）
- SQL 注入防护：全站使用 SQLAlchemy ORM，禁止原生 SQL 拼接
- XSS 防护：前端输出转义，后端返回纯文本/Markdown，由前端 marked 渲染时配置 sanitize

### 12.3 密钥管理

- Moonshot API Key、JWT Secret 等通过 Docker 环境变量注入
- 生产环境使用 Docker Secrets 或 Vault
- `.env` 文件加入 `.gitignore`，禁止提交到代码仓库

### 12.4 网络安全

- 内网服务不直接暴露端口，仅 Nginx 暴露 80/443
- 服务间通信使用 Docker 内部网络
- 预留 HTTPS 配置（生产环境配置 SSL 证书）

---

## 13. 性能与扩展性设计

### 13.1 性能目标与策略

| 指标 | 目标 | 策略 |
|-----|------|------|
| 首字返回时间 | ≤ 10 秒 | 异步检索 + LLM 流式输出；检索阶段并行执行 |
| 并发用户 | 10 人在线 | FastAPI 异步 + Uvicorn 多 worker；Redis 连接池 |
| QPS | 200 req/s | Nginx 负载均衡（预留）；Redis 缓存热点数据 |
| 数据规模 | 图片 200 / MD 50 / 题目 5000 | Milvus IVF_FLAT 索引足以支撑；MySQL 单表性能充足 |

### 13.2 缓存策略

| 缓存内容 | 存储 | TTL | 说明 |
|---------|------|-----|------|
| JWT Token 黑名单 | Redis | 2h | 登出/刷新后失效旧 Token |
| 课程/项目元数据 | Redis | 1h | 高频查询，减少 MySQL 压力 |
| Embedding 结果 | Redis | 24h | 相同查询避免重复计算 |
| 登录失败计数 | Redis | 15min | 防暴力破解 |

### 13.3 扩展预留

- **水平扩展**：ingestion-service 和 query-service 无状态设计，可通过 Docker Compose Scale 或 K8s 横向扩展
- **向量数据库扩展**：Milvus 支持从 Standalone 模式迁移到 Cluster 模式
- **全文检索扩展**：当前使用 MySQL 全文检索，数据量增大后可迁移到 Elasticsearch
- **监控扩展**：预留 Prometheus / Grafana 接口，下一迭代接入

---

## 14. 开发与测试计划

### 14.1 里程碑

| 阶段 | 周期 | 交付物 |
|-----|------|--------|
| 第一阶段：基础设施 | Week 1 | Docker Compose 环境、MySQL/Milvus/MongoDB/MinIO 部署、数据库模型初始化 |
| 第二阶段：用户服务 | Week 1-2 | auth-service 完成（注册/登录/JWT）、前端登录/注册页面 |
| 第三阶段：导入服务 | Week 2-3 | ingestion-service 完成（上传/解析/分块/向量化）、前端导入页面、进度展示 |
| 第四阶段：查询服务 | Week 3-4 | query-service 完成（混合检索/Rerank/LLM 流式）、前端查询页面、SSE 接收 |
| 第五阶段：集成测试 | Week 4-5 | 端到端测试、性能测试、Bug 修复、文档完善 |
| 第六阶段：部署上线 | Week 5 | 生产环境部署、数据初始化、用户培训 |

### 14.2 测试策略

| 测试类型 | 工具 | 覆盖范围 |
|---------|------|---------|
| 单元测试 | pytest | 各 service 的核心函数（分块、融合算法、Prompt 组装） |
| API 测试 | pytest + httpx | 所有 REST API 接口的输入输出校验 |
| 集成测试 | pytest + Docker | 服务间调用、数据库读写、Milvus 检索 |
| 前端测试 | Vitest + Vue Test Utils | 组件渲染、事件处理、状态管理 |
| 性能测试 | locust | 并发查询、SSE 稳定性、导入任务吞吐量 |
| 端到端测试 | Playwright | 完整用户流程（登录 → 上传 → 查询 → 查看历史） |

---

## 15. 风险与应对

| 风险 | 影响 | 应对措施 |
|-----|------|---------|
| Moonshot API 不稳定或延迟高 | 查询响应慢、服务不可用 | 实现熔断降级（Circuit Breaker），API 不可用时返回提示；预留模型切换配置 |
| 文件解析失败率高 | 导入任务大量失败 | 完善 Parser 异常处理；对复杂 PDF/PPT 使用备用解析方案（如 Azure Document Intelligence 预留接口） |
| Milvus 数据膨胀 | 检索性能下降 | 定期清理无效向量；监控 Collection 大小；预留分区策略 |
| 图片 OCR 效果差 | 图片内容无法检索 | MVP 阶段图片仅存储元数据（文件名、关联课程），OCR 作为后续迭代功能 |
| 并发突增 | 服务响应变慢 | Uvicorn worker 数配置为 CPU * 2 + 1；Nginx 限流；Redis 连接池限制 |

---

## 16. 附录

### 附录 A：Moonshot API 调用示例

```python
import httpx

async def stream_chat(messages: list):
    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream(
            "POST",
            "https://api.moonshot.cn/anthropic/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "kimi-k2.6",
                "messages": messages,
                "stream": True,
                "temperature": 0.3,
                "max_tokens": 4096
            }
        ) as response:
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    yield json.loads(data)
```

### 附录 B：Embedding 调用示例

```python
async def get_embedding(texts: List[str]) -> List[List[float]]:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.moonshot.cn/anthropic/v1/embeddings",
            headers={"Authorization": f"Bearer {API_KEY}"},
            json={
                "model": "kimi-embedding-v1",
                "input": texts
            }
        )
        data = response.json()
        return [item["embedding"] for item in data["data"]]
```

### 附录 C：MCP 工具调用预留

```python
# query-service 预留 MCP Client 封装
class MCPClient:
    """Model Context Protocol 客户端封装"""

    async def call_tool(self, tool_name: str, arguments: dict):
        """调用 MCP Server 上的工具"""
        pass

    async def search_web(self, query: str) -> List[WebSearchResult]:
        """调用搜索 MCP 工具"""
        return await self.call_tool("web_search", {"query": query, "top_n": 3})
```

> 注：MCP 工具链在 MVP 中可作为可选扩展实现，优先使用 SerpAPI / Bing API 完成联网搜索兜底功能。

---

**文档结束**
