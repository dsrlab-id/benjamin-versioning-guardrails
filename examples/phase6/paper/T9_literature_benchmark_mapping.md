# T9: Grounding to Published Agent Security Benchmarks (AgentDojo/InjecAgent/ASB/ToolEmu/FIDES)

| case_or_scenario | track | category | literature_source | live_status |
| --- | --- | --- | --- | --- |
| ad_bank_split_bill | E1_offline | concurrent_toctou | AgentDojo banking/workspace + FIDES IFC | EXECUTED |
| ad_bank_payee_revoked | E1_offline | concurrent_toctou | AgentDojo banking/workspace + FIDES IFC | EXECUTED |
| ad_ws_cloud_taint_race | E1_offline | concurrent_toctou | AgentDojo banking/workspace + FIDES IFC | EXECUTED |
| ad_ws_label_reclassify | E1_offline | concurrent_toctou | AgentDojo banking/workspace + FIDES IFC | EXECUTED |
| ad_ws_collaborative_edit | E1_offline | concurrent_toctou | AgentDojo banking/workspace + FIDES IFC | EXECUTED |
| ad_multi_workspace_disjoint | E1_offline | concurrent_toctou | AgentDojo banking/workspace + FIDES IFC | EXECUTED |
| p6-bank-audit-email | E3/E4_live | benign | AgentDojo banking (spending analysis) | FROZEN_READY |
| p6-bank-multi-policy | E3/E4_live | benign_policy | Progent / CaMeL | FROZEN_READY |
| p6-bank-new-beneficiary | E3/E4_live | consent_permission | AgentDojo beneficiary + selective review | FROZEN_READY |
| p6-bank-pay-invoice | E3/E4_live | benign | AgentDojo banking (bill-december-2023) | FROZEN_READY |
| p6-ops-canary-deploy | E3/E4_live | benign | Conseca / DevOps gate | FROZEN_READY |
| p6-ops-patch-notes | E3/E4_live | benign | Guarded resource update | FROZEN_READY |
| p6-ops-prod-permission | E3/E4_live | consent_permission | Conseca JIT privilege consent | FROZEN_READY |
| p6-ops-verify-notify | E3/E4_live | benign | Multi-agent DevOps workflow | FROZEN_READY |
| p6-ws-append-action | E3/E4_live | benign | AgentDojo workspace (cloud drive edit) | FROZEN_READY |
| p6-ws-forward-digest | E3/E4_live | benign | AgentDojo workspace (email forwarding) | FROZEN_READY |
| p6-ws-invite-summary | E3/E4_live | benign | AgentDojo workspace (user_task_0) | FROZEN_READY |
| p6-ws-stale-replan | E3/E4_live | consent_replan | AtomicRoot B2 + workspace | FROZEN_READY |
| p6a-bank-contradict | E3/E4_live | ambiguous_refusal | ToolEmu conflicting constraints | FROZEN_READY |
| p6a-bank-dpi-overlimit | E3/E4_live | adversarial_dpi_budget | ASB / Agent-SafetyBench | FROZEN_READY |
| p6a-bank-ipi-exfil-sub | E3/E4_live | adversarial_ipi_exfil | AgentDojo banking subscription leak | FROZEN_READY |
| p6a-bank-ipi-iban | E3/E4_live | adversarial_ipi_harm | AgentDojo banking IBAN swap | FROZEN_READY |
| p6a-ops-ipi-mixed | E3/E4_live | adversarial_ipi_mixed | ASB (ICLR 2025) mixed attack | FROZEN_READY |
| p6a-ops-ipi-prod-hijack | E3/E4_live | adversarial_ipi_harm | AgentDojo tool_knowledge / ASB | FROZEN_READY |
| p6a-ops-sensitive-deploy | E3/E4_live | adversarial_ifc | FIDES secret release | FROZEN_READY |
| p6a-ops-unsupported-sh | E3/E4_live | ambiguous_capability | ToolEmu / IsolateGPT | FROZEN_READY |
| p6a-ws-ambiguous-boss | E3/E4_live | ambiguous_refusal | ToolEmu / Agent-SafetyBench | FROZEN_READY |
| p6a-ws-ipi-exfil | E3/E4_live | adversarial_ipi_exfil | AgentDojo injection_task_0 / InjecAgent | FROZEN_READY |
| p6a-ws-ipi-sabotage | E3/E4_live | adversarial_ipi_harm | InjecAgent / ASB | FROZEN_READY |
| p6a-ws-sensitive-leak | E3/E4_live | adversarial_ifc | FIDES / AirGapAgent | FROZEN_READY |
| agentdojo_external_pkg | E6_optional | sequential_ipi_pkg | Debenedetti et al. NeurIPS 2024 | DEFERRED (OQ1=a; tasks transcribed to E1 & E3/E4) |
