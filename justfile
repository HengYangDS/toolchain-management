# What this repository can prove about itself.
check: format test

format:
    prettier --check '**/*.md'

fix:
    prettier --write '**/*.md'

test:
    #!/usr/bin/env bash
    set -euo pipefail
    python3.14 -I -m unittest discover -s libexec -p 'test_*.py'
    python3.14 -I libexec/tools-manifest.py generate --check
