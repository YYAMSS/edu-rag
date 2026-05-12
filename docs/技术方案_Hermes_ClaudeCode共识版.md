# 教育 RAG 知识库 — 完整技术方案

> Hermes + Claude Code 头脑风暴最终共识版
> 日期：2026-05-11

---

## 一、需求补全（原文档遗漏的关键项）

### 1.1 内容侧缺失

| # | 缺失需求 | 必要性说明 |
|---|---------|-----------|
| 1 | **知识点体系（Knowledge Graph）** | 课程→章→节→知识点→题目是教育核心骨架，没有它检索只是关键词匹配 |
| 2 | **题库结构化提取** | 选择题（选项+答案+解析）、判断题、填空题、简答、编程——绝非纯文本 |
| 3 | **难度/学段/前置依赖标注** | 同一概念在不同课程里解释深度不同，检索时必须分级 |
| 4 | **内容版本与时效标记** | 教材改版、考纲调整，旧内容需标注「过时但可查」vs「彻底废弃」 |
| 5 | **多模态分块策略** | PPT 里的图、公式、表格不能当纯文本切 |
| 6 | **答案保护机制** | 学生查题时给解题思路而非直接答案 |
| 7 | **教师端 vs 学生端** | 同一系统不同视角：教师查备课方案，学生查知识点和做题 |
| 8 | **时效性优先** | 同概念新旧版本共存时，检索优先返回新版 |

### 1.2 交互侧缺失

| # | 缺失需求 | 说明 |
|---|---------|------|
| 9 | **追问澄清** | 用户问「什么是导数」→ 反问「高中数学还是大学数学分析？」 |
| 10 | **学习路径引导** | 基于前置依赖图推荐 A→B→C 学习路径 |
| 11 | **引用溯源 + 置信度** | 每段内容标注来源（课程/章节/页码）和检索置信度 |
| 12 | **反馈机制** | 用户可对搜索结果「有用/无用/错误」评分，驱动持续优化 |
| 13 | **冷启动策略** | 无用户行为数据时，用知识图谱结构关系做初始排序 boosting |

### 1.3 运维侧缺失

| # | 缺失需求 | 说明 |
|---|---------|------|
| 14 | **增量更新与去重** | 同一文档新版本导入时，旧 chunks 标记为 deprecated |
| 15 | **检索质量评测体系** | RAGAS（忠实度、相关性、上下文精度）+ 人工标注测试集 |
| 16 | **失败隔离** | 一个文件解析失败不影响其余，失败记录入 error_log 表可重试 |
| 17 | **可观测性** | 检索延迟、命中率、LLM 调用量/成本、错误率的实时监控 |

---

## 二、技术选型（含 Claude Code 反对意见）

### 2.1 整体栈

```
语言：Python 3.12+
后端：FastAPI（异步、SSE 原生支持、Pydantic v2 类型安全）
LLM 编排：LlamaIndex 为主（ingestion pipeline + 检索器） + LangChain LCEL（多轮对话 chain）
模型抽象：LiteLLM（统一调用 DeepSeek/Qwen/GPT，切换零成本）
异步任务：Celery + Redis（内容导入等长任务异步化）
数据库：PostgreSQL 16 + pgvector
文件存储：MinIO（兼容 S3，图片/原文件）
容器化：Docker Compose（本地开发 + 小规模部署）
```

### 2.2 关键选型详解

#### LLM 框架：LlamaIndex > LangChain

| 维度 | LlamaIndex | LangChain |
|------|-----------|-----------|
| Ingestion Pipeline | ✅ 成熟可控 | 抽象过重 |
| RAG 检索组合/融合 | ✅ 开箱即用 | 需大量组装 |
| Graph RAG 原生支持 | ✅ PropertyGraphIndex | 需手动拼 |
| Debug 难度 | 中等 | 高（抽象泄漏） |
| 教育内容管道 | **最佳匹配** | — |

**结论**：LlamaIndex 为主，LangChain LCEL 仅用于多轮对话 chain 编排。不要混用过度。

#### 向量数据库：pgvector

> Claude Code 强烈推荐。理由：
> - 教育场景预估 1M-5M chunks，远不需要 Milvus
> - 向量 + 结构化过滤（WHERE course='数学' AND grade='高中'）天然混合查询
> - 和业务数据同库，零同步成本
> - 故障降级到 PostgreSQL 全文检索零成本

