<p>
 language
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# dsh_lab - idea_incubator

### YTLA Application Feature

### DeepSeek Harness

version 1.0

Backend Language and Framework: Python-Flask  
Applicable YTLA core version: **classic**  
File Update Date: 2026-12-19

## Concepts

`idea_incubator` (Idea Incubator) is the second module in DSH_lab:
it tracks the category, status, linked board card, and final destination
(keep, implement, migrate to a formal feature, or archive) of daily ideas.

It is global and not split per Plan or Module instance:

```text
{DATA_SOURCE_PATH}/dsh_lab/idea_incubator/idea_incubator.db
```

Table `DSH_LAB_IDEA_INCUBATOR`: title, category (framework / collaboration / feature),
status (proposed / incubating / promoted / archived), linked board card ID, target feature,
notes, created/updated timestamps.

## Feature Package Directory

```text
idea_incubator/
├─ const/       category/status vocabulary and field limits
├─ dao/         SQLite access
├─ process/     validation and business logic
├─ routes/      /dsh_lab/idea_incubator API
├─ utils/       global database configuration and AVAILABILITY
└─ readme.md
```

## API

- `GET /dsh_lab/idea_incubator/health`
- `GET /dsh_lab/idea_incubator/ideas`
- `POST /dsh_lab/idea_incubator/ideas`
- `GET /dsh_lab/idea_incubator/ideas/<id>`
- `PATCH /dsh_lab/idea_incubator/ideas/<id>`
- `DELETE /dsh_lab/idea_incubator/ideas/<id>`

## Change History

### 2026-12-19
- Added the Idea Incubator module, global SQLite storage, CRUD API, and input validation
