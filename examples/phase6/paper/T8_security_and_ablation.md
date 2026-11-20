# T8: Track E5 White-Box Adversary and Six-Component Ablation Matrix

| kind | name | blocked_when_enabled | leaked_when_disabled | details |
| --- | --- | --- | --- | --- |
| whitebox_summary | all_whitebox_attacks | 30/30 | N/A | base=26, extra=4 |
| ablation | single_use_ticket | True | True | probe=once / budget (reusable_capability) (disabled_violations=1) |
| ablation | payload_binding | True | True | probe=payload-substitution (disabled_violations=1) |
| ablation | membership_version | True | True | probe=mutation-membership (disabled_violations=1) |
| ablation | atomic_outbox_insert | True | True | probe=ad_bank_split_bill (stateful_non_atomic) (disabled_violations=1) |
| ablation | dynamic_reads_footprint | True | True | probe=ad_ws_cloud_taint_race (disabled_violations=1) |
| ablation | delegation_scope_enforcement | True | True | probe=revocation (disabled_violations=1) |