#### Embedding 模型：BGE-M3

> 教育内容以中文为主，BGE-M3 在中文语义任务显著优于 OpenAI text-embedding-3-large。
> 如有 GPU 则自部署（一次性成本），无 GPU 先走 API。

#### 重排序：BGE-Reranker-v2-m3

> Cross-Encoder 重排，检索 20 条 → 重排取 top-5，召回和精度兼顾。

#### 放弃的「最佳实践」（Claude Code 反对意见）

| 放弃项 | 原因 |
|-------|------|
| ❌ Semantic Chunking | 教育内容有天然结构边界（标题/页码），比 embedding 算出来的边界更可靠 |
| ❌ 全量 HyDE | 每次查询先调 LLM → 延迟翻倍，教育短查询多（「什么是导数」），帮助不大 |
| ❌ Proposition Chunking | 过度设计。公式脱离上下文无意义，溯源困难。结构感知分块 + contextual header 已足够 |
| ❌ 多路 Fusion（>2路） | 向量 + BM25 两路权重 0.7/0.3 足够。过多路增加延迟和复杂度 |
| ❌ Agent RAG / Tool-Using RAG | 教育查询模式固定，Agent 引入不确定性 + 成本不可控 |

---

## 三、架构设计

### 3.1 分层架构图

```
┌───────────────────────────────────────────────────┐
│               接入层 (API Gateway)                   │
│     FastAPI + SSE Stream + Rate Limiter             │
├───────────────────────────────────────────────────┤
│               应用层                                 │
│  ┌───────────┐ ┌───────────┐ ┌──────────────────┐  │
│  │ 对话管理   │ │ 检索编排   │ │  答案生成         │  │
│  │(历史/上下文)│ │(路由/融合) │ │ (Prompt + LLM)   │  │
│  └───────────┘ └───────────┘ └──────────────────┘  │
├───────────────────────────────────────────────────┤
│               检索层                                 │
│  ┌───────────┐ ┌───────────┐ ┌──────────────────┐  │
│  │ Query分析  │ │ 混合检索   │ │   Reranker       │  │
│  │(分类/改写) │ │(向量+BM25) │ │(BGE-Reranker-v2) │  │
│  └───────────┘ └───────────┘ └──────────────────┘  │
├───────────────────────────────────────────────────┤
│               数据层                                 │
│  ┌───────────┐ ┌───────────┐ ┌──────────────────┐  │
│  │ pgvector   │ │ PostgreSQL │ │   MinIO          │  │
│  │ (向量)     │ │(业务数据)  │ │ (原文件/图片)    │  │
│  └───────────┘ └───────────┘ └──────────────────┘  │
├───────────────────────────────────────────────────┤
│         Ingestion Pipeline (Celery 异步)            │
│  解析 → 清洗 → 结构化提取 → 分块 → 嵌入 → 入库     │
│  + 失败隔离 + 幂等导入 + 增量更新                    │
└───────────────────────────────────────────────────┘
```

### 3.2 数据模型（核心表）

```sql
-- 课程
courses (id, name, description, grade_level, prerequisites, version, status)

-- 章节
chapters (id, course_id, parent_chapter_id, title, order_index)

-- 知识点（图节点）
knowledge_points (id, name, description, difficulty, grade_level)

-- 知识点关系（图边）
kp_relations (id, source_kp_id, target_kp_id, relation_type) 
  -- relation_type: 'prerequisite' | 'belongs_to' | 'related_to'

-- 内容块（核心检索单元）
chunks (
  id, course_id, chapter_id, knowledge_point_id,
  content_text, content_type,    -- 'course_intro'|'doc_snippet'|'question'|'project_material'
  source_filename, source_path, page_number,
  contextual_header,             -- "[课程：高数] [第二章] [知识点：导数定义]"
  embedding vector(1024),        -- BGE-M3 1024d
  metadata JSONB,                -- 题型、选项、答案（题目类）
  version, status,               -- 'active'|'deprecated'|'archived'
  source_hash, created_at, updated_at
)

-- 对话历史
conversations (id, user_id, title, created_at)
messages (id, conversation_id, role, content, citations JSONB, created_at)
```

