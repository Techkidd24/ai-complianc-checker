import argparse
import json
from compliance_rag.rules.issues import create_issue_from_result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", required=True, help="Check results JSON file")
    parser.add_argument("--owner", required=True, help="Owner to assign to new issues")
    parser.add_argument("--include-needsreview", action="store_true", help="Also create issues for NeedsReview results")
    parser.add_argument("--severity", default="High", help="Severity to assign to new issues (default: High)")
    args = parser.parse_args()

    with open(args.results, "r", encoding="utf-8") as f:
        results_obj = json.load(f)
    run_id = results_obj.get("run_id")
    plan_ref = results_obj.get("plan_id")
    for rule_result in results_obj.get("results", []):
        if rule_result["status"] == "Fail" or (args.include_needsreview and rule_result["status"] == "NeedsReview"):
            create_issue_from_result(
                run_id,
                plan_ref,
                rule_result,
                severity=args.severity,
                owner=args.owner,
                status="Open"
            )
            print(f"Issue created for rule_id={rule_result['rule_id']} status={rule_result['status']}")

if __name__ == "__main__":
    main()
