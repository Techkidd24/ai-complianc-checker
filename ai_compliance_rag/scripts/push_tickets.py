"""
Forwarder script for backward compatibility.
Runs compliance_rag.cli.push_tickets.main().
"""
from compliance_rag.cli.push_tickets import main

if __name__ == "__main__":
    main()
