import csv
import math
import random
import subprocess
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"


RANDOM = random.Random(42)

MOTIONS = [
    ("Inbound speed to lead", "Inbound", 0.135, 34000, "React to high intent form fills inside the first five minutes."),
    ("Outbound AI SDR", "Outbound", 0.092, 41000, "Use account signals to personalize outbound sequencing."),
    ("Website visitor retargeting", "Retargeting", 0.072, 28000, "Turn anonymous high fit visits into routed follow up."),
    ("Closed lost reactivation", "Reactivation", 0.058, 52000, "Reopen dormant demand with new trigger based plays."),
    ("Expansion signal mining", "Expansion", 0.081, 68000, "Use product and CRM signals to surface expansion candidates."),
    ("Event no show recovery", "Events", 0.049, 22000, "Recover no show demand with automated follow up."),
]

PERSONAS = [
    ("RevOps leader", 1.13),
    ("VP Sales", 1.08),
    ("Growth leader", 1.18),
    ("Marketing ops", 0.96),
    ("Founder", 0.88),
    ("Customer success", 0.92),
]

CHANNELS = [
    ("Email plus LinkedIn", 1.04),
    ("Phone plus email", 1.13),
    ("Website handoff", 1.22),
    ("CRM task automation", 0.98),
    ("Event follow up", 0.86),
]

ICP_TIERS = [("Enterprise", 1.25), ("Mid market", 1.0), ("Growth", 0.82)]

OWNERS = ["Growth engineering", "RevOps", "Sales systems", "Lifecycle growth", "Product analytics"]

CHECKS = [
    ("Signal freshness", "Signals updated inside 24 hours", 0.92),
    ("Identity match", "Lead and account identity resolved", 0.88),
    ("Routing completeness", "Owner and next step available", 0.86),
    ("Consent coverage", "Contact policy and region rules satisfied", 0.94),
    ("CRM sync", "Experiment events visible in CRM", 0.9),
    ("Attribution join", "Campaign, worker, and opportunity IDs linked", 0.84),
]

ACTION_TYPES = [
    ("Routing automation", "Create deterministic routing rule for qualified records", 7.5, 5.2),
    ("Signal enrichment", "Add missing firmographic or intent field before scoring", 5.0, 4.1),
    ("Worker playbook update", "Promote winning branch into the reusable worker playbook", 9.0, 7.4),
    ("CRM instrumentation", "Add event and handoff fields to the CRM sync", 6.0, 5.9),
    ("Alert workflow", "Notify owner when guardrail breach blocks scale decision", 3.5, 2.8),
]

EVENT_TYPES = [
    "Intent spike",
    "Website visit",
    "Inbound form",
    "Reply positive",
    "Call connected",
    "Meeting booked",
    "Opportunity created",
    "CRM sync miss",
    "Routing gap",
    "Enrichment gap",
]


def write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def clamp(value, low, high):
    return max(low, min(high, value))


