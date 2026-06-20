#!/usr/bin/env python3
"""Convert CSV to enriched JSON for the dashboard."""
import csv
import json
import re

DESCRIPCION_BOMBA = """✅ Parte ORIGINAL OEM de fábrica
🔧 Código OEM: {oem}
📦 Marca: Legítimo - Original de Fábrica

BOMBA DE AGUA original para {modelo}.
Mismo componente que se instala en fábrica.
Calidad garantizada, ajuste perfecto, sin modificaciones.

✔ Material original
✔ Sellado de fábrica
✔ Sin desgaste previo"""

DESCRIPCION_PASTILLA = """✅ Parte ORIGINAL OEM de fábrica
🔧 Código OEM: {oem}
📦 Marca: Legítimo - Original de Fábrica

PASTILLAS DE FRENO originales para {modelo}.
Mismo componente que se instala en fábrica.
Frenado óptimo desde el primer uso, sin período de adaptación prolongado.

✔ Material original certificado
✔ Sellado de fábrica
✔ Sin desgaste previo"""

FICHA_BOMBA = """Tipo de producto: Bomba de Agua
Marca: Legítimo (Original OEM)
Código OEM: {oem}
Condición: Nuevo
Tipo: Original de Fábrica
Garantía: De fábrica"""

FICHA_PASTILLA = """Tipo de producto: Pastillas de Freno
Marca: Legítimo (Original OEM)
Código OEM: {oem}
Condición: Nuevo
Tipo: Original de Fábrica
Posición: {posicion}
Garantía: De fábrica"""

def get_posicion(desc):
    if "Delanteras" in desc:
        return "Delantera"
    if "Traseras" in desc:
        return "Trasera"
    return "Ver descripción"

def extract_modelo(titulo):
    # Remove prefix and suffix
    modelo = re.sub(r'^(Bomba De Agua|Pastillas De Freno (Delanteras|Traseras)?)\s*', '', titulo, flags=re.IGNORECASE)
    modelo = re.sub(r'\s*-\s*Cod\..*$', '', modelo)
    return modelo.strip()

products = []
with open('/root/.claude/uploads/c2279547-f2dd-5187-9f6e-f76fb0566a65/1e277731-Legitimo_Pastillas_Bombas_MercadoLibre.csv', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    for i, row in enumerate(reader):
        if not row['Categoria']:
            continue
        oem = row['Codigo OEM'].strip()
        titulo = row['Titulo sugerido ML'].strip()
        categoria = row['Categoria'].strip()
        modelo = extract_modelo(titulo)

        if categoria == 'Bomba de Agua':
            desc = DESCRIPCION_BOMBA.format(oem=oem, modelo=modelo)
            ficha = FICHA_BOMBA.format(oem=oem)
        else:
            posicion = get_posicion(titulo)
            desc = DESCRIPCION_PASTILLA.format(oem=oem, modelo=modelo)
            ficha = FICHA_PASTILLA.format(oem=oem, posicion=posicion)

        products.append({
            "id": i + 1,
            "categoria": categoria,
            "titulo": titulo,
            "oem": oem,
            "descripcion_corta": row['Descripcion'].strip(),
            "descripcion_ml": desc,
            "ficha_tecnica": ficha,
            "stock": int(row['Stock']),
            "titulo_largo": int(row['Largo (caracteres)']),
            "imagen_local": f"images/{oem.replace('/', '_')}.jpg",
            "publicado": False
        })

with open('/home/user/Cristian/data/productos.json', 'w', encoding='utf-8') as f:
    json.dump(products, f, ensure_ascii=False, indent=2)

print(f"✅ {len(products)} productos exportados a data/productos.json")
