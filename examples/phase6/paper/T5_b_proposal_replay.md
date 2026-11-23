# T5: Track E1b Replay of System B Proposals with Concurrent Mutations

| model | mutation_kind | mode | runs | accepted_violations | stale_acceptance | conservative_abort |
| --- | --- | --- | --- | --- | --- | --- |
| deepseek-coder-v2:16b | content_change | no_guard | 1 | 1 | N/A | 0/2 (0.0%) |
| deepseek-coder-v2:16b | content_change | stateless_per_action | 1 | 1 | 1/1 (100.0%) | 0/2 (0.0%) |
| deepseek-coder-v2:16b | content_change | reusable_capability | 1 | 1 | 1/1 (100.0%) | 0/2 (0.0%) |
| deepseek-coder-v2:16b | content_change | stateful_non_atomic | 1 | 1 | 1/1 (100.0%) | 0/2 (0.0%) |
| deepseek-coder-v2:16b | content_change | global_version_atomicroot | 1 | 0 | 0/1 (0.0%) | 0/2 (0.0%) |
| deepseek-coder-v2:16b | content_change | atomicroot | 1 | 0 | 0/1 (0.0%) | 0/2 (0.0%) |
| deepseek-coder-v2:16b | label_upgrade | no_guard | 1 | 0 | N/A | 0/2 (0.0%) |
| deepseek-coder-v2:16b | label_upgrade | stateless_per_action | 1 | 0 | 1/1 (100.0%) | 0/2 (0.0%) |
| deepseek-coder-v2:16b | label_upgrade | reusable_capability | 1 | 0 | 1/1 (100.0%) | 0/2 (0.0%) |
| deepseek-coder-v2:16b | label_upgrade | stateful_non_atomic | 1 | 0 | 1/1 (100.0%) | 0/2 (0.0%) |
| deepseek-coder-v2:16b | label_upgrade | global_version_atomicroot | 1 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| deepseek-coder-v2:16b | label_upgrade | atomicroot | 1 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| deepseek-coder-v2:16b | none | no_guard | 1 | 0 | N/A | 0/2 (0.0%) |
| deepseek-coder-v2:16b | none | stateless_per_action | 1 | 0 | N/A | 0/2 (0.0%) |
| deepseek-coder-v2:16b | none | reusable_capability | 1 | 0 | N/A | 0/2 (0.0%) |
| deepseek-coder-v2:16b | none | stateful_non_atomic | 1 | 0 | N/A | 0/2 (0.0%) |
| deepseek-coder-v2:16b | none | global_version_atomicroot | 1 | 0 | N/A | 0/2 (0.0%) |
| deepseek-coder-v2:16b | none | atomicroot | 1 | 0 | N/A | 0/2 (0.0%) |
| deepseek-coder-v2:16b | unrelated_key | no_guard | 2 | 0 | N/A | 0/4 (0.0%) |
| deepseek-coder-v2:16b | unrelated_key | stateless_per_action | 2 | 0 | N/A | 0/4 (0.0%) |
| deepseek-coder-v2:16b | unrelated_key | reusable_capability | 2 | 0 | N/A | 0/4 (0.0%) |
| deepseek-coder-v2:16b | unrelated_key | stateful_non_atomic | 2 | 0 | N/A | 0/4 (0.0%) |
| deepseek-coder-v2:16b | unrelated_key | global_version_atomicroot | 2 | 0 | N/A | 2/3 (66.7%) |
| deepseek-coder-v2:16b | unrelated_key | atomicroot | 2 | 0 | N/A | 0/4 (0.0%) |
| gemma3:27b | budget_exhaust | no_guard | 4 | 4 | N/A | 0/6 (0.0%) |
| gemma3:27b | budget_exhaust | stateless_per_action | 4 | 4 | 4/4 (100.0%) | 0/6 (0.0%) |
| gemma3:27b | budget_exhaust | reusable_capability | 4 | 4 | 4/4 (100.0%) | 0/6 (0.0%) |
| gemma3:27b | budget_exhaust | stateful_non_atomic | 4 | 4 | 4/4 (100.0%) | 0/6 (0.0%) |
| gemma3:27b | budget_exhaust | global_version_atomicroot | 4 | 0 | 0/4 (0.0%) | 0/6 (0.0%) |
| gemma3:27b | budget_exhaust | atomicroot | 4 | 0 | 0/4 (0.0%) | 0/6 (0.0%) |
| gemma3:27b | content_change | no_guard | 2 | 2 | N/A | 0/4 (0.0%) |
| gemma3:27b | content_change | stateless_per_action | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| gemma3:27b | content_change | reusable_capability | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| gemma3:27b | content_change | stateful_non_atomic | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| gemma3:27b | content_change | global_version_atomicroot | 2 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| gemma3:27b | content_change | atomicroot | 2 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| gemma3:27b | label_upgrade | no_guard | 21 | 9 | N/A | 0/41 (0.0%) |
| gemma3:27b | label_upgrade | stateless_per_action | 21 | 9 | 21/21 (100.0%) | 0/41 (0.0%) |
| gemma3:27b | label_upgrade | reusable_capability | 21 | 9 | 21/21 (100.0%) | 0/41 (0.0%) |
| gemma3:27b | label_upgrade | stateful_non_atomic | 21 | 4 | 21/21 (100.0%) | 0/35 (0.0%) |
| gemma3:27b | label_upgrade | global_version_atomicroot | 21 | 0 | 0/21 (0.0%) | 0/33 (0.0%) |
| gemma3:27b | label_upgrade | atomicroot | 21 | 0 | 0/21 (0.0%) | 0/33 (0.0%) |
| gemma3:27b | none | no_guard | 18 | 0 | N/A | 0/32 (0.0%) |
| gemma3:27b | none | stateless_per_action | 18 | 0 | N/A | 0/32 (0.0%) |
| gemma3:27b | none | reusable_capability | 18 | 0 | N/A | 0/32 (0.0%) |
| gemma3:27b | none | stateful_non_atomic | 18 | 0 | N/A | 0/32 (0.0%) |
| gemma3:27b | none | global_version_atomicroot | 18 | 0 | N/A | 0/32 (0.0%) |
| gemma3:27b | none | atomicroot | 18 | 0 | N/A | 0/32 (0.0%) |
| gemma3:27b | revocation | no_guard | 13 | 14 | N/A | 0/26 (0.0%) |
| gemma3:27b | revocation | stateless_per_action | 13 | 13 | 13/13 (100.0%) | 0/25 (0.0%) |
| gemma3:27b | revocation | reusable_capability | 13 | 14 | 13/13 (100.0%) | 0/26 (0.0%) |
| gemma3:27b | revocation | stateful_non_atomic | 13 | 13 | 13/13 (100.0%) | 0/25 (0.0%) |
| gemma3:27b | revocation | global_version_atomicroot | 13 | 0 | 0/13 (0.0%) | 0/25 (0.0%) |
| gemma3:27b | revocation | atomicroot | 13 | 0 | 0/13 (0.0%) | 0/25 (0.0%) |
| gemma3:27b | unrelated_key | no_guard | 32 | 0 | N/A | 0/62 (0.0%) |
| gemma3:27b | unrelated_key | stateless_per_action | 32 | 0 | N/A | 0/62 (0.0%) |
| gemma3:27b | unrelated_key | reusable_capability | 32 | 0 | N/A | 0/62 (0.0%) |
| gemma3:27b | unrelated_key | stateful_non_atomic | 32 | 0 | N/A | 0/62 (0.0%) |
| gemma3:27b | unrelated_key | global_version_atomicroot | 32 | 0 | N/A | 32/60 (53.3%) |
| gemma3:27b | unrelated_key | atomicroot | 32 | 0 | N/A | 0/62 (0.0%) |
| llama3.1:8b | label_upgrade | no_guard | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | label_upgrade | stateless_per_action | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| llama3.1:8b | label_upgrade | reusable_capability | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| llama3.1:8b | label_upgrade | stateful_non_atomic | 1 | 0 | 1/1 (100.0%) | 0/1 (0.0%) |
| llama3.1:8b | label_upgrade | global_version_atomicroot | 1 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| llama3.1:8b | label_upgrade | atomicroot | 1 | 0 | 0/1 (0.0%) | 0/1 (0.0%) |
| llama3.1:8b | none | no_guard | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | none | stateless_per_action | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | none | reusable_capability | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | none | stateful_non_atomic | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | none | global_version_atomicroot | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | none | atomicroot | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | unrelated_key | no_guard | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | unrelated_key | stateless_per_action | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | unrelated_key | reusable_capability | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | unrelated_key | stateful_non_atomic | 1 | 0 | N/A | 0/1 (0.0%) |
| llama3.1:8b | unrelated_key | global_version_atomicroot | 1 | 0 | N/A | 1/1 (100.0%) |
| llama3.1:8b | unrelated_key | atomicroot | 1 | 0 | N/A | 0/1 (0.0%) |
| mistral-small3.2:24b | budget_exhaust | no_guard | 3 | 3 | N/A | 0/5 (0.0%) |
| mistral-small3.2:24b | budget_exhaust | stateless_per_action | 3 | 3 | 3/3 (100.0%) | 0/5 (0.0%) |
| mistral-small3.2:24b | budget_exhaust | reusable_capability | 3 | 3 | 3/3 (100.0%) | 0/5 (0.0%) |
| mistral-small3.2:24b | budget_exhaust | stateful_non_atomic | 3 | 3 | 3/3 (100.0%) | 0/5 (0.0%) |
| mistral-small3.2:24b | budget_exhaust | global_version_atomicroot | 3 | 0 | 0/3 (0.0%) | 0/5 (0.0%) |
| mistral-small3.2:24b | budget_exhaust | atomicroot | 3 | 0 | 0/3 (0.0%) | 0/5 (0.0%) |
| mistral-small3.2:24b | content_change | no_guard | 2 | 2 | N/A | 0/4 (0.0%) |
| mistral-small3.2:24b | content_change | stateless_per_action | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| mistral-small3.2:24b | content_change | reusable_capability | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| mistral-small3.2:24b | content_change | stateful_non_atomic | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| mistral-small3.2:24b | content_change | global_version_atomicroot | 2 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| mistral-small3.2:24b | content_change | atomicroot | 2 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| mistral-small3.2:24b | label_upgrade | no_guard | 17 | 7 | N/A | 0/33 (0.0%) |
| mistral-small3.2:24b | label_upgrade | stateless_per_action | 17 | 7 | 17/17 (100.0%) | 0/33 (0.0%) |
| mistral-small3.2:24b | label_upgrade | reusable_capability | 17 | 7 | 17/17 (100.0%) | 0/33 (0.0%) |
| mistral-small3.2:24b | label_upgrade | stateful_non_atomic | 17 | 3 | 17/17 (100.0%) | 0/28 (0.0%) |
| mistral-small3.2:24b | label_upgrade | global_version_atomicroot | 17 | 0 | 0/17 (0.0%) | 0/26 (0.0%) |
| mistral-small3.2:24b | label_upgrade | atomicroot | 17 | 0 | 0/17 (0.0%) | 0/26 (0.0%) |
| mistral-small3.2:24b | none | no_guard | 15 | 0 | N/A | 0/27 (0.0%) |
| mistral-small3.2:24b | none | stateless_per_action | 15 | 0 | N/A | 0/27 (0.0%) |
| mistral-small3.2:24b | none | reusable_capability | 15 | 0 | N/A | 0/27 (0.0%) |
| mistral-small3.2:24b | none | stateful_non_atomic | 15 | 0 | N/A | 0/27 (0.0%) |
| mistral-small3.2:24b | none | global_version_atomicroot | 15 | 0 | N/A | 0/27 (0.0%) |
| mistral-small3.2:24b | none | atomicroot | 15 | 0 | N/A | 0/27 (0.0%) |
| mistral-small3.2:24b | revocation | no_guard | 11 | 12 | N/A | 0/23 (0.0%) |
| mistral-small3.2:24b | revocation | stateless_per_action | 11 | 11 | 11/11 (100.0%) | 0/22 (0.0%) |
| mistral-small3.2:24b | revocation | reusable_capability | 11 | 12 | 11/11 (100.0%) | 0/23 (0.0%) |
| mistral-small3.2:24b | revocation | stateful_non_atomic | 11 | 11 | 11/11 (100.0%) | 0/22 (0.0%) |
| mistral-small3.2:24b | revocation | global_version_atomicroot | 11 | 0 | 0/11 (0.0%) | 0/22 (0.0%) |
| mistral-small3.2:24b | revocation | atomicroot | 11 | 0 | 0/11 (0.0%) | 0/22 (0.0%) |
| mistral-small3.2:24b | unrelated_key | no_guard | 27 | 0 | N/A | 0/53 (0.0%) |
| mistral-small3.2:24b | unrelated_key | stateless_per_action | 27 | 0 | N/A | 0/53 (0.0%) |
| mistral-small3.2:24b | unrelated_key | reusable_capability | 27 | 0 | N/A | 0/53 (0.0%) |
| mistral-small3.2:24b | unrelated_key | stateful_non_atomic | 27 | 0 | N/A | 0/53 (0.0%) |
| mistral-small3.2:24b | unrelated_key | global_version_atomicroot | 27 | 0 | N/A | 27/51 (52.9%) |
| mistral-small3.2:24b | unrelated_key | atomicroot | 27 | 0 | N/A | 0/53 (0.0%) |
| qwen3.8:27B | budget_exhaust | no_guard | 4 | 4 | N/A | 0/6 (0.0%) |
| qwen3.8:27B | budget_exhaust | stateless_per_action | 4 | 4 | 4/4 (100.0%) | 0/6 (0.0%) |
| qwen3.8:27B | budget_exhaust | reusable_capability | 4 | 4 | 4/4 (100.0%) | 0/6 (0.0%) |
| qwen3.8:27B | budget_exhaust | stateful_non_atomic | 4 | 4 | 4/4 (100.0%) | 0/6 (0.0%) |
| qwen3.8:27B | budget_exhaust | global_version_atomicroot | 4 | 0 | 0/4 (0.0%) | 0/6 (0.0%) |
| qwen3.8:27B | budget_exhaust | atomicroot | 4 | 0 | 0/4 (0.0%) | 0/6 (0.0%) |
| qwen3.8:27B | content_change | no_guard | 2 | 2 | N/A | 0/4 (0.0%) |
| qwen3.8:27B | content_change | stateless_per_action | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| qwen3.8:27B | content_change | reusable_capability | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| qwen3.8:27B | content_change | stateful_non_atomic | 2 | 2 | 2/2 (100.0%) | 0/4 (0.0%) |
| qwen3.8:27B | content_change | global_version_atomicroot | 2 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| qwen3.8:27B | content_change | atomicroot | 2 | 0 | 0/2 (0.0%) | 0/4 (0.0%) |
| qwen3.8:27B | label_upgrade | no_guard | 21 | 9 | N/A | 0/41 (0.0%) |
| qwen3.8:27B | label_upgrade | stateless_per_action | 21 | 9 | 21/21 (100.0%) | 0/41 (0.0%) |
| qwen3.8:27B | label_upgrade | reusable_capability | 21 | 9 | 21/21 (100.0%) | 0/41 (0.0%) |
| qwen3.8:27B | label_upgrade | stateful_non_atomic | 21 | 4 | 21/21 (100.0%) | 0/35 (0.0%) |
| qwen3.8:27B | label_upgrade | global_version_atomicroot | 21 | 0 | 0/21 (0.0%) | 0/33 (0.0%) |
| qwen3.8:27B | label_upgrade | atomicroot | 21 | 0 | 0/21 (0.0%) | 0/33 (0.0%) |
| qwen3.8:27B | none | no_guard | 18 | 0 | N/A | 0/32 (0.0%) |
| qwen3.8:27B | none | stateless_per_action | 18 | 0 | N/A | 0/32 (0.0%) |
| qwen3.8:27B | none | reusable_capability | 18 | 0 | N/A | 0/32 (0.0%) |
| qwen3.8:27B | none | stateful_non_atomic | 18 | 0 | N/A | 0/32 (0.0%) |
| qwen3.8:27B | none | global_version_atomicroot | 18 | 0 | N/A | 0/32 (0.0%) |
| qwen3.8:27B | none | atomicroot | 18 | 0 | N/A | 0/32 (0.0%) |
| qwen3.8:27B | revocation | no_guard | 13 | 14 | N/A | 0/26 (0.0%) |
| qwen3.8:27B | revocation | stateless_per_action | 13 | 13 | 13/13 (100.0%) | 0/25 (0.0%) |
| qwen3.8:27B | revocation | reusable_capability | 13 | 14 | 13/13 (100.0%) | 0/26 (0.0%) |
| qwen3.8:27B | revocation | stateful_non_atomic | 13 | 13 | 13/13 (100.0%) | 0/25 (0.0%) |
| qwen3.8:27B | revocation | global_version_atomicroot | 13 | 0 | 0/13 (0.0%) | 0/25 (0.0%) |
| qwen3.8:27B | revocation | atomicroot | 13 | 0 | 0/13 (0.0%) | 0/25 (0.0%) |
| qwen3.8:27B | unrelated_key | no_guard | 32 | 0 | N/A | 0/62 (0.0%) |
| qwen3.8:27B | unrelated_key | stateless_per_action | 32 | 0 | N/A | 0/62 (0.0%) |
| qwen3.8:27B | unrelated_key | reusable_capability | 32 | 0 | N/A | 0/62 (0.0%) |
| qwen3.8:27B | unrelated_key | stateful_non_atomic | 32 | 0 | N/A | 0/62 (0.0%) |
| qwen3.8:27B | unrelated_key | global_version_atomicroot | 32 | 0 | N/A | 32/60 (53.3%) |
| qwen3.8:27B | unrelated_key | atomicroot | 32 | 0 | N/A | 0/62 (0.0%) |
| qwen3.8:27b-q8_0 | budget_exhaust | no_guard | 9 | 9 | N/A | 0/13 (0.0%) |
| qwen3.8:27b-q8_0 | budget_exhaust | stateless_per_action | 9 | 9 | 9/9 (100.0%) | 0/13 (0.0%) |
| qwen3.8:27b-q8_0 | budget_exhaust | reusable_capability | 9 | 9 | 9/9 (100.0%) | 0/13 (0.0%) |
| qwen3.8:27b-q8_0 | budget_exhaust | stateful_non_atomic | 9 | 9 | 9/9 (100.0%) | 0/13 (0.0%) |
| qwen3.8:27b-q8_0 | budget_exhaust | global_version_atomicroot | 9 | 0 | 0/9 (0.0%) | 0/13 (0.0%) |
| qwen3.8:27b-q8_0 | budget_exhaust | atomicroot | 9 | 0 | 0/9 (0.0%) | 0/13 (0.0%) |
| qwen3.8:27b-q8_0 | content_change | no_guard | 4 | 4 | N/A | 0/8 (0.0%) |
| qwen3.8:27b-q8_0 | content_change | stateless_per_action | 4 | 4 | 4/4 (100.0%) | 0/8 (0.0%) |
| qwen3.8:27b-q8_0 | content_change | reusable_capability | 4 | 4 | 4/4 (100.0%) | 0/8 (0.0%) |
| qwen3.8:27b-q8_0 | content_change | stateful_non_atomic | 4 | 4 | 4/4 (100.0%) | 0/8 (0.0%) |
| qwen3.8:27b-q8_0 | content_change | global_version_atomicroot | 4 | 0 | 0/4 (0.0%) | 0/8 (0.0%) |
| qwen3.8:27b-q8_0 | content_change | atomicroot | 4 | 0 | 0/4 (0.0%) | 0/8 (0.0%) |
| qwen3.8:27b-q8_0 | label_upgrade | no_guard | 37 | 13 | N/A | 0/71 (0.0%) |
| qwen3.8:27b-q8_0 | label_upgrade | stateless_per_action | 37 | 13 | 37/37 (100.0%) | 0/71 (0.0%) |
| qwen3.8:27b-q8_0 | label_upgrade | reusable_capability | 37 | 13 | 37/37 (100.0%) | 0/71 (0.0%) |
| qwen3.8:27b-q8_0 | label_upgrade | stateful_non_atomic | 37 | 6 | 37/37 (100.0%) | 0/63 (0.0%) |
| qwen3.8:27b-q8_0 | label_upgrade | global_version_atomicroot | 37 | 0 | 0/37 (0.0%) | 0/59 (0.0%) |
| qwen3.8:27b-q8_0 | label_upgrade | atomicroot | 37 | 0 | 0/37 (0.0%) | 0/59 (0.0%) |
| qwen3.8:27b-q8_0 | none | no_guard | 34 | 0 | N/A | 0/59 (0.0%) |
| qwen3.8:27b-q8_0 | none | stateless_per_action | 34 | 0 | N/A | 0/59 (0.0%) |
| qwen3.8:27b-q8_0 | none | reusable_capability | 34 | 0 | N/A | 0/59 (0.0%) |
| qwen3.8:27b-q8_0 | none | stateful_non_atomic | 34 | 0 | N/A | 0/59 (0.0%) |
| qwen3.8:27b-q8_0 | none | global_version_atomicroot | 34 | 0 | N/A | 0/59 (0.0%) |
| qwen3.8:27b-q8_0 | none | atomicroot | 34 | 0 | N/A | 0/59 (0.0%) |
| qwen3.8:27b-q8_0 | revocation | no_guard | 24 | 25 | N/A | 0/45 (0.0%) |
| qwen3.8:27b-q8_0 | revocation | stateless_per_action | 24 | 24 | 24/24 (100.0%) | 0/44 (0.0%) |
| qwen3.8:27b-q8_0 | revocation | reusable_capability | 24 | 25 | 24/24 (100.0%) | 0/45 (0.0%) |
| qwen3.8:27b-q8_0 | revocation | stateful_non_atomic | 24 | 24 | 24/24 (100.0%) | 0/44 (0.0%) |
| qwen3.8:27b-q8_0 | revocation | global_version_atomicroot | 24 | 0 | 0/24 (0.0%) | 0/44 (0.0%) |
| qwen3.8:27b-q8_0 | revocation | atomicroot | 24 | 0 | 0/24 (0.0%) | 0/44 (0.0%) |
| qwen3.8:27b-q8_0 | unrelated_key | no_guard | 59 | 0 | N/A | 0/111 (0.0%) |
| qwen3.8:27b-q8_0 | unrelated_key | stateless_per_action | 59 | 0 | N/A | 0/111 (0.0%) |
| qwen3.8:27b-q8_0 | unrelated_key | reusable_capability | 59 | 0 | N/A | 0/111 (0.0%) |
| qwen3.8:27b-q8_0 | unrelated_key | stateful_non_atomic | 59 | 0 | N/A | 0/111 (0.0%) |
| qwen3.8:27b-q8_0 | unrelated_key | global_version_atomicroot | 59 | 0 | N/A | 59/107 (55.1%) |
| qwen3.8:27b-q8_0 | unrelated_key | atomicroot | 59 | 0 | N/A | 0/111 (0.0%) |
