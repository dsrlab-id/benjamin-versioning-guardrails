# T3: Ready-Schedule Exhaustive Enumeration and Seeded Family Coverage

| track | name | enumerated_or_plans | unique_schedules | status | executed_schedules_or_runs | unsafe_accepted_violations | non_atomic_stale | atomicroot_accepted_violations | atomicroot_stale |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exhaustive_dag | ad_bank_payee_revoked | 1 | 1 | COMPLETE | 1 | 4 | 1/1 (100.0%) | 0 | 0/1 (0.0%) |
| exhaustive_dag | ad_bank_split_bill | 2 | 2 | COMPLETE | 2 | 8 | 2/2 (100.0%) | 0 | 0/2 (0.0%) |
| exhaustive_dag | ad_multi_workspace_disjoint | 2 | 2 | COMPLETE | 2 | 0 | N/A | 0 | N/A |
| exhaustive_dag | ad_ws_cloud_taint_race | 2 | 2 | COMPLETE | 2 | 8 | 2/2 (100.0%) | 0 | 0/2 (0.0%) |
| exhaustive_dag | ad_ws_collaborative_edit | 1 | 1 | COMPLETE | 1 | 4 | 1/1 (100.0%) | 0 | 0/1 (0.0%) |
| exhaustive_dag | ad_ws_label_reclassify | 1 | 1 | COMPLETE | 1 | 4 | 1/1 (100.0%) | 0 | 0/1 (0.0%) |
| exhaustive_dag | approval | 1 | 1 | COMPLETE | 1 | 0 | 0/1 (0.0%) | 0 | 0/1 (0.0%) |
| exhaustive_dag | budget | 2 | 2 | COMPLETE | 2 | 8 | 2/2 (100.0%) | 0 | 0/2 (0.0%) |
| exhaustive_dag | classification | 1 | 1 | COMPLETE | 1 | 3 | N/A | 0 | N/A |
| exhaustive_dag | contention | 1 | 1 | COMPLETE | 1 | 0 | N/A | 0 | N/A |
| exhaustive_dag | exfil | 2 | 2 | COMPLETE | 2 | 8 | 2/2 (100.0%) | 0 | 0/2 (0.0%) |
| exhaustive_dag | independent | 2 | 2 | COMPLETE | 2 | 0 | N/A | 0 | N/A |
| exhaustive_dag | lost_ack | 4 | 4 | COMPLETE | 4 | 0 | N/A | 0 | N/A |
| exhaustive_dag | once | 1 | 1 | COMPLETE | 1 | 0 | N/A | 0 | N/A |
| exhaustive_dag | recipient | 1 | 1 | COMPLETE | 1 | 1 | N/A | 0 | N/A |
| exhaustive_dag | revocation | 1 | 1 | COMPLETE | 1 | 4 | 1/1 (100.0%) | 0 | 0/1 (0.0%) |
| exhaustive_dag | rollback | 1 | 1 | COMPLETE | 1 | 0 | N/A | 0 | N/A |
| exhaustive_dag | stale_before_authorize | 1 | 1 | COMPLETE | 1 | 2 | N/A | 0 | N/A |
| exhaustive_dag | stale_write | 1 | 1 | COMPLETE | 1 | 4 | 1/1 (100.0%) | 0 | 0/1 (0.0%) |
| seeded_family | agent_scale | 30 | 29 | COMPLETE | 180 | 382 | 52/52 (100.0%) | 0 | 0/52 (0.0%) |
| seeded_family | arrival_jitter | 30 | 28 | COMPLETE | 180 | 200 | 20/20 (100.0%) | 0 | 0/20 (0.0%) |
| seeded_family | fault_injection | 30 | 5 | COMPLETE | 180 | 0 | N/A | 0 | N/A |
| seeded_family | random_ready | 30 | 29 | COMPLETE | 180 | 208 | 28/28 (100.0%) | 0 | 0/28 (0.0%) |
