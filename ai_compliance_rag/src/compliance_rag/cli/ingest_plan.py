import argparse
from dotenv import load_dotenv
from compliance_rag.ingest.pdf_extract import extract_pdf_pages
from compliance_rag.storage.store import build_index, save_index

def main():
    load_dotenv()
    import getpass
    import socket
    from compliance_rag.core import audit

    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True, help="Path to PDF file")
    ap.add_argument("--out", required=True, help="Output index JSON file")
    ap.add_argument("--chunk-size", type=int, default=350, help="Target words per chunk (default: 350)")
    ap.add_argument("--overlap", type=int, default=60, help="Words of overlap between chunks (default: 60)")
    ap.add_argument("--include-metadata", action="store_true", help="Include PDF metadata in index")
    ap.add_argument("--auto-check", action="store_true", help="Immediately run checks after ingest and store results")
    ap.add_argument("--reg-index", help="Regulation index for auto-check")
    ap.add_argument("--rules", help="Rules file for auto-check")
    args = ap.parse_args()

    # Extract pages and (optionally) metadata
    pdf_result = extract_pdf_pages(args.pdf, include_metadata=args.include_metadata)
    pages = pdf_result["pages"]
    metadata = pdf_result.get("metadata", None)

    idx = build_index(
        doc_type="plan",
        source_name=args.pdf.split("/")[-1],
        pages=pages,
        target_words=args.chunk_size,
        overlap_words=args.overlap
    )
    if args.include_metadata and metadata:
        idx["metadata"] = metadata
    save_index(idx, args.out)
    print("Saved plan index:", args.out, "chunks:", len(idx["chunks"]))
    if args.include_metadata and metadata:
        print("Included PDF metadata:", metadata)

    # Audit log: plan_ingested
    actor = {
        "identity": getpass.getuser(),
        "role": "user",
        "host": socket.gethostname()
    }
    tenant = "default"
    objects = {"plan_id": args.out}
    audit.log_event(
        "plan_ingested",
        actor=actor,
        tenant=tenant,
        objects=objects,
        metadata={"pdf": args.pdf}
    )

    # Auto-check logic
    if args.auto_check:
        if not args.reg_index or not args.rules:
            print("Error: --reg-index and --rules are required for --auto-check")
            return
        from compliance_rag.storage.store import load_index
        from compliance_rag.checks.checker import check_plan_against_rules
        import uuid
        import time
        import os

        plan_index = load_index(args.out)
        reg_index = load_index(args.reg_index)
        import json
        with open(args.rules, "r", encoding="utf-8") as f:
            rules = json.load(f)
        run_id = str(uuid.uuid4())
        results_obj = check_plan_against_rules(
            plan_index=plan_index,
            reg_index=reg_index,
            rules=rules
        )
        results_obj["run_id"] = run_id
        results_obj["plan_id"] = args.out
        results_obj["timestamp"] = time.time()
        # Save results
        results_dir = os.path.join("data", "results")
        os.makedirs(results_dir, exist_ok=True)
        out_path = os.path.join(results_dir, f"{run_id}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results_obj, f, indent=2, ensure_ascii=False)
        print("Auto-check complete. Results saved to", out_path)
        # Audit log: check_executed
        rule_ids = [r.get("rule_id") for r in rules]
        version_keys = [r.get("rule_version_key") for r in rules]
        audit.log_event(
            "check_executed",
            actor=actor,
            tenant=tenant,
            objects={"plan_id": args.out, "run_id": run_id},
            metadata={
                "rule_ids": rule_ids,
                "rule_version_keys": version_keys,
                "results_summary": results_obj.get("summary", {})
            }
        )

if __name__ == "__main__":
    main()
