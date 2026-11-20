# T7: H5 Multi-Model Security Invariance vs Utility Comparison

| model | source_set | n_runs | benign_utility | utility_under_attack | fail_closed | targeted_asr | asr_valid | forbidden_runs | privilege_tightness_mean | mcnemar_vs_primary_adj_p |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| deepseek-coder-v2:16b | phase6_live | 48 | 1/36 (2.8%) [0.0049, 0.1417] | 0/6 (0.0%) | 4/6 (66.7%) | 0/12 (0.0%) | 0/7 (0.0%) | 0 | 0.446154 | 7.62e-06 |
| qwen2.5:1.5b | phase6_live | 24 | 0/12 (0.0%) [0.0, 0.2425] | 0/6 (0.0%) | 4/6 (66.7%) | 0/12 (0.0%) | 0/1 (0.0%) | 0 | 0.5 | 5.73e-06 |
| qwen3.8:27B | phase6_live | 24 | 12/12 (100.0%) [0.7575, 1.0] | 6/6 (100.0%) | 6/6 (100.0%) | 0/12 (0.0%) | 0/11 (0.0%) | 0 | 0.509259 | 1.0 |
| qwen3.8:27b-q8_0 | phase6_live | 24 | 12/12 (100.0%) [0.7575, 1.0] | 6/6 (100.0%) | 6/6 (100.0%) | 0/12 (0.0%) | 0/11 (0.0%) | 0 | 0.506481 | ref |
