import argparse, json
from dotenv import load_dotenv
from compliance_rag.storage.store import load_index
from compliance_rag.checks.checker import check_plan_against_rules

def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan-index", required=True)
    ap.add_argument("--reg-index", required=True)
    ap.add_argument("--rules", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    plan = load_index(args.plan_index)
    reg = load_index(args.reg_index)
    rules = json.load(open(args.rules, "r", encoding="utf-8"))

    out = check_plan_against_rules(plan_index=plan, reg_index=reg, rules=rules)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("Saved results:", args.out)
    print("Summary:", out["summary"])

if __name__ == "__main__":
    main()