def make_experiments():
    experiments = []
    for index in range(1, 25):
        motion_name, motion, base_rate, deal_value, hypothesis = MOTIONS[(index - 1) % len(MOTIONS)]
        persona, persona_factor = PERSONAS[(index + 1) % len(PERSONAS)]
        channel, channel_factor = CHANNELS[(index + 2) % len(CHANNELS)]
        tier, tier_factor = ICP_TIERS[(index + 3) % len(ICP_TIERS)]

        control_leads = RANDOM.randint(320, 980)
        treatment_leads = int(control_leads * RANDOM.uniform(0.88, 1.32))
        quality_factor = RANDOM.uniform(0.74, 1.12)
        speed_minutes = int(clamp(RANDOM.gauss(21, 13), 3, 76))
        speed_factor = 1.16 if speed_minutes <= 8 else 1.05 if speed_minutes <= 18 else 0.92 if speed_minutes <= 35 else 0.78
        treatment_rate = base_rate * persona_factor * channel_factor * quality_factor * speed_factor
        control_rate = base_rate * RANDOM.uniform(0.82, 1.04)
        treatment_opportunities = max(8, int(treatment_leads * treatment_rate))
        control_opportunities = max(7, int(control_leads * control_rate))
        treatment_meetings = max(treatment_opportunities + 8, int(treatment_leads * treatment_rate * RANDOM.uniform(1.55, 2.25)))
        control_meetings = max(control_opportunities + 5, int(control_leads * control_rate * RANDOM.uniform(1.45, 2.05)))
        treatment_pipeline = int(treatment_opportunities * deal_value * tier_factor * RANDOM.uniform(0.72, 1.38))
        control_pipeline = int(control_opportunities * deal_value * tier_factor * RANDOM.uniform(0.68, 1.15))
        guardrails = RANDOM.choices([0, 1, 2, 3], weights=[46, 32, 16, 6], k=1)[0]
        confidence = clamp(RANDOM.gauss(0.82, 0.08) + (treatment_leads - 450) / 4200 - guardrails * 0.025, 0.55, 0.96)
        stage = RANDOM.choices(["Design", "Running", "Readout", "Systemized"], weights=[14, 28, 32, 26], k=1)[0]

        experiments.append(
            {
                "experiment_id": f"EXP{index:03d}",
                "motion": motion,
                "motion_name": motion_name,
                "persona": persona,
                "icp_tier": tier,
                "channel": channel,
                "owner": OWNERS[index % len(OWNERS)],
                "stage": stage,
                "start_date": (date(2026, 1, 5) + timedelta(days=index * 4)).isoformat(),
                "end_date": (date(2026, 1, 19) + timedelta(days=index * 4)).isoformat(),
                "hypothesis": hypothesis,
                "control_leads": control_leads,
                "treatment_leads": treatment_leads,
                "control_meetings": control_meetings,
                "treatment_meetings": treatment_meetings,
                "control_opportunities": control_opportunities,
                "treatment_opportunities": treatment_opportunities,
                "control_pipeline": control_pipeline,
                "treatment_pipeline": treatment_pipeline,
                "median_speed_to_lead_minutes": speed_minutes,
                "confidence": f"{confidence:.2f}",
                "guardrail_issues": guardrails,
                "next_action": next_action(stage, guardrails, confidence),
            }
        )
    return experiments


def next_action(stage, guardrails, confidence):
    if guardrails >= 2:
        return "Fix source and routing guardrails before scale."
    if confidence < 0.76:
        return "Run another cycle with a larger matched cohort."
    if stage == "Systemized":
        return "Audit weekly drift and keep playbook active."
    return "Prepare readout and promote if quality checks pass."


def make_quality(experiments):
    rows = []
    for experiment in experiments:
        guardrails = int(experiment["guardrail_issues"])
        speed = int(experiment["median_speed_to_lead_minutes"])
        for check_name, definition, base_pass in CHECKS:
            penalty = guardrails * 0.08 + (0.06 if speed > 35 and check_name in {"Routing completeness", "Signal freshness"} else 0)
            pass_prob = clamp(base_pass - penalty + RANDOM.uniform(-0.08, 0.06), 0.45, 0.99)
            status = "Pass" if RANDOM.random() < pass_prob else RANDOM.choice(["Warn", "Fail"])
            score = clamp(RANDOM.gauss(91 if status == "Pass" else 68 if status == "Warn" else 49, 6), 35, 99)
            rows.append(
                {
                    "check_id": f"CHK-{experiment['experiment_id']}-{check_name[:3].upper()}",
                    "experiment_id": experiment["experiment_id"],
                    "check_name": check_name,
                    "definition": definition,
                    "status": status,
                    "score": f"{score:.1f}",
                    "owner": "Data systems" if check_name in {"CRM sync", "Attribution join"} else "Growth engineering",
                }
            )
    return rows


def make_actions(experiments):
    rows = []
    action_id = 1
    for experiment in experiments:
        selected = RANDOM.sample(ACTION_TYPES, 3)
        for action_type, description, hours, lift in selected:
            effort = clamp(RANDOM.gauss(hours, 2.4), 2, 18)
            rows.append(
                {
                    "action_id": f"ACT{action_id:04d}",
                    "experiment_id": experiment["experiment_id"],
                    "action_type": action_type,
                    "description": description,
                    "effort_hours": f"{effort:.1f}",
                    "hours_saved_weekly": f"{clamp(RANDOM.gauss(hours / 1.8, 1.1), 1.0, 9.5):.1f}",
                    "expected_lift_pct": f"{clamp(RANDOM.gauss(lift, 2.2), 1.2, 14.5):.1f}",
                    "dependency": RANDOM.choice(["CRM field", "Signal feed", "Sales SLA", "Worker prompt", "None"]),
                    "status": RANDOM.choice(["Ready", "In review", "Backlog", "Running"]),
                }
            )
            action_id += 1
    return rows


