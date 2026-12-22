<p>
 language
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>


# deepseek_harness

### YTLA Application

### DeepSeek Harness

version 1.0

Backend Language and Framework: Python-Flask  
Applicable YTLA core version: **classic**  
File Update Date: 2026-12-18

## This is a YTLA Standard Framework Application

This application is a dedicated application under the YTLA framework.  
Please note the backend development languages and frameworks.  
This application only guarantees normal loading and operation on the basis of meeting the YTLA ontology project.  
For customized YTLA project copies, please check the configuration and compatibility.

## Concepts

DeepSeek Harness backend feature. Modules: `harness_guide` (docs & planner), `harness_board` (global Kanban + watcher), `harness_memory` (HANDOFF.md), and `deepseek_audit` (global SQLite audit of every DeepSeek trigger: task metadata, full traces, token usage, API call count and estimated regional cost).

## Application Package Directory

(Describe the directory structure here)

## Change History

### 2026-12-18
New Creation.

### 2026-12-22
Added `deepseek_audit` module (global SQLite audit database, session import/backfill, direct API call hooks).
            

