# Data Dictionary

| Table | Grain | Purpose |
|---|---|---|
| `entities.csv` | Experiment | Experiment configuration, hypothesis, cohort sizes, conversion outcomes, confidence, and guardrail issues. |
| `daily_metrics.csv` | Experiment x day x funnel stage | Daily funnel movement across signal captured, qualified, meeting booked, opportunity created, and POC started. |
| `source_events.csv` | Source event | Messy GTM inputs such as intent spikes, website visits, routing gaps, enrichment gaps, and CRM sync misses. |
| `recommended_actions.csv` | Action candidate | Automation and instrumentation fixes with effort, dependency, expected lift, and hours saved. |
| `data_quality_checks.csv` | Quality check | Guardrail checks for source freshness, identity resolution, routing completeness, consent, CRM sync, and attribution. |
| `analysis/outputs/priority_queue.csv` | Scored experiment | Model output with system score, readiness score, lift, confidence, decision, and next action. |
| `analysis/outputs/model_summary.json` | Run summary | Aggregate outputs from the scoring pipeline. |

## Decision Fields

| Field | Definition |
|---|---|
| `lift_pct` | Treatment opportunity conversion lift versus matched control. |
| `readiness_score` | Composite of data quality, confidence, automation leverage, speed to lead, and guardrail count. |
| `system_score` | Weighted model score used to rank experiments for leadership review. |
| `decision` | Scale, fix instrumentation, retest, pause, or monitor. |
