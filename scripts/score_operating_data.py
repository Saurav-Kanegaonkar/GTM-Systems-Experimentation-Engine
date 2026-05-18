import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "analysis" / "outputs"


def read_csv(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def clamp(value, low, high):
    return max(low, min(high, value))


def score_experiment(row, quality_rows, action_rows):
    quality = [item for item in quality_rows if item["experiment_id"] == row["experiment_id"]]
    actions = [item for item in action_rows if item["experiment_id"] == row["experiment_id"]]
    failing_checks = sum(1 for item in quality if item["status"] != "Pass")
    avg_quality = sum(float(item["score"]) for item in quality) / max(1, len(quality))
    automation_hours = sum(float(item["hours_saved_weekly"]) for item in actions)
    expected_lift = sum(float(item["expected_lift_pct"]) for item in actions) / max(1, len(actions))

    treatment_rate = float(row["treatment_opportunities"]) / max(1, float(row["treatment_leads"]))
    control_rate = float(row["control_opportunities"]) / max(1, float(row["control_leads"]))
    lift_pct = ((treatment_rate - control_rate) / max(0.001, control_rate)) * 100
    confidence = float(row["confidence"])
    speed = float(row["median_speed_to_lead_minutes"])
    guardrails = int(row["guardrail_issues"])
    pipeline = float(row["treatment_pipeline"])

    readiness = clamp((avg_quality * 0.58) + (confidence * 28) + (automation_hours * 1.7) - (failing_checks * 7) - (guardrails * 9) - (max(0, speed - 20) * 0.22), 0, 100)
    lift_component = max(0, lift_pct) * 0.48
    pipeline_component = min(24, pipeline / 150000)
    drag = abs(min(0, lift_pct)) * 0.55 + guardrails * 3.5
    system_score = clamp(lift_component + (readiness * 0.42) + pipeline_component + (expected_lift * 0.52) - drag, 0, 100)

    if lift_pct >= 14 and confidence >= 0.82 and readiness >= 72 and guardrails <= 1:
        decision = "Scale"
    elif lift_pct >= 8 and readiness < 72:
        decision = "Fix instrumentation"
    elif confidence < 0.78 or float(row["treatment_leads"]) < 450:
        decision = "Retest"
    elif lift_pct < 4 and guardrails >= 2:
        decision = "Pause"
    else:
        decision = "Monitor"

    return {
        "experiment_id": row["experiment_id"],
        "motion": row["motion"],
        "persona": row["persona"],
        "icp_tier": row["icp_tier"],
        "channel": row["channel"],
        "owner": row["owner"],
        "hypothesis": row["hypothesis"],
        "decision": decision,
        "system_score": f"{system_score:.1f}",
        "readiness_score": f"{readiness:.1f}",
        "lift_pct": f"{lift_pct:.1f}",
        "confidence": f"{confidence:.2f}",
        "failing_checks": str(failing_checks),
        "guardrail_issues": str(guardrails),
        "median_speed_to_lead_minutes": row["median_speed_to_lead_minutes"],
        "manual_hours_saved_weekly": f"{automation_hours:.1f}",
        "treatment_pipeline": f"{pipeline:.0f}",
        "next_action": row["next_action"],
    }


def main():
    experiments = read_csv(DATA_DIR / "entities.csv")
    quality = read_csv(DATA_DIR / "data_quality_checks.csv")
    actions = read_csv(DATA_DIR / "recommended_actions.csv")

    scored = [score_experiment(row, quality, actions) for row in experiments]
    scored.sort(key=lambda item: float(item["system_score"]), reverse=True)

    fields = [
        "experiment_id",
        "motion",
        "persona",
        "icp_tier",
        "channel",
        "owner",
        "hypothesis",
        "decision",
        "system_score",
        "readiness_score",
        "lift_pct",
        "confidence",
        "failing_checks",
        "guardrail_issues",
        "median_speed_to_lead_minutes",
        "manual_hours_saved_weekly",
        "treatment_pipeline",
        "next_action",
    ]
    write_csv(OUTPUT_DIR / "priority_queue.csv", scored, fields)

    summary = {
        "experiment_count": len(scored),
        "scale_ready": sum(1 for item in scored if item["decision"] == "Scale"),
        "fix_instrumentation": sum(1 for item in scored if item["decision"] == "Fix instrumentation"),
        "weekly_hours_saved": round(sum(float(item["manual_hours_saved_weekly"]) for item in scored), 1),
        "pipeline_modeled": round(sum(float(item["treatment_pipeline"]) for item in scored), 0),
        "top_experiment": scored[0]["experiment_id"],
        "top_decision": scored[0]["decision"],
    }
    (OUTPUT_DIR / "model_summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    for item in scored[:8]:
        print(
            f"{item['experiment_id']}: {item['decision']} | score={item['system_score']} | "
            f"lift={item['lift_pct']}% | readiness={item['readiness_score']}"
        )


if __name__ == "__main__":
    main()
