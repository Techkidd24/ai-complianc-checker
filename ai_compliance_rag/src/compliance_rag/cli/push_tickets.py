import argparse
from compliance_rag.rules.issues import load_issues, push_ticket_mock

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--severity", default="High", help="Push only issues with this severity (default: High)")
    parser.add_argument("--status", default="Open", help="Push only issues with this status (default: Open)")
    parser.add_argument("--destination", default="mock", help="Mock destination name")
    args = parser.parse_args()

    issues = load_issues()
    count = 0
    for issue in issues:
        if issue.get("severity") == args.severity and issue.get("status") == args.status:
            payload = push_ticket_mock(issue["issue_id"], destination=args.destination)
            if payload:
                print(f"Pushed ticket for issue {issue['issue_id']} to {args.destination} (external_ticket_id={payload['external_ticket_id']})")
                count += 1
    print(f"Total tickets pushed: {count}")

if __name__ == "__main__":
    main()
