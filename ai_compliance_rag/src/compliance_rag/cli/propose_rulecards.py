import argparse, json
from dotenv import load_dotenv
from rag.store import load_index
from rag.rulecards import propose_rulecards_from_regulation

def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--reg-index", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-rules", type=int, default=20)
    ap.add_argument("--jurisdiction-hint", default="")
    args = ap.parse_args()

    reg = load_index(args.reg_index)
    rules = propose_rulecards_from_regulation(reg_index=reg, max_rules=args.max_rules, jurisdiction_hint=args.jurisdiction_hint)

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(rules, f, ensure_ascii=False, indent=2)

    print("Saved rule cards:", args.out, "count:", len(rules))

    # Audit log: rulecards_proposed
    import getpass
    import socket
    import rag.audit as audit
    import hashlib
    import os
    actor = {
        "identity": getpass.getuser(),
        "role": "user",
        "host": socket.gethostname()
    }
    tenant = "default"
    objects = {"reg_index": args.reg_index, "rules_out": args.out}
    audit.log_event(
        "rulecards_proposed",
        actor=actor,
        tenant=tenant,
        objects=objects,
        metadata={"max_rules": args.max_rules, "jurisdiction_hint": args.jurisdiction_hint, "rule_count": len(rules)}
    )

    # --- Auto-check all plans if rulecards changed ---
    RULES_HASH_PATH = os.path.join("data", "rules_last_hash.txt")
    def compute_file_hash(path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while True:
                chunk = f.read(8192)
                if not chunk:
                    break
                h.update(chunk)
        return h.hexdigest()

    new_hash = compute_file_hash(args.out)
    last_hash = None
    if os.path.exists(RULES_HASH_PATH):
        with open(RULES_HASH_PATH, "r", encoding="utf-8") as f:
            last_hash = f.read().strip()
    if new_hash != last_hash:
        # Save new hash
        os.makedirs(os.path.dirname(RULES_HASH_PATH), exist_ok=True)
        with open(RULES_HASH_PATH, "w", encoding="utf-8") as f:
            f.write(new_hash)
        # Trigger auto_checks.py for all plans
        print("Rulecards changed. Triggering auto-check for all plans...")
        import subprocess
        plans_dir = "data/plans"
        reg_index = args.reg_index
        rules = args.out
        results_dir = "data/results"
        # Only run if plans_dir exists and has .json files
        if os.path.isdir(plans_dir) and any(fn.endswith(".json") for fn in os.listdir(plans_dir)):
            subprocess.run([
                "python", "-m", "scripts.auto_checks",
                "--plans-dir", plans_dir,
                "--reg-index", reg_index,
                "--rules", rules,
                "--results-dir", results_dir
            ], check=False)
            audit.log_event(
                "rulecards_changed",
                actor=actor,
                tenant=tenant,
                objects={"rules_out": args.out},
                metadata={"auto_checked": True, "plans_dir": plans_dir}
            )
        else:
            print(f"No plans found in {plans_dir}; skipping auto-check.")
    else:
        print("Rulecards unchanged; no auto-check triggered.")

if __name__ == "__main__":
    main()
