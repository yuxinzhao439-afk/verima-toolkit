# Paper Ablation Controls

All controls preserve the same task set, final scorer, sampling parameters, and
maximum iteration budgets unless the experiment explicitly reports otherwise.

| Paper setting | CLI control | Effect |
| --- | --- | --- |
| Full | no ablation flag | Full two-agent waveform and memory workflow. |
| w/o Cross-task Insight | `--no_insight` | Disables successful insights carried across tasks. |
| w/o Task-local Reflection | `--no_reflection` | Disables failed-attempt reflections within a task. |
| w/o Loop-local Wave Memory | `--no-wave-memory` | Removes prior wave-debug outcomes from subsequent diagnosis and repair prompts. |
| w/o All Memory | `--no-all-memory` | Disables insight, reflection, and wave memory together. |
| w/o Semantic Evidence | `--no-semantic-evidence` | Keeps two agents and raw waveform/mismatch input but withholds Agent 1's structured diagnosis from Agent 2. |
| Single Wave Agent | `--wave-debug-mode single` | Replaces the diagnosis/repair pair with one waveform-debugging agent. |
| w/o Candidate Selection | `--no_candidate_select` | Uses the generated answer without retrieved-candidate replacement. |
| w/o Knowledge Retrieval | `--no_knowledge` | Disables external design-knowledge retrieval. |
| w/o Online Research | `--no-online-research` | Disables online research during waveform root-cause analysis. |
| w/o All Knowledge | `--no-all-knowledge` | Disables knowledge retrieval, retrieved-candidate selection, and waveform online research. |

Use `--sampling-seed 1`, `2`, and `3` for the three reported repeated runs.
`--task-seed` independently controls task traversal when task order is random.