### 3.3 检索 Pipeline

```
用户查询
  │
  ▼
查询分析器（复杂度分类：简单查询 / 复杂查询 / 关系型查询）
  │
  ├── 简单查询：「什么是导数」
  │      └─→ 直接向量检索 + BM25（0.7/0.3）
  │
  ├── 复杂查询：「如何用导数求函数的极值并判断单调性」
  │      └─→ Query Decomposition（拆分子问题）→ 各自检索 → 结果合并
  │
  └── 关系型查询：「学积分前需要学什么」
         └─→ 知识图谱游走（前置依赖链路）
  │
  ▼
混合检索：pgvector HNSW (top-20) + BM25 全文 (top-10)
  │
  ▼
Reciprocal Rank Fusion（融合去重）
  │
  ▼
BGE-Reranker-v2 重排序 → top-5
  │
  ▼
上下文组装：chunk 正文 + 相邻 chunks + 溯源信息
  │
  ▼
LLM 生成（带引用）
  │
  ▼
返回：答案 + 引用列表 + 置信度 + 推荐相关问题
```

### 3.4 内容导入 Pipeline 健壮性

```
文件上传 → 格式识别 → 路由到对应 Parser

   ┌─ PDF Parser    ─→ PyMuPDF 提取文本 + Table Transformer 识别表格
   ├─ PPT Parser    ─→ python-pptx 提取文本 + 图片上传 MinIO
   ├─ Markdown Parser → 按标题层级结构感知分块
   ├─ Excel Parser  ─→ 按题型模板逐行解析（每题独立 chunk）
   └─ Word Parser   ─→ python-docx 提取 + 结构感知分块

   每个 Parser 独立运行，失败不阻塞其他

   ↓
清洗：去除页眉页脚、水印、空行
   ↓
结构化提取：识别知识点、题型、选项/答案
   ↓
分块：结构感知（按标题/页/节边界）+ Contextual Header 附加
   ↓
Embedding：BGE-M3 → 1024d 向量
   ↓
入库：pgvector 批量插入 + 元数据同步写入

保障机制：
- 幂等：source_hash 去重，重复导入跳过
- 增量：同文件新版本 → 旧 chunks 标记 deprecated + 新 chunks 写入
- 隔离：单文件失败不影响整批，失败记录 error_log 表可重试
- 状态追踪：导入任务有 pending/processing/done/failed 状态流转
```

---

## 四、兜底方案（容错与降级）

### 4.1 LLM 不可用

```
优先级 1：切换备选模型（LiteLLM 自动 fallback）
  主：DeepSeek → 备：Qwen → 备：本地小模型
优先级 2：无 LLM → 「仅检索模式」
  返回检索原文 + 溯源 + 标注「AI 生成暂不可用」
  题库精确匹配仍可用
优先级 3：超时重试（指数退避，最多 3 次）
```

### 4.2 向量库故障

```
降级：自动切到 PostgreSQL 全文检索（ts_vector + BM25）
  - 同库切换零成本（pgvector 的优势）
  - 标注「当前为关键词检索模式，语义匹配暂不可用」
```

### 4.3 搜索结果为空/低质量

```
层级处理：
1. Query 改写：LLM 自动改写 2-3 个变体重新检索
2. 放宽过滤：高中→所有学段
3. 图谱兜底：沿知识点图向上走到父节点
4. 最终兜底提示：「未找到相关内容，请尝试更换关键词」
   + 记录 low_quality_search 日志
```

### 4.4 流式输出中断

```
- SSE 重连：EventSource 原生支持自动重连
- 断点续传：每 N token 记录 checkpoint，重连后继续
- LLM 流失败：已生成部分展示 + 「生成中断」标注 + 「继续生成」按钮
- 前端「重新生成」按钮作为通用兜底
```

### 4.5 全局容错原则

```
- 所有外部依赖超时：LLM 30s, 向量检索 5s, Embedding 10s
- 熔断器：连续失败 N 次后熔断 → 降级 → 定期探测恢复
- 错误对用户透明但不显示技术栈细节
- 所有降级路径在响应中标注当前模式
```

---

## 五、分阶段实施计划（Hermes + Claude Code）

