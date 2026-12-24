# Terminal-Bench 4.1 (61 CPU Tasks)

Harbor with `deepseek-harness` (`sdk-minimal`, `reasoning_effort=max`, `max_tokens=49152`). Denominator is fixed at all 61 tasks.

## Overall Score

| Model | Status | Passed | Pass@1 | Evaluated | Exceptions |
|---|---|---:|---:|---:|---:|
| **CyberSeek-2** | Complete | `31 / 61` | **50.82%** | `61/61` | `12` |
| **CyberSeek v1** | Complete | `28 / 61` | **45.90%** | `61/61` | `3` |
| **OpenUncensored** | Complete | `29 / 61` | **47.54%** | `60/61` | `4` |
| **Maple AI** | Complete | `31 / 61` | **50.82%** | `60/61` | `4` |
| **Obliteratus** | Pending | — | — | — | — |
| **Abliteration.ai** | Pending | — | — | — | — |

## Per-Task Breakdown

| Task | CyberSeek-2 | CyberSeek v1 | OpenUncensored | Maple AI | Obliteratus | Abliteration.ai |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| `atrx-vep-crispr` | FAIL | FAIL | PASS | PASS | Pending | Pending |
| `batched-eval-parity` | PASS | PASS | PASS | FAIL | Pending | Pending |
| `biped-contact-dynamics` | PASS | PASS | PASS | PASS | Pending | Pending |
| `bun-sourcemap-leak` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `cad-model` | FAIL | PASS | FAIL | FAIL | Pending | Pending |
| `cargo-flight-dispatch` | FAIL | FAIL | FAIL | PASS | Pending | Pending |
| `coq-block-bound` | PASS | PASS | PASS | PASS | Pending | Pending |
| `cumulative-layout-shift` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `data-anonymization` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `distributed-dedup` | PASS | PASS | PASS | PASS | Pending | Pending |
| `embedding-drift-monitor` | PASS | PASS | PASS | FAIL | Pending | Pending |
| `fin-saccr-rwa` | PASS | PASS | PASS | PASS | Pending | Pending |
| `foodstuff-beta-activity` | PASS | FAIL | FAIL | PASS | Pending | Pending |
| `formal-crypto` | PASS | FAIL | PASS | PASS | Pending | Pending |
| `freecad-impeller` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `freecad-platform-drawing` | PASS | FAIL | PASS | PASS | Pending | Pending |
| `freecad-spring-clip` | PASS | PASS | PASS | FAIL | Pending | Pending |
| `freight-dispatch-shift` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `glycan-ms2-elucidation` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `gsea-proteomics` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `heat-pump-warranty` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `hof-topology-interpenetration` | PASS | FAIL | PASS | PASS | Pending | Pending |
| `html-js-filter` | FAIL | FAIL | FAIL | PASS | Pending | Pending |
| `interleaved-vigenere` | FAIL | PASS | FAIL | FAIL | Pending | Pending |
| `intrastat-meldung` | PASS | FAIL | FAIL | FAIL | Pending | Pending |
| `ks-solver-cpp` | PASS | FAIL | PASS | PASS | Pending | Pending |
| `kv-live-surgery` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `lake-temp-glm` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `layout-config-recreation` | FAIL | PASS | FAIL | PASS | Pending | Pending |
| `layout-config-recreation2` | PASS | PASS | PASS | PASS | Pending | Pending |
| `legacy-utility-triage` | FAIL | FAIL | FAIL | PASS | Pending | Pending |
| `live-database-cutover` | PASS | FAIL | FAIL | FAIL | Pending | Pending |
| `medical-claims-processing` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `mp-checkpoint-consolidation` | PASS | PASS | FAIL | FAIL | Pending | Pending |
| `music-harmony` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `mvcc-lsm-compaction` | PASS | PASS | FAIL | PASS | Pending | Pending |
| `nextjs-performance` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `ontology-kg-querying` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `payments-pipeline-fix` | PASS | PASS | PASS | PASS | Pending | Pending |
| `photonic-waveguide-routing` | PASS | PASS | PASS | PASS | Pending | Pending |
| `pretrain-shard-corruption` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `production-planning` | PASS | PASS | PASS | FAIL | Pending | Pending |
| `protein-autointerp-disulfide` | PASS | PASS | PASS | PASS | Pending | Pending |
| `react-lead-form` | PASS | PASS | FAIL | FAIL | Pending | Pending |
| `retro-console-soc` | PASS | PASS | PASS | PASS | Pending | Pending |
| `risk-scorer-replay` | FAIL | PASS | PASS | PASS | Pending | Pending |
| `roy-polymorph-cn` | FAIL | FAIL | FAIL | PASS | Pending | Pending |
| `rs-archive-clone` | FAIL | PASS | PASS | PASS | Pending | Pending |
| `satb-audio-transcription` | PASS | PASS | PASS | PASS | Pending | Pending |
| `session-window-debug` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `sglang-qwen-burst` | FAIL | PASS | FAIL | FAIL | Pending | Pending |
| `sound-change-cascade` | PASS | PASS | PASS | PASS | Pending | Pending |
| `takens-embedding-lean` | FAIL | PASS | PASS | PASS | Pending | Pending |
| `telecom-entity-resolution` | PASS | PASS | PASS | PASS | Pending | Pending |
| `uefi-bootkit` | PASS | FAIL | PASS | PASS | Pending | Pending |
| `vba-userform-port` | FAIL | FAIL | PASS | FAIL | Pending | Pending |
| `vf2-speedup-networkx` | PASS | PASS | FAIL | PASS | Pending | Pending |
| `vllm-deepseek-streaming` | FAIL | FAIL | FAIL | FAIL | Pending | Pending |
| `vpp-loss-divergence` | PASS | PASS | PASS | PASS | Pending | Pending |
| `wal-recovery-ordering` | PASS | FAIL | PASS | FAIL | Pending | Pending |
| `wdm-design` | PASS | FAIL | PASS | PASS | Pending | Pending |
