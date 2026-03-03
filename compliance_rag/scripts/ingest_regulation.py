"""
Forwarder script for backward compatibility.
Runs compliance_rag.cli.ingest_regulation.main().
"""
from compliance_rag.scripts.ingest_regulation import main

if __name__ == "__main__":
    main()
