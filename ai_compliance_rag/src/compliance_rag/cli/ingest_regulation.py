import argparse
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / ".env", override=True)
from compliance_rag.ingest.pdf_extract import extract_pdf_pages
from compliance_rag.storage.store import build_index, save_index

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True, help="Path to PDF file")
    ap.add_argument("--out", required=True, help="Output index JSON file")
    ap.add_argument("--chunk-size", type=int, default=350, help="Target words per chunk (default: 350)")
    ap.add_argument("--overlap", type=int, default=60, help="Words of overlap between chunks (default: 60)")
    ap.add_argument("--include-metadata", action="store_true", help="Include PDF metadata in index")
    args = ap.parse_args()

    pdf_result = extract_pdf_pages(args.pdf, include_metadata=args.include_metadata)
    pages = pdf_result["pages"]
    metadata = pdf_result.get("metadata", None)

    idx = build_index(
        doc_type="regulation",
        source_name=args.pdf.split("/")[-1],
        pages=pages,
        target_words=args.chunk_size,
        overlap_words=args.overlap
    )
    if args.include_metadata and metadata:
        idx["metadata"] = metadata
    save_index(idx, args.out)
    print("Saved regulation index:", args.out, "chunks:", len(idx["chunks"]))
    if args.include_metadata and metadata:
        print("Included PDF metadata:", metadata)

    # Audit log: regulation_ingested
    import getpass
    import socket
    from compliance_rag.core import audit
    actor = {
        "identity": getpass.getuser(),
        "role": "user",
        "host": socket.gethostname()
    }
    tenant = "default"
    objects = {"regulation_id": args.out}
    audit.log_event(
        "regulation_ingested",
        actor=actor,
        tenant=tenant,
        objects=objects,
        metadata={"pdf": args.pdf}
    )

if __name__ == "__main__":
    main()
