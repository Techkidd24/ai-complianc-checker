"""
Forwarder script for backward compatibility.
Runs compliance_rag.cli.export_issues.main().
"""
from compliance_rag.cli.export_issues import main

if __name__ == "__main__":
    main()
