#!/usr/bin/env bash
# Batched codebase inspection: prints directory map, failing test trace,
# and relevant symbol definitions in one shot.
set -euo pipefail

echo "=== DIRECTORY MAP ==="
find . -name '*.py' -not -path './.git/*' | sort

echo ""
echo "=== FAILING TEST TRACE ==="
python3 -m pytest tests/ -v --tb=long 2>&1 || true

echo ""
echo "=== KEY SYMBOL DEFINITIONS ==="
echo "--- pricing.py functions ---"
grep -n 'def ' inventory/pricing.py

echo ""
echo "--- apply_discount body ---"
sed -n '/^def apply_discount/,/^def \|^$/p' inventory/pricing.py

echo ""
echo "--- order.py subtotal ---"
grep -n -A5 'def subtotal\|subtotal' inventory/order.py

echo ""
echo "--- report.py order_revenue ---"
grep -n -A5 'def order_revenue' inventory/report.py
