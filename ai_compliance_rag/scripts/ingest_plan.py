"""
Forwarder script for backward compatibility.
Runs compliance_rag.cli.ingest_plan.main().
"""
from compliance_rag.cli.ingest_plan import main

if __name__ == "__main__":
    main()
