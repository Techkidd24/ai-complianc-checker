"""
Forwarder script for backward compatibility.
Runs compliance_rag.cli.propose_rulecards.main().
"""
from compliance_rag.cli.propose_rulecards import main

if __name__ == "__main__":
    main()
