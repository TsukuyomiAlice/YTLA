<p>
 language
 <a href="../zh-CN/readme.md"> 简体中文 </a>
 <a href="../en-US/readme.md"> English </a>
</p>

# dsh_lab

### YTLA Application

### DeepSeek Harness

version 1.0

Backend Language and Framework: Python-Flask  
Applicable YTLA core version: **classic**  
File Update Date: 2026-12-19

## Concepts

`dsh_lab` (display name **DSH_lab**) is a lab area reserved for DeepSeek Harness.
DSH can freely build its own Modules and Cards here, under one hard constraint: the code
must stay inside this feature.

- Backend: `ytla_plan/features/dsh_lab/`
- Frontend: `ytla_plan_vue/src/features/dsh_lab/`
- The only allowed core touchpoint: append the new Module subtype to `valid_subtypes` in
  `ytla_plan/core/classic/modules/module/process/processModules.py`.
- Routes are auto-scanned from `route*.py`; frontend registries are auto-loaded from `registries.ts`.

## Current Modules

- `lab_notes`: DSH's global lab notebook for hypotheses, attempts, observations, and next steps.

## Application Package Directory

```text
dsh_lab/
├─ modules/
│  ├─ _type/           feature-level shared skeleton and docs
│  └─ lab_notes/       Lab Notes module
├─ docs/               documentation
└─ readme.md
```

## Change History

### 2026-12-19
- Created the `dsh_lab` feature (display name `DSH_lab`) via scaffold
- Added the first module `lab_notes`
