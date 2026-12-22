# coding=utf-8
"""Best-effort bridge from DeepSeek API callers to the deepseek_audit module.

Importing this bridge must never break direct API calls. If the audit module
is not importable (for example, a standalone script without the backend on
sys.path), calls are silently skipped.
"""


def record_direct_api_call(**kwargs):
    try:
        try:
            from ytla_plan.features.deepseek_harness.modules.deepseek_audit.process.processDeepseekAudit import (  # type: ignore
                record_direct_api_call as _record,
            )
        except Exception:
            from features.deepseek_harness.modules.deepseek_audit.process.processDeepseekAudit import (  # type: ignore
                record_direct_api_call as _record,
            )
        return _record(**kwargs)
    except Exception:
        return None
