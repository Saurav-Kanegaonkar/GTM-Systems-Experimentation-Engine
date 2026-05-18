-- Funnel conversion by experiment
select
  experiment_id,
  sum(case when funnel_stage = 'Signal captured' then count else 0 end) as signals,
  sum(case when funnel_stage = 'Qualified' then count else 0 end) as qualified,
  sum(case when funnel_stage = 'Meeting booked' then count else 0 end) as meetings,
  sum(case when funnel_stage = 'Opportunity created' then count else 0 end) as opportunities
from daily_metrics
group by 1
order by opportunities desc;

-- Quality blockers by check type
select
  check_name,
  count(*) as checks,
  sum(case when status <> 'Pass' then 1 else 0 end) as warnings_or_failures,
  avg(score) as avg_score
from data_quality_checks
group by 1
order by warnings_or_failures desc, avg_score asc;

-- Automation actions ranked by lift per hour
select
  experiment_id,
  action_type,
  expected_lift_pct,
  effort_hours,
  expected_lift_pct / nullif(effort_hours, 0) as lift_per_hour
from recommended_actions
order by lift_per_hour desc;
