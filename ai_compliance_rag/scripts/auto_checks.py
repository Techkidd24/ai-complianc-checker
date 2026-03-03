"""
Forwarder script for backward compatibility.
Runs compliance_rag.cli.auto_checks.main().
"""
from compliance_rag.cli.auto_checks import main

if __name__ == "__main__":
    main()
