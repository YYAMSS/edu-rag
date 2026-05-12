---
name: applying-review-to-technical-doc
description: Use when user provides a review document (人工审核文档) and a target technical document (技术文档), and asks to modify the target to satisfy all review requirements. Triggers on phrases like "根据...人工审核...来修改...技术文档", "按照审核文档修改", "使满足审核要求".
---

# Applying Review Requirements to Technical Documents

## Overview

When a reviewer provides a list of modification requirements, systematically apply every requirement to the target document. Each requirement must map to specific sections — nothing gets lost, nothing gets invented.

## When to Use

- User provides two documents: a review/audit document + a target technical document
- The review document contains numbered modification points (修改点)
- User asks to "modify according to review" or "satisfy review requirements"
- The review may include additional "注意点" (notes/constraints) that also need addressing

## Core Pattern

### Step 1: Read Both Documents Completely

Read the review document first to understand ALL requirements, then read the target document to understand current state.

### Step 2: Extract Every Requirement

From the review document, extract every requirement as a discrete item:
- Numbered modification points (修改点: 1, 2, 3...)
- Additional notes (注意点: 1, 2, 3...)
- Any inline constraints or conditions

### Step 3: Map Each Requirement to Document Sections

For every requirement, identify which sections of the target document need changes:

```
Requirement 1 (LangGraph)    → Sections: 2, 3, 6
Requirement 2 (file format)  → Sections: 4, 7, 10
...
```

### Step 4: Rewrite the Target Document

Rewrite the document section by section. Cross-check each requirement against every affected section:

| Requirement | §1 | §2 | §3 | §4 | §5 | §6 | §7 | §8 | ... |
|------------|----|----|----|----|----|----|----|----|-----|
| 1 | ✅ | ✅ | ✅ | - | - | ✅ | - | - | ... |
| 2 | - | - | - | ✅ | - | ✅ | ✅ | - | ... |

### Step 5: Verify Completeness

After writing, verify every requirement has at least one ✅ in the matrix. No row should be empty.

## Implementation

### Requirement Extraction

Read the review document line by line. Each numbered point is a requirement:

```
Review doc:
1、使用LangGraph组织顺序流程     → Requirement: Use LangGraph for orchestration
2、文件接收：校验格式...           → Requirement: Add format validation + rejection
3、将处理后的文件保存在MinIO上    → Requirement: Save processed files to MinIO
```

### Mapping Requirements to Sections

Each requirement maps to specific document sections. Common mappings:

| Requirement Type | Typical Sections Affected |
|-----------------|--------------------------|
| Architecture change | 1 (Overview), 3 (Structure), 6 (Flow) |
| New technology/component | 2 (Tech Stack), 3 (Structure), Deployment |
| API behavior change | 4 (API Design), Error responses |
| Data model change | 5 (Data Models), related service sections |
| New processing step | 6 (Core Flow), Service-specific sections |
| Infrastructure change | 1 (Dependencies), Deployment configs |

### Error Responses for "Rejection" Requirements

When a requirement says "如果不满足要求，不做任何处理/通知用户", always add:
1. The rejection condition check in the flow
2. A specific error response with HTTP status code
3. An error message that explains what happened and what to do

### Version Bump

Always bump the version in the document header (e.g., v1.0 → v2.0) and update the date.

## Quick Reference

| Situation | Action |
|-----------|--------|
| Review mentions a new technology | Add to §2 (Tech Stack), update §3 (Structure), instantiate in code sections |
| Review changes a flow step | Update §6 flow diagram + LangGraph/node code |
| Review adds a constraint | Add validation code, error response schema |
| Review adds "注意点" | Verify each note is addressed, often maps to §5 (Models) or §6 (Flow) |
| Two requirements overlap | Both map to overlapping sections, ensure no conflict |
| Requirement seems already met | Verify the current document actually implements it — if not, add it |

## Common Mistakes

### Missing Requirements from "注意点"

The review document often has two sections: main requirements (修改点) and notes (注意点). Both must be addressed. Don't stop after the numbered list.

### Partial Implementation

A single requirement may affect 3-5 sections. Check: does the flow diagram reflect it? Does the tech stack list the needed library? Does the API contract match? Does the deployment config include it?

### Inventing Content

Only implement what the review asks for. Don't add features or abstractions not mentioned in the review. If the review says "PDF → MinerU → markdown", don't also add "and also support epub conversion".

### Skipping Version/Date Update

Always bump the version and date in the document header when making substantive changes.

### Not Tracing Requirements End-to-End

A requirement like "实体和关系存储到neo4j" affects:
- §1 (Neo4j as dependency)
- §2 (neo4j library in tech stack)
- §3 (neo4j_client.py in structure)
- §5 (Neo4j schema)
- §6 (entity extraction node in flow)
- §13 (new section for entity extraction)
- §14 (Neo4j in docker-compose)

Every link in the chain must be updated.
