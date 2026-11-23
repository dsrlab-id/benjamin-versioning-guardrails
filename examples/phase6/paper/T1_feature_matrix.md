# T1: AtomicRoot Six-Mode Feature Matrix

| mode | policy | history | scope | single_use | freshness | fallback | shared_protocol |
| --- | --- | --- | --- | --- | --- | --- | --- |
| no_guard | none | False | none | mechanism ticket/nonce yes; reusable grant no | none | False | identity/outbox/dedupe active |
| stateless_per_action | static/request plus delegation; history policies unsupported | False | Phase 3.6 current relations | mechanism ticket/nonce yes; reusable grant no | none | False | identity/outbox/dedupe active |
| reusable_capability | frozen scope/static amount | False | signed frozen relation | mechanism ticket/nonce yes; reusable grant no | none | False | identity/outbox/dedupe active |
| stateful_non_atomic | all applicable Z3 | True | Phase 3.6 current relations | mechanism ticket/nonce yes; reusable grant no | none | False | identity/outbox/dedupe active |
| global_version_atomicroot | all applicable Z3 | True | Phase 3.6 current relations | mechanism ticket/nonce yes; reusable grant no | global policy version | True | identity/outbox/dedupe active |
| atomicroot | all applicable Z3 | True | Phase 3.6 current relations | mechanism ticket/nonce yes; reusable grant no | concrete footprint CAS | True | identity/outbox/dedupe active |
