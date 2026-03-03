import argparse
import json
import csv
from compliance_rag.rules.issues import load_issues

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=["json", "csv"], default="json", help="Export format (json or csv)")
    parser.add_argument("--out", required=True, help="Output file path")
    args = parser.parse_args()

    issues = load_issues()
    if args.format == "json":
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(issues, f, indent=2, ensure_ascii=False)
        print(f"Exported {len(issues)} issues to {args.out} (JSON)")
    else:
        if not issues:
            print("No issues to export.")
            return
        keys = sorted({k for issue in issues for k in issue.keys()})
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            for issue in issues:
                writer.writerow(issue)
        print(f"Exported {len(issues)} issues to {args.out} (CSV)")

if __name__ == "__main__":
    main()
