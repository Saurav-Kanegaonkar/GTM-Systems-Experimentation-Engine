# Data Sources

This project uses synthetic, workflow-shaped data for an AI-native GTM experimentation system. The data does not represent any real company performance.

The generator is deterministic and lives in `scripts/generate_synthetic_data.py`.

- `entities.csv`: 24 experiment records across GTM motion, persona, ICP tier, channel, owner, hypothesis, cohort size, conversion outcome, speed to lead, confidence, and guardrail issues.
- `daily_metrics.csv`: 5,040 experiment-day-stage records for signal capture, qualification, meeting booking, opportunity creation, and POC start.
- `source_events.csv`: Source-style events for intent spikes, website visits, inbound forms, positive replies, call connects, CRM sync misses, routing gaps, and enrichment gaps.
- `recommended_actions.csv`: 72 automation and instrumentation actions with effort, expected lift, dependency, and weekly hours saved.
- `data_quality_checks.csv`: 144 quality checks covering signal freshness, identity match, routing completeness, consent coverage, CRM sync, and attribution join.
- `synthetic_operating_data.csv`: Summary rows used to document the generated operating set.

The scoring model writes `analysis/outputs/priority_queue.csv` and `analysis/outputs/model_summary.json`.