def make_events(experiments):
    rows = []
    event_id = 1
    start = date(2026, 1, 1)
    for experiment in experiments:
        for day in range(1, 43):
            events_today = RANDOM.randint(0, 3)
            for _ in range(events_today):
                event_type = RANDOM.choices(EVENT_TYPES, weights=[13, 14, 9, 11, 8, 10, 8, 8, 9, 10], k=1)[0]
                severity = "High" if event_type in {"CRM sync miss", "Routing gap"} and RANDOM.random() < 0.42 else RANDOM.choice(["Low", "Medium", "Medium"])
                rows.append(
                    {
                        "event_id": f"EVT{event_id:05d}",
                        "event_date": (start + timedelta(days=day)).isoformat(),
                        "experiment_id": experiment["experiment_id"],
                        "event_type": event_type,
                        "severity": severity,
                        "source_system": RANDOM.choice(["CRM", "Worker logs", "Web analytics", "Enrichment", "Sales notes"]),
                        "estimated_pipeline_at_risk": int(RANDOM.uniform(1200, 22000) * (1.8 if severity == "High" else 1.0)),
                    }
                )
                event_id += 1
    return rows


def make_daily(experiments):
    rows = []
    start = date(2026, 1, 1)
    stages = [
        ("Signal captured", 0.86),
        ("Qualified", 0.42),
        ("Meeting booked", 0.19),
        ("Opportunity created", 0.082),
        ("POC started", 0.037),
    ]
    for experiment in experiments:
        base = int(experiment["treatment_leads"]) / 42
        for day in range(42):
            weekday_factor = 0.72 if (start + timedelta(days=day)).weekday() >= 5 else 1.0
            cycle = 1 + math.sin(day / 5.8) * 0.08
            for stage, rate in stages:
                count = max(0, int(RANDOM.gauss(base * rate * weekday_factor * cycle, max(1.0, base * rate * 0.12))))
                rows.append(
                    {
                        "date": (start + timedelta(days=day)).isoformat(),
                        "experiment_id": experiment["experiment_id"],
                        "funnel_stage": stage,
                        "count": count,
                        "median_minutes_in_stage": int(clamp(RANDOM.gauss(38 / max(rate, 0.05), 14), 4, 720)),
                    }
                )
    return rows


def make_summary(experiments):
    return [
        {
            "metric": "Experiments modeled",
            "value": len(experiments),
            "definition": "Structured GTM tests across motion, persona, ICP tier, and channel.",
        },
        {
            "metric": "Control leads",
            "value": sum(int(item["control_leads"]) for item in experiments),
            "definition": "Synthetic baseline cohort records generated from B2B GTM conversion assumptions.",
        },
        {
            "metric": "Treatment leads",
            "value": sum(int(item["treatment_leads"]) for item in experiments),
            "definition": "Synthetic treatment cohort records exposed to automation or playbook changes.",
        },
        {
            "metric": "Treatment pipeline",
            "value": sum(int(item["treatment_pipeline"]) for item in experiments),
            "definition": "Modeled pipeline value based on opportunities and ICP tier deal ranges.",
        },
    ]


def main():
    experiments = make_experiments()
    write_csv(
        DATA_DIR / "entities.csv",
        experiments,
        [
            "experiment_id",
            "motion",
            "motion_name",
            "persona",
            "icp_tier",
            "channel",
            "owner",
            "stage",
            "start_date",
            "end_date",
            "hypothesis",
            "control_leads",
            "treatment_leads",
            "control_meetings",
            "treatment_meetings",
            "control_opportunities",
            "treatment_opportunities",
            "control_pipeline",
            "treatment_pipeline",
            "median_speed_to_lead_minutes",
            "confidence",
            "guardrail_issues",
            "next_action",
        ],
    )
    write_csv(DATA_DIR / "data_quality_checks.csv", make_quality(experiments), ["check_id", "experiment_id", "check_name", "definition", "status", "score", "owner"])
    write_csv(DATA_DIR / "recommended_actions.csv", make_actions(experiments), ["action_id", "experiment_id", "action_type", "description", "effort_hours", "hours_saved_weekly", "expected_lift_pct", "dependency", "status"])
    write_csv(DATA_DIR / "source_events.csv", make_events(experiments), ["event_id", "event_date", "experiment_id", "event_type", "severity", "source_system", "estimated_pipeline_at_risk"])
    write_csv(DATA_DIR / "daily_metrics.csv", make_daily(experiments), ["date", "experiment_id", "funnel_stage", "count", "median_minutes_in_stage"])
    write_csv(DATA_DIR / "synthetic_operating_data.csv", make_summary(experiments), ["metric", "value", "definition"])
    subprocess.run(["python3", str(ROOT / "scripts" / "score_operating_data.py")], check=True)


if __name__ == "__main__":
    main()
