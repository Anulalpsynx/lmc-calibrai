# Facts table: click-task-factory demo video

Every figure on screen or in the narration, with its source. All are **measured** (none estimated or illustrative).

| claim | value | source | type |
|---|---|---|---|
| base repository and release | pallets/click 8.5.1, commit cf19179e8e2f | evidence/bootstrap.json | measured |
| existing click tests kept green | 2,410 | evidence/baseline.json (passing in all 3 runs) | measured |
| ideas sampled, definitive run | 12 | evidence/funnel.json (seed 7) | measured |
| rejected because click already had them | 4 | evidence/funnel.json, filters.json | measured |
| failed a check in build | 3 | evidence/runs/click-seed7/summary.json | measured |
| tasks shipped | 5 | evidence/funnel.json | measured |
| nop 0.0 and oracle 1.0, three runs each | all 5 | evidence/runs/click-seed7/gates/*.json | measured |
| manual fixes | 0 | evidence/report.md | measured |
| second seed shipped | 7 more | evidence/report-seed11.md | measured |
| replay | byte-identical, 0 model calls | evidence/repeatability.json | measured |
| model cost | $0 (Google AI Studio free tier only) | evidence/runs/*/usage.jsonl, profiles/free.yaml | measured |
| "required" probe example | idea [9] rejected; probe printed `[required]` | evidence/runs/click-seed7/filters.json | measured |
| clean-clone validate | 21 unit tests pass; 5/5 tasks lint ok, nop 0.0, oracle 1.0 | clean clone log, 2026-12-04 | measured |

Stills in `stills/` are rendered from those files by make_stills.py (text copied, not retyped).
No personal data appears on screen; no masks are needed.
