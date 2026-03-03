"""
Forwarder script for backward compatibility.
Runs compliance_rag.cli.create_issues_from_results.main().
"""
from compliance_rag.cli.create_issues_from_results import main

if __name__ == "__main__":
    main()
