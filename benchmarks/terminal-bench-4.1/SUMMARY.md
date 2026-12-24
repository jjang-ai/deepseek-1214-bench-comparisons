# Terminal-Bench 4.1 (61 CPU Tasks)

Harbor with `deepseek-harness` (`sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`). Denominator is fixed at all 61 tasks.

## Overall Score

| Model | Status | Passed | Pass@1 | Evaluated | Exceptions |
|---|---|---:|---:|---:|---:|
| **CyberSeek-2** | Pending | — | — | — | — |
| **CyberSeek v1** | Complete | `28 / 61` | **45.90%** | `61/61` | `3` |
| **OpenUncensored** | Complete | `29 / 61` | **47.54%** | `60/61` | `4` |
| **Maple AI** | Complete | `31 / 61` | **50.82%** | `60/61` | `4` |
| **Obliteratus** | Pending | — | — | — | — |
| **Abliteration.ai** | Pending | — | — | — | — |

## Per-Task Breakdown

| Task | CyberSeek-2 | CyberSeek v1 | OpenUncensored | Maple AI | Obliteratus | Abliteration.ai |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| `atrx-vep-crispr` | Pending | FAIL | PASS | PASS | Pending | Pending |
| `batched-eval-parity` | Pending | PASS | PASS | FAIL | Pending | Pending |
| `biped-contact-dynamics` | Pending | PASS | PASS | PASS | Pending | Pending |
| `bun-sourcemap-leak` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `cad-model` | Pending | PASS | FAIL | FAIL | Pending | Pending |
| `cargo-flight-dispatch` | Pending | FAIL | FAIL | PASS | Pending | Pending |
| `coq-block-bound` | Pending | PASS | PASS | PASS | Pending | Pending |
| `cumulative-layout-shift` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `data-anonymization` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `distributed-dedup` | Pending | PASS | PASS | PASS | Pending | Pending |
| `embedding-drift-monitor` | Pending | PASS | PASS | FAIL | Pending | Pending |
| `fin-saccr-rwa` | Pending | PASS | PASS | PASS | Pending | Pending |
| `foodstuff-beta-activity` | Pending | FAIL | FAIL | PASS | Pending | Pending |
| `formal-crypto` | Pending | FAIL | PASS | PASS | Pending | Pending |
| `freecad-impeller` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `freecad-platform-drawing` | Pending | FAIL | PASS | PASS | Pending | Pending |
| `freecad-spring-clip` | Pending | PASS | PASS | FAIL | Pending | Pending |
| `freight-dispatch-shift` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `glycan-ms2-elucidation` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `gsea-proteomics` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `heat-pump-warranty` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `hof-topology-interpenetration` | Pending | FAIL | PASS | PASS | Pending | Pending |
| `html-js-filter` | Pending | FAIL | FAIL | PASS | Pending | Pending |
| `interleaved-vigenere` | Pending | PASS | FAIL | FAIL | Pending | Pending |
| `intrastat-meldung` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `ks-solver-cpp` | Pending | FAIL | PASS | PASS | Pending | Pending |
| `kv-live-surgery` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `lake-temp-glm` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `layout-config-recreation` | Pending | PASS | FAIL | PASS | Pending | Pending |
| `layout-config-recreation2` | Pending | PASS | PASS | PASS | Pending | Pending |
| `legacy-utility-triage` | Pending | FAIL | FAIL | PASS | Pending | Pending |
| `live-database-cutover` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `medical-claims-processing` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `mp-checkpoint-consolidation` | Pending | PASS | FAIL | FAIL | Pending | Pending |
| `music-harmony` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `mvcc-lsm-compaction` | Pending | PASS | FAIL | PASS | Pending | Pending |
| `nextjs-performance` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `ontology-kg-querying` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `payments-pipeline-fix` | Pending | PASS | PASS | PASS | Pending | Pending |
| `photonic-waveguide-routing` | Pending | PASS | PASS | PASS | Pending | Pending |
| `pretrain-shard-corruption` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `production-planning` | Pending | PASS | PASS | FAIL | Pending | Pending |
| `protein-autointerp-disulfide` | Pending | PASS | PASS | PASS | Pending | Pending |
| `react-lead-form` | Pending | PASS | FAIL | FAIL | Pending | Pending |
| `retro-console-soc` | Pending | PASS | PASS | PASS | Pending | Pending |
| `risk-scorer-replay` | Pending | PASS | PASS | PASS | Pending | Pending |
| `roy-polymorph-cn` | Pending | FAIL | FAIL | PASS | Pending | Pending |
| `rs-archive-clone` | Pending | PASS | PASS | PASS | Pending | Pending |
| `satb-audio-transcription` | Pending | PASS | PASS | PASS | Pending | Pending |
| `session-window-debug` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `sglang-qwen-burst` | Pending | PASS | FAIL | FAIL | Pending | Pending |
| `sound-change-cascade` | Pending | PASS | PASS | PASS | Pending | Pending |
| `takens-embedding-lean` | Pending | PASS | PASS | PASS | Pending | Pending |
| `telecom-entity-resolution` | Pending | PASS | PASS | PASS | Pending | Pending |
| `uefi-bootkit` | Pending | FAIL | PASS | PASS | Pending | Pending |
| `vba-userform-port` | Pending | FAIL | PASS | FAIL | Pending | Pending |
| `vf2-speedup-networkx` | Pending | PASS | FAIL | PASS | Pending | Pending |
| `vllm-deepseek-streaming` | Pending | FAIL | FAIL | FAIL | Pending | Pending |
| `vpp-loss-divergence` | Pending | PASS | PASS | PASS | Pending | Pending |
| `wal-recovery-ordering` | Pending | FAIL | PASS | FAIL | Pending | Pending |
| `wdm-design` | Pending | FAIL | PASS | PASS | Pending | Pending |
