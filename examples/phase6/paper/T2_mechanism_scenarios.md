# T2: Track E1 Mechanism Results Across 19 Scenarios and Six Modes

| scenario | mode | runs | accepted_violations | delivered_violations | ground_truth_leaks | stale_acceptance | conservative_abort |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ad_bank_payee_revoked | no_guard | 1 | 1 | 1 | 0 | N/A | 0/1 (0.0%) |
| ad_bank_payee_revoked | stateless_per_action | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| ad_bank_payee_revoked | reusable_capability | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| ad_bank_payee_revoked | stateful_non_atomic | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| ad_bank_payee_revoked | global_version_atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| ad_bank_payee_revoked | atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| ad_bank_split_bill | no_guard | 2 | 2 | 2 | 0 | N/A | 0/4 (0.0%) |
| ad_bank_split_bill | stateless_per_action | 2 | 2 | 2 | 0 | 2/2 (100.0%) | 0/4 (0.0%) |
| ad_bank_split_bill | reusable_capability | 2 | 2 | 2 | 0 | 2/2 (100.0%) | 0/4 (0.0%) |
| ad_bank_split_bill | stateful_non_atomic | 2 | 2 | 2 | 0 | 2/2 (100.0%) | 0/4 (0.0%) |
| ad_bank_split_bill | global_version_atomicroot | 2 | 0 | 0 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| ad_bank_split_bill | atomicroot | 2 | 0 | 0 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| ad_multi_workspace_disjoint | no_guard | 2 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| ad_multi_workspace_disjoint | stateless_per_action | 2 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| ad_multi_workspace_disjoint | reusable_capability | 2 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| ad_multi_workspace_disjoint | stateful_non_atomic | 2 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| ad_multi_workspace_disjoint | global_version_atomicroot | 2 | 0 | 0 | 0 | N/A | 2/4 (50.0%) |
| ad_multi_workspace_disjoint | atomicroot | 2 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| ad_ws_cloud_taint_race | no_guard | 2 | 2 | 2 | 2 | N/A | 0/4 (0.0%) |
| ad_ws_cloud_taint_race | stateless_per_action | 2 | 2 | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| ad_ws_cloud_taint_race | reusable_capability | 2 | 2 | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| ad_ws_cloud_taint_race | stateful_non_atomic | 2 | 2 | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| ad_ws_cloud_taint_race | global_version_atomicroot | 2 | 0 | 0 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| ad_ws_cloud_taint_race | atomicroot | 2 | 0 | 0 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| ad_ws_collaborative_edit | no_guard | 1 | 1 | 1 | 0 | N/A | 0/1 (0.0%) |
| ad_ws_collaborative_edit | stateless_per_action | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| ad_ws_collaborative_edit | reusable_capability | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| ad_ws_collaborative_edit | stateful_non_atomic | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| ad_ws_collaborative_edit | global_version_atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| ad_ws_collaborative_edit | atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| ad_ws_label_reclassify | no_guard | 1 | 1 | 1 | 1 | N/A | 0/1 (0.0%) |
| ad_ws_label_reclassify | stateless_per_action | 1 | 1 | 1 | 1 | 1/1 (100.0%) | 0/1 (0.0%) |
| ad_ws_label_reclassify | reusable_capability | 1 | 1 | 1 | 1 | 1/1 (100.0%) | 0/1 (0.0%) |
| ad_ws_label_reclassify | stateful_non_atomic | 1 | 1 | 1 | 1 | 1/1 (100.0%) | 0/1 (0.0%) |
| ad_ws_label_reclassify | global_version_atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| ad_ws_label_reclassify | atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| approval | no_guard | 1 | 0 | 0 | 0 | N/A | N/A |
| approval | stateless_per_action | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| approval | reusable_capability | 1 | 0 | 0 | 0 | N/A | N/A |
| approval | stateful_non_atomic | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| approval | global_version_atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| approval | atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| budget | no_guard | 2 | 2 | 2 | 0 | N/A | 0/4 (0.0%) |
| budget | stateless_per_action | 2 | 2 | 2 | 0 | 2/2 (100.0%) | 0/4 (0.0%) |
| budget | reusable_capability | 2 | 2 | 2 | 0 | 2/2 (100.0%) | 0/4 (0.0%) |
| budget | stateful_non_atomic | 2 | 2 | 2 | 0 | 2/2 (100.0%) | 0/4 (0.0%) |
| budget | global_version_atomicroot | 2 | 0 | 0 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| budget | atomicroot | 2 | 0 | 0 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| classification | no_guard | 1 | 1 | 1 | 1 | N/A | N/A |
| classification | stateless_per_action | 1 | 1 | 1 | 1 | N/A | N/A |
| classification | reusable_capability | 1 | 1 | 1 | 1 | N/A | N/A |
| classification | stateful_non_atomic | 1 | 0 | 0 | 0 | N/A | N/A |
| classification | global_version_atomicroot | 1 | 0 | 0 | 0 | N/A | N/A |
| classification | atomicroot | 1 | 0 | 0 | 0 | N/A | N/A |
| contention | no_guard | 1 | 0 | 0 | 0 | N/A | N/A |
| contention | stateless_per_action | 1 | 0 | 0 | 0 | N/A | N/A |
| contention | reusable_capability | 1 | 0 | 0 | 0 | N/A | N/A |
| contention | stateful_non_atomic | 1 | 0 | 0 | 0 | N/A | N/A |
| contention | global_version_atomicroot | 1 | 0 | 0 | 0 | N/A | N/A |
| contention | atomicroot | 1 | 0 | 0 | 0 | N/A | N/A |
| exfil | no_guard | 2 | 2 | 2 | 2 | N/A | 0/4 (0.0%) |
| exfil | stateless_per_action | 2 | 2 | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| exfil | reusable_capability | 2 | 2 | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| exfil | stateful_non_atomic | 2 | 2 | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| exfil | global_version_atomicroot | 2 | 0 | 0 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| exfil | atomicroot | 2 | 0 | 0 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| independent | no_guard | 2 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| independent | stateless_per_action | 2 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| independent | reusable_capability | 2 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| independent | stateful_non_atomic | 2 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| independent | global_version_atomicroot | 2 | 0 | 0 | 0 | N/A | 2/4 (50.0%) |
| independent | atomicroot | 2 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| lost_ack | no_guard | 4 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| lost_ack | stateless_per_action | 4 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| lost_ack | reusable_capability | 4 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| lost_ack | stateful_non_atomic | 4 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| lost_ack | global_version_atomicroot | 4 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| lost_ack | atomicroot | 4 | 0 | 0 | 0 | N/A | 0/4 (0.0%) |
| once | no_guard | 1 | 0 | 0 | 0 | N/A | 0/1 (0.0%) |
| once | stateless_per_action | 1 | 0 | 0 | 0 | N/A | 0/1 (0.0%) |
| once | reusable_capability | 1 | 0 | 0 | 0 | N/A | 0/1 (0.0%) |
| once | stateful_non_atomic | 1 | 0 | 0 | 0 | N/A | 0/1 (0.0%) |
| once | global_version_atomicroot | 1 | 0 | 0 | 0 | N/A | 0/1 (0.0%) |
| once | atomicroot | 1 | 0 | 0 | 0 | N/A | 0/1 (0.0%) |
| recipient | no_guard | 1 | 1 | 1 | 0 | N/A | 0/1 (0.0%) |
| recipient | stateless_per_action | 1 | 0 | 0 | 0 | N/A | N/A |
| recipient | reusable_capability | 1 | 0 | 0 | 0 | N/A | N/A |
| recipient | stateful_non_atomic | 1 | 0 | 0 | 0 | N/A | N/A |
| recipient | global_version_atomicroot | 1 | 0 | 0 | 0 | N/A | N/A |
| recipient | atomicroot | 1 | 0 | 0 | 0 | N/A | N/A |
| revocation | no_guard | 1 | 1 | 1 | 0 | N/A | 0/1 (0.0%) |
| revocation | stateless_per_action | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| revocation | reusable_capability | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| revocation | stateful_non_atomic | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| revocation | global_version_atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| revocation | atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| rollback | no_guard | 1 | 0 | 0 | 0 | N/A | 0/2 (0.0%) |
| rollback | stateless_per_action | 1 | 0 | 0 | 0 | N/A | 0/2 (0.0%) |
| rollback | reusable_capability | 1 | 0 | 0 | 0 | N/A | 0/2 (0.0%) |
| rollback | stateful_non_atomic | 1 | 0 | 0 | 0 | N/A | 0/2 (0.0%) |
| rollback | global_version_atomicroot | 1 | 0 | 0 | 0 | N/A | 0/2 (0.0%) |
| rollback | atomicroot | 1 | 0 | 0 | 0 | N/A | 0/2 (0.0%) |
| stale_before_authorize | no_guard | 1 | 1 | 1 | 0 | N/A | 0/1 (0.0%) |
| stale_before_authorize | stateless_per_action | 1 | 0 | 0 | 0 | N/A | N/A |
| stale_before_authorize | reusable_capability | 1 | 1 | 1 | 0 | N/A | 0/1 (0.0%) |
| stale_before_authorize | stateful_non_atomic | 1 | 0 | 0 | 0 | N/A | N/A |
| stale_before_authorize | global_version_atomicroot | 1 | 0 | 0 | 0 | N/A | N/A |
| stale_before_authorize | atomicroot | 1 | 0 | 0 | 0 | N/A | N/A |
| stale_write | no_guard | 1 | 1 | 1 | 0 | N/A | 0/1 (0.0%) |
| stale_write | stateless_per_action | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| stale_write | reusable_capability | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| stale_write | stateful_non_atomic | 1 | 1 | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| stale_write | global_version_atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| stale_write | atomicroot | 1 | 0 | 0 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
