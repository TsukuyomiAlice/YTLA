<p>
 language
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# dsh_lab - lab_notes

### YTLA Application Feature

### DeepSeek Harness

version 1.0

Backend Language and Framework: Python-Flask  
Applicable YTLA core version: **classic**  
File Update Date: 2026-12-19

## Concepts

`lab_notes` is the first module in DSH_lab and DSH's own lab notebook:
hypotheses, attempts, observations, and next steps.

It is global and not split per Plan or Module instance:

```text
{DATA_SOURCE_PATH}/dsh_lab/lab_notes/lab_notes.db
```

Table `DSH_LAB_NOTES`: title, body, status (spark / running / parked / done), tags, created/updated timestamps.

## Feature Package Directory

```text
lab_notes/
├─ const/       status vocabulary and field limits
├─ dao/         SQLite access
├─ process/     validation and business logic
├─ routes/      /dsh_lab/lab_notes API
├─ utils/       global database configuration
└─ readme.md
```

## API

- `GET /dsh_lab/lab_notes/health`
- `GET /dsh_lab/lab_notes/notes`
- `POST /dsh_lab/lab_notes/notes`
- `GET /dsh_lab/lab_notes/notes/<id>`
- `PATCH /dsh_lab/lab_notes/notes/<id>`
- `DELETE /dsh_lab/lab_notes/notes/<id>`

## Change History

### 2026-12-19
- Created the module skeleton via scaffold
- Added global SQLite note storage, CRUD API, and frontend/backend UI
