import argparse
import json
import time
import csv
from pathlib import Path
from .store import load_index
from .checker import check_plan_against_rules

def evidence_provided_rate(results):
    fail_results = [r for r in results if r["status"] == "Fail"]
    if not fail_results:
        return 1.0
    usable = 0
    for r in fail_results:
        plan_evs = r.get("evidence_pointer", {}).get("plan", [])
        for ev in plan_evs:
            if ev.get("source_name") and ev.get("chunk_id") and (ev.get("page") is not None or ev.get("chunk_index") is not None):
                usable += 1
                break
    return usable / len(fail_results) if fail_results else 1.0

def dump_failures_csv(results, out_csv):
    fail_results = [r for r in results if r["status"] == "Fail"]
    if not fail_results:
        return
    keys = ["rule_id", "explanation", "severity", "effective_date", "evidence_pointer"]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for r in fail_results:
            row = {k: r.get(k, "") for k in keys}
            row["evidence_pointer"] = json.dumps(row["evidence_pointer"], ensure_ascii=False)
            writer.writerow(row)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan-index", required=True, help="Path to plan index JSON")
    parser.add_argument("--reg-index", required=True, help="Path to regulation index JSON")
    parser.add_argument("--rules", required=True, help="Path to rules JSON")
    parser.add_argument("--out-json", required=True, help="Output JSON report")
    parser.add_argument("--out-csv", required=True, help="Output CSV of Fail results")
    parser.add_argument("--max-rules", type=int, default=20, help="Max rules to check (default: 20)")
    args = parser.parse_args()

    plan_index = load_index(args.plan_index)
    reg_index = load_index(args.reg_index)
    with open(args.rules, "r", encoding="utf-8") as f:
        rules = json.load(f)
    rules = rules[:args.max_rules]

    start = time.time()
    results_obj = check_plan_against_rules(
        plan_index=plan_index,
        reg_index=reg_index,
        rules=rules
    )
    elapsed = time.time() - start

    results = results_obj["results"]
    summary = results_obj["summary"]
    evidence_rate = evidence_provided_rate(results)

    report = {
        "runtime_seconds": elapsed,
        "summary": summary,
        "evidence_provided_rate": evidence_rate,
        "fail_count": summary["Fail"],
        "fail_results": [r for r in results if r["status"] == "Fail"]
    }
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    dump_failures_csv(results, args.out_csv)
    print(f"Eval complete. Runtime: {elapsed:.2f}s, Pass: {summary['Pass']}, Fail: {summary['Fail']}, NeedsReview: {summary['NeedsReview']}, Evidence rate: {evidence_rate:.2%}")

if __name__ == "__main__":
    main()
