export interface HarnessDocumentSummary {
  id: string
  order: number
  category: string
  title: string
  summary: string
  reading_minutes: number
}

export interface HarnessDocument extends HarnessDocumentSummary {
  content: string
  char_count: number
}

export interface HarnessDocumentListResponse {
  success: boolean
  documents: HarnessDocumentSummary[]
  categories: string[]
  count: number
}

export interface HarnessDocumentResponse {
  success: boolean
  document: HarnessDocument
}

export interface HarnessPlanRequest {
  feature_name: string
  feature_display_name: string
  module_subtype: string
  module_display_name: string
  need_card: boolean
  card_subtype: string
  card_display_name: string
  gen_backend: boolean
  gen_frontend: boolean
}

export interface HarnessScaffoldRequest {
  is_core: boolean
  type_name: string
  structure: string
  sub_type_name: string
  gen_backend: boolean
  gen_frontend: boolean
}

export interface HarnessPlanPaths {
  backend_feature: string
  frontend_feature: string
  backend_module: string
  frontend_module: string
  backend_card: string | null
  frontend_card: string | null
}

export interface HarnessPlanResult {
  success: boolean
  ready: boolean
  feature_name: string
  feature_display_name: string
  module_subtype: string
  module_display_name: string
  feature_exists: boolean
  conflicts: string[]
  warnings: string[]
  scaffold_requests: HarnessScaffoldRequest[]
  paths: HarnessPlanPaths
  allowlist_file: string
  registration: string[]
  prd_markdown: string
  checklist: string[]
}

export interface HarnessGuidePlanForm {
  featureName: string
  featureDisplayName: string
  moduleSubtype: string
  moduleDisplayName: string
  needCard: boolean
  cardSubtype: string
  cardDisplayName: string
  genBackend: boolean
  genFrontend: boolean
}
