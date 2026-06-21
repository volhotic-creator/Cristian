#!/bin/bash
# CRISTIAN - Panel de publicación MercadoLibre
# Ejecutá este script para abrir el panel

echo ""
echo "██████████████████████████████████████████"
echo "  PANEL CRISTIAN — JUST PUBLISH IT"
echo "██████████████████████████████████████████"
echo ""
echo "▶ Arrancando servidor local..."
echo ""
echo "  → Abrí tu navegador en:"
echo "     http://localhost:8080"
echo ""
echo "  Para cerrar: presioná Ctrl+C"
echo ""

python3 -m http.server 8080
