"""
Forwarder script for backward compatibility.
Runs compliance_rag.cli.run_checks.main().
"""
from compliance_rag.cli.run_checks import main

if __name__ == "__main__":
    main()
