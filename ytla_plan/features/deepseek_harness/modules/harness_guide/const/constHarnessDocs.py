# coding=utf-8
"""Metadata for the Harness guide knowledge base.

The Markdown files are the single source of truth for the content. This manifest
only describes order, display metadata and the whitelist used by the reader.
"""

from pathlib import Path

DOCS_DIR: Path = Path(__file__).resolve().parents[1] / "dataset" / "docs"

HARNESS_DOCUMENTS = [
    {
        "id": "start-here",
        "file": "00_start_here.md",
        "order": 1,
        "category": "开始",
        "title": "从这里开始",
        "summary": "这套知识库解决什么问题，以及推荐的阅读顺序。",
        "reading_minutes": 2,
    },
    {
        "id": "quickstart",
        "file": "01_quickstart.md",
        "order": 2,
        "category": "流程",
        "title": "新建 Feature 线的七步法",
        "summary": "从定义边界到 Plan 内验收的完整施工顺序。",
        "reading_minutes": 8,
    },
    {
        "id": "architecture",
        "file": "02_architecture_contracts.md",
        "order": 3,
        "category": "架构",
        "title": "框架里的四个契约",
        "summary": "feature、subtype、plan 与实例如何对齐，以及自动发现的边界。",
        "reading_minutes": 5,
    },
    {
        "id": "scaffold",
        "file": "03_scaffold_and_registration.md",
        "order": 4,
        "category": "流程",
        "title": "Scaffold 与注册",
        "summary": "生成哪些文件、哪些注册要手写，以及当前生成器的注意点。",
        "reading_minutes": 6,
    },
    {
        "id": "vertical-slice",
        "file": "04_backend_frontend.md",
        "order": 5,
        "category": "流程",
        "title": "前后端最小纵切",
        "summary": "route、DAO、service、store、组件的最小可运行组合。",
        "reading_minutes": 7,
    },
    {
        "id": "pitfalls",
        "file": "05_pitfalls.md",
        "order": 6,
        "category": "避坑",
        "title": "避坑清单",
        "summary": "settings.ini、组合键、数据隔离和脚手架覆盖等高频问题。",
        "reading_minutes": 5,
    },
    {
        "id": "prd-template",
        "file": "06_prd_template.md",
        "order": 7,
        "category": "模板",
        "title": "PRD 模板",
        "summary": "把数据范围、API、前端状态和验收条件一次写清楚。",
        "reading_minutes": 4,
    },
]

DOCUMENT_BY_ID = {document["id"]: document for document in HARNESS_DOCUMENTS}
