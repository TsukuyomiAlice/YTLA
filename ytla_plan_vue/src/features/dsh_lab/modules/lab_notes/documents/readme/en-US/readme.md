<p>
 language
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# dsh_lab - lab_notes

### YTLA Application Feature

### DeepSeek Harness

version 1.0

Frontend Language and Framework: Vue3, typescript  
Applicable YTLA core version: **classic**  
File Update Date: 2026-12-19

## Concepts

`lab_notes` is the DSH_lab global lab notebook:
browse, filter, and search notes in the main area, and create, edit, or delete them in the side panel.

## Feature Package Directory

```text
lab_notes/
├─ avatar/        module avatar
├─ components/    Main / Sub pages
├─ definitions/   type definitions
├─ flows/         FlowManager
├─ locales/       zh / en messages
├─ registries/    module registration
├─ services/      /dsh_lab/lab_notes API
├─ stores/        Pinia state
└─ utils/         time formatting
```

## Change History

### 2026-12-19
- Created the frontend module skeleton via scaffold
- Implemented note list, filter, search, create, edit, and delete UI
