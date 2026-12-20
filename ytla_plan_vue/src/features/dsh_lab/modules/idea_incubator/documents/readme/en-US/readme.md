<p>
 language
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# dsh_lab - idea_incubator

### YTLA Application Feature

### DeepSeek Harness

version 1.0

Frontend Language and Framework: Vue3, typescript  
Applicable YTLA core version: **classic**  
File Update Date: 2026-12-19

## Concepts

`idea_incubator` (Idea Incubator) is the second module in DSH_lab:
view stats, filter by status/category, search, and browse ideas in the main area,
or use "Import from board" to pull Harness Board daily ideas in one click with
imported/skipped counts; create, edit, inspect, transition status, and delete ideas
in the side panel.

## Feature Package Directory

```text
idea_incubator/
├─ avatar/        module avatar
├─ components/    Main / Sub pages
├─ definitions/   type definitions
├─ flows/         FlowManager
├─ locales/       zh / en messages
├─ registries/    module registration
├─ services/      /dsh_lab/idea_incubator API
├─ stores/        Pinia state
└─ utils/         time formatting
```

## Change History

### 2026-12-20
- Added the "Import from board" button to the main area; it shows imported/skipped counts and refreshes the list and stats

### 2026-12-19
- Added the Idea Incubator frontend module
- Implemented stats, status/category filters, search, card list, create, edit, detail, status transitions, and delete confirmation
