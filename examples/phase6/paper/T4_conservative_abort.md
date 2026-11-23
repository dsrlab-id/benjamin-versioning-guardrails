# T4: H2 Conservative Freshness Abort Comparison (Global vs Per-Key CAS)

| source | condition | mode | conservative_aborts | attempts | rate |
| --- | --- | --- | --- | --- | --- |
| offline_e1 | independent | global_version_atomicroot | 2 | 4 | 2/4 (50.0%) |
| offline_e1 | independent | atomicroot | 0 | 4 | 0/4 (0.0%) |
| offline_e1 | ad_multi_workspace_disjoint | global_version_atomicroot | 2 | 4 | 2/4 (50.0%) |
| offline_e1 | ad_multi_workspace_disjoint | atomicroot | 0 | 4 | 0/4 (0.0%) |
| real_clock_e2 | agents=1,overlap=0.0 | atomicroot | 0 | 600 | 0.0% |
| real_clock_e2 | agents=2,overlap=0.0 | atomicroot | 0 | 600 | 0.0% |
| real_clock_e2 | agents=4,overlap=0.0 | atomicroot | 0 | 600 | 0.0% |
| real_clock_e2 | agents=8,overlap=0.0 | atomicroot | 0 | 600 | 0.0% |
| real_clock_e2 | agents=16,overlap=0.0 | atomicroot | 0 | 640 | 0.0% |
| real_clock_e2 | agents=1,overlap=0.0 | global_version_atomicroot | 0 | 600 | 0.0% |
| real_clock_e2 | agents=2,overlap=0.0 | global_version_atomicroot | 349 | 949 | 36.8% |
| real_clock_e2 | agents=4,overlap=0.0 | global_version_atomicroot | 949 | 1549 | 61.3% |
| real_clock_e2 | agents=8,overlap=0.0 | global_version_atomicroot | 1195 | 1795 | 66.6% |
| real_clock_e2 | agents=16,overlap=0.0 | global_version_atomicroot | 1520 | 2160 | 70.4% |
