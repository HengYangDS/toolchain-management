# What this repository can prove about itself.
check: format

format:
    prettier --check '**/*.md'

fix:
    prettier --write '**/*.md'