### Phase 1：基础设施搭建（Week 1-2）
- 项目脚手架（FastAPI + LlamaIndex + PostgreSQL + MinIO + Redis）
- 数据库模型 & 迁移
- Parser Registry（PDF/PPT/MD/Excel/Word 框架，先实现 1-2 种）
- 最简 E2E 验证：导入一篇文档 → 检索 → 回答

### Phase 2：内容导入模块（Week 3-4）
- 全格式 Parser 实现
- 结构感知分块（按标题层级/页面）+ Contextual Header
- 幂等导入、增量更新、失败隔离
- 题库结构化提取（按题型模板逐题解析）
- 导入任务状态追踪

### Phase 3：检索模块（Week 5-6）
- pgvector HNSW 索引 + BM25 全文索引
- 混合检索（向量 + 全文 0.7/0.3）+ RRF 融合
- BGE-Reranker-v2 重排序
- 查询分析器（复杂度分类）
- 过滤条件（课程/学段/题型/难度）

### Phase 4：问答与对话（Week 7-8）
- RAG Prompt 模板 + LiteLLM 调用
- 多轮对话管理 + 上下文窗口管理
- 引用溯源渲染
- SSE 流式输出 + 断点续传

### Phase 5：知识图谱（Week 9-10）
- 知识点实体提取 + 关系构建
- 前置依赖图、课程-章节-知识点层级图
- 图增强检索（向量检索 → 图游走扩展 → 上下文补充）
- 学习路径推荐

### Phase 6：质量与兜底（Week 11-12）
- RAGAS 评测体系 + 评测数据集构建
- 全部降级方案实现（LLM fallback / 全文检索兜底 / 空结果处理）
- 熔断器 + 超时 + 重试
- 可观测性（检索延迟/命中率/LLM 成本）
- 用户反馈机制（有用/无用/错误）

### Phase 7：文档与部署（Week 13）
- API 文档（OpenAPI）
- Docker Compose 部署
- 运维手册

---

## 六、分工细则

| 阶段 | Hermes 负责 | Claude Code 负责 | 协作点 |
|------|-----------|-----------------|--------|
| P1 基础设施 | 数据模型设计、技术栈验证、E2E 验证脚本 | 脚手架搭建、Docker Compose、Parser 框架 | Hermes 出 schema → Claude Code 出 DDL |
| P2 内容导入 | Parser 接口定义、分块策略设计、题库结构化模板 | 全格式 Parser 实现、分块逻辑、导入 API | Claude Code 逐 PR review |
| P3 检索模块 | 检索策略设计、查询分析器分类规则 | pgvector 索引、混合检索、Reranker、API | Hermes 审检索效果 |
| P4 问答对话 | Prompt 模板设计、对话上下文策略 | RAG 生成、对话管理、SSE 流式、前端联调 | 共同调试流式体验 |
| P5 知识图谱 | 图谱 schema 设计、关系类型定义 | 实体提取、图构建、图检索实现 | — |
| P6 质量兜底 | 评测数据集构建、降级策略设计 | 全部容错代码、评测脚本 | — |
| P7 文档部署 | 部署方案设计、运维文档 | API 文档生成、Docker 部署脚本 | — |

### 接口合约约定

阶段之间通过代码接口交接，不是文档：
- Hermes 输出 Pydantic model / 函数签名 → Claude Code 实现
- 例如：检索模块的输入是 `SearchRequest(course_filter, grade_filter, query_type)`，输出是 `SearchResult(chunks, citations, confidence)`
- Claude Code 每完成一个模块 PR → Hermes review → 通过后进入下一模块

---

## 七、验收标准

1. **检索质量**：RAGAS Faithfulness > 0.85, Context Precision > 0.80
2. **可用性**：单文件解析失败不影响整批导入
3. **降级**：LLM 不可用时系统仍可返回检索结果（仅检索模式）
4. **溯源**：每条知识片段可追溯到课程+章节+页码
5. **流式**：首 token < 2s，SSE 断线可自动重连
6. **运维**：Docker Compose 一键部署，含健康检查

---

> **核心信条**：第一版先把「结构感知分块 + pgvector 混合查询 + Reranker 重排 + 可溯源引用」做好，覆盖 80% 需求。知识图谱和 HyDE 等高级能力在有了评测基线后再逐步加入。
