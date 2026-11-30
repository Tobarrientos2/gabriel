#!/bin/bash
# Probar cerebro sin reloj
echo "=== PROBAR CEREBRO ==="
curl -s -X POST http://localhost:8000/ask -H 'Content-Type: application/json' -d '{"texto":"ey gabriel prende luz cocina"}' | python3 -m json.tool
echo ""
curl -s -X POST http://localhost:8000/ask -H 'Content-Type: application/json' -d '{"texto":"agenda reunion manana 10am"}' | python3 -m json.tool
