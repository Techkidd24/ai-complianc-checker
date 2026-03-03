import argparse
import os
import json
import time
import uuid
from pathlib import Path

from compliance_rag.storage.store import load_index
from compliance_rag.checks.checker import check_plan_against_rules
from compliance_rag.core import audit

PLANS_STATE_PATH = os.path.join("data", "plans_state.json")

def update_plans_state(plan_id, last_checked):
    state = {}
    if os.path.exists(PLANS_STATE_PATH):
        with open(PLANS_STATE_PATH, "r", encoding="utf-8") as f:
            state = json.load(f)
    state[plan_id] = {"last_checked_timestamp": last_checked}
    with open(PLANS_STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plans-dir", required=True, help="Directory containing plan index JSON files")
    parser.add_argument("--reg-index", required=True, help="Regulation index JSON")
    parser.add_argument("--rules", required=True, help="Rules JSON")
    parser.add_argument("--results-dir", default="data/results", help="Directory to store check results")
    parser.add_argument("--max-plans", type=int, default=100, help="Max plans to check (default: 100)")
    args = parser.parse_args()

    plans = sorted([str(p) for p in Path(args.plans_dir).glob("*.json")])[:args.max_plans]
    reg_index = load_index(args.reg_index)
    with open(args.rules, "r", encoding="utf-8") as f:
        rules = json.load(f)

    os.makedirs(args.results_dir, exist_ok=True)

    import getpass
    import socket
    actor = {
        "identity": getpass.getuser(),
        "role": "user",
        "host": socket.gethostname()
    }
    tenant = "default"

    for plan_path in plans:
        plan_index = load_index(plan_path)
        run_id = str(uuid.uuid4())
        results_obj = check_plan_against_rules(
            plan_index=plan_index,
            reg_index=reg_index,
            rules=rules
        )
        results_obj["run_id"] = run_id
        results_obj["plan_id"] = plan_path
        results_obj["timestamp"] = time.time()
        out_path = os.path.join(args.results_dir, f"{run_id}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results_obj, f, indent=2, ensure_ascii=False)
        update_plans_state(plan_path, time.time())
        # Audit log: check_executed
        rule_ids = [r.get("rule_id") for r in rules]
        version_keys = [r.get("rule_version_key") for r in rules]
        audit.log_event(
            "check_executed",
            actor=actor,
            tenant=tenant,
            objects={"plan_id": plan_path, "run_id": run_id},
            metadata={
                "rule_ids": rule_ids,
                "rule_version_keys": version_keys,
                "results_summary": results_obj.get("summary", {})
            }
        )
        print(f"Checked plan {plan_path}, results saved to {out_path}")

if __name__ == "__main__":
    main()
