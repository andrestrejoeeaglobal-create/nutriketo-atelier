"""
Motor Universal de Auditoría Hard-Gate (V16.0 — Arquitectura Herami / Atelier T.I.L.O.®)
=========================================================================================
Valida determinísticamente cualquier plan semanal (`week_data`) inspeccionando directamente
los `ingredients[]`, `steps[]`, `title`, `note` y `technique` de las 63 recetas (21 servicios x 3 tiempos)
contra las 8 Reglas Duras Canónicas [R1]–[R8] y reconciliando matemáticamente el BOM Tridimensional.
"""

import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Tuple


def _strip_accents(text: str) -> str:
    if not text:
        return ""
    return "".join(
        c for c in unicodedata.normalize("NFD", str(text))
        if unicodedata.category(c) != "Mn"
    ).lower().strip()


# ---------------------------------------------------------------------------
# INVENTARIO CANÓNICO BASE (ALACENA Y GRANJA EL HERAMI)
# ---------------------------------------------------------------------------
DEFAULT_FARM_HARVEST: List[str] = [
    "Nopales",
    "Cilantro",
    "Limones",
    "Nuez pecana",
    "Acelgas",
    "Romero",
    "Agua purificada",
    "Jamaica",
    "Granadas",
]


DEFAULT_PANTRY_STOCK: Dict[str, Tuple[float, str]] = {
    "Huevo": (206.0, "piezas"),
    "Pollo entero": (1.0, "piezas"),
    "Pechuga de pollo": (0.0, "g"),
    "Pechuga de pavo": (1000.0, "g"),
    "Flat steak": (2200.0, "g"),
    "Carne molida": (1360.0, "g"),
    "Lomo de salmón": (1250.0, "g"),
    "Fajitas de mojarra": (2000.0, "g"),
    "Filete de atún": (0.0, "g"),
    "Atún en agua": (700.0, "g"),
    "Sardinas": (1700.0, "g"),
    "Queso cottage": (500.0, "g"),
    "Yogur griego": (5680.0, "g"),
    "Queso ricotta": (3840.0, "g"),
    "Queso manchego": (1000.0, "g"),
    "Queso Philadelphia": (720.0, "g"),
    "Queso de cabra": (0.0, "g"),
    "Queso mozzarella": (105.0, "g"),
    "Queso parmesano": (100.0, "g"),
    "Crema ácida": (960.0, "g"),
    "Mayonesa": (1000.0, "g"),
    "Leche de coco": (960.0, "ml"),
    "Mantequilla": (1370.0, "g"),
    "Aceite de coco": (2000.0, "g"),
    "Fresas": (0.0, "g"),
    "Zarzamora": (340.0, "g"),
    "Frambuesas": (340.0, "g"),
    "Champiñón": (0.0, "g"),
    "Lechuga": (3.0, "piezas"),
    "Jitomate": (7.0, "piezas"),
    "Morrón": (0.0, "piezas"),
    "Cebolla": (8.0, "piezas"),
    "Flor de calabaza": (0.0, "manojo"),
    "Calabaza": (0.0, "piezas"),
    "Espinacas": (0.0, "g"),
    "Espárragos": (907.0, "g"),
    "Germinado": (500.0, "g"),
    "Ejotes": (500.0, "g"),
    "Tomate": (400.0, "g"),
    "Aguacate": (1.0, "piezas"),
    "Semillas y nueces mixtas": (0.0, "g"),
    "Almendras fileteadas": (0.0, "g"),
    "Pistaches": (100.0, "g"),
    "Nuez de la India": (907.0, "g"),
    "Ajonjolí": (0.0, "g"),
    "Aceite de oliva": (400.0, "ml"),
    "Alcaparras": (200.0, "g"),
    "Aceitunas manzanilla": (175.0, "g"),
    "Sal de mar": (3000.0, "g"),
    "Sal con ajo": (100.0, "g"),
    "Cebolla en polvo": (50.0, "g"),
    "Orégano": (150.0, "g"),
    "Pimienta negra": (70.0, "g"),
    "Canela molida": (750.0, "g"),
    "Cúrcuma": (100.0, "g"),
    "Comino": (50.0, "g"),
    "Clavo de olor": (50.0, "g"),
    "Hojas de laurel": (20.0, "g"),
    "Hierbas finas": (25.0, "g"),
    "Tomillo": (20.0, "g"),
    "Manzanilla": (50.0, "g"),
    "Té chai": (70.0, "g"),
    "Flor de Jamaica molida en polvo": (200.0, "g"),
    "Botella de agua": (150.0, "botellas (355 ml)"),
    "Grenetina": (112.0, "g"),
    "MultiSinergix®": (300.0, "g"),
    "AminoSinergix®": (200.0, "g"),
    "Mostaza": (150.0, "g"),
    "Extracto de vainilla": (400.0, "ml"),
    "Microdyn": (200.0, "ml"),
    "Tajín": (200.0, "g"),
    "Bicarbonato de sodio": (227.0, "g"),
    "Achiote": (110.0, "g"),
    "Polvo para hornear": (100.0, "g"),
    "Salsa inglesa": (200.0, "ml"),
    "Salsa de soya": (250.0, "ml"),
    "Vinagre de vino tinto": (250.0, "ml"),
    "Rajas de jalapeño": (314.0, "g"),
    "Chile güero": (840.0, "g"),
}

# Insumos de cocina libre (0 costo mercado; se preparan internamente) o de compra neta planificada en Mercado
FREE_KITCHEN_STAPLES = {
    "agua purificada",
    "fondo claro de pollo",
    "fondo de res",
    "fondo oscuro de res",
    "caldo claro de pollo",
    "caldo de pollo",
    "caldo de res",
    "caldo concentrado y fondo de res casero",
    "caldo de huesos",
}

KNOWN_MARKET_PURCHASE_ITEMS = {
    "semillas de chia organicas",
    "semillas de chia",
    "semillas y nueces mixtas",
    "huevo",
    "pollo entero",
    "pechuga de pollo",
    "pechuga de pavo",
    "flat steak",
    "carne molida",
    "lomo de salmon",
    "fajitas de mojarra",
    "filete de atun",
    "atun en agua",
    "sardinas",
    "queso ricotta",
    "queso manchego",
    "queso cottage",
    "queso doble crema",
    "queso philadelphia",
    "queso parmesano",
    "queso mozzarella",
    "queso de cabra",
    "crema acida",
    "mayonesa",
    "ajonjoli",
    "yogur griego",
    "leche de coco",
    "leche de almendra",
    "fresas",
    "frambuesas",
    "zarzamora",
    "granadas",
    "granada",
    "aguacate",
    "cebolla",
    "jitomate",
    "tomate",
    "brocoli",
    "coliflor",
    "calabacitas",
    "calabaza",
    "esparragos",
    "espinacas",
    "ejotes",
    "germinado",
    "lechuga",
    "champinon",
    "morron",
    "pepino",
    "apio",
    "menta",
    "jengibre",
    "mantequilla",
    "aceite de oliva",
    "aceite de coco",
    "nuez de la india",
    "nuez pecana",
    "semillas y nueces mixtas",
    "nueces mixtas",
    "piernas de pollo",
    "muslos de pollo",
    "almendras fileteadas",
    "pistaches",
    "cacao nibs",
    "cacao 100% puro",
    "flor de tila y toronjil",
    "te matcha",
    "albahaca",
    "rooibos rojo",
    "anis estrella",
    "corazones de canamo",
    "linaza dorada molida",
    "mora azul",
    "cardamomo verde",
    "pulpa de maracuya sin azucar",
    "pulpa de maracuya",
    "hierbabuena",
    "flor de lavanda y pasiflora",
    "agua de azahar",
    "tahini de ajonjoli",
    "cedron e hinojo",
    "semilla de calabaza sin sal",
    "semilla de calabaza",
    "coco rallado sin azucar",
    "coco rallado",
    "premezcla navidena de manzana y especias",
    "premezcla navidena",
    "manzana deshidratada",
    "mezcla navidena molida",
    "te chai",
    "canela molida",
    "curcuma",
    "clavo de olor",
    "tomillo",
    "comino",
    "oregano",
    "hierbas finas",
    "hojas de laurel",
    "mostaza",
    "aceitunas manzanilla",
    "alcaparras",
    "extracto de vainilla",
    "sal de mar",
    "sal con ajo",
    "pimienta negra",
    "ajo",
    "manzanilla",
    "grenetina",
    "multisinergix",
    "aminosinergix",
    "33plus",
    "34plus",
}

S43_S44_HISTORICAL_PANTRY_STOCK: Dict[str, Tuple[float, str]] = dict(DEFAULT_PANTRY_STOCK)

# Actualizar DEFAULT_PANTRY_STOCK con los saldos reales post-S44 + Tickets Sam's Club (1566264040064745472) y Costco (4362)
DEFAULT_PANTRY_STOCK.update(
    {
        "Queso manchego": (1000.0, "g"),
        "Queso cottage": (3840.0, "g"),
        "Queso ricotta": (0.0, "g"),
        "Queso mozzarella": (105.0, "g"),
        "Queso parmesano": (100.0, "g"),
        "Yogur griego": (3000.0, "g"),
        "Leche de coco": (480.0, "ml"),
        "Cúrcuma": (100.0, "g"),
        "Pistaches": (100.0, "g"),
        "Mostaza": (120.0, "g"),
        "Hojas de laurel": (9.0, "g"),
        "Sardinas": (860.0, "g"),
        "Carne molida": (2315.0, "g"),
        "Flat steak": (1290.0, "g"),
        "Lomo de salmón": (980.0, "g"),
        "Huevo": (170.0, "piezas"),
        "Fresas": (907.0, "g"),
        "Frambuesas": (0.0, "g"),
    "Aceite de coco": (1700.0, "g"),
        "Coliflor": (500.0, "g"),
        "Brócoli": (1500.0, "g"),
        "Mantequilla": (500.0, "g"),
        "Germinado": (500.0, "g"),
        "Botella de agua": (150.0, "botellas (355 ml)"),
        "Pechuga de pollo": (1670.0, "g"),
        "Zarzamora": (510.0, "g"),
        "Nuez de la India": (1700.0, "g"),
        "Semillas y nueces mixtas": (1020.0, "g"),
        "Nueces mixtas": (1020.0, "g"),
        "Lechuga": (7.0, "piezas"),
        "Pechuga de pavo": (1400.0, "g"),
        "Fajitas de mojarra": (900.0, "g"),
        "Pollo entero": (1.0, "piezas"),
        "Queso doble crema": (1000.0, "g"),
        "Aguacate": (5.0, "piezas"),
        "Champiñón": (1000.0, "g"),
        "Ejotes": (500.0, "g"),
        "Calabacitas": (1400.0, "g"),
        "Jitomate": (8.0, "piezas"),
        "Tomate": (500.0, "g"),
        "Cebolla": (13.0, "piezas"),
        "Morrón": (8.0, "piezas"),
        "Ajo": (120.0, "g"),
        "Pimienta negra": (170.0, "g"),
    }
)

S45_HISTORICAL_PANTRY_STOCK: Dict[str, Tuple[float, str]] = dict(DEFAULT_PANTRY_STOCK)

# Actualizar DEFAULT_PANTRY_STOCK con Saldo Real Post-S45 + Ticket Sam's Club SM Santa Fe 09 Nov 2026 (Orden 1569462808300642304 — $5,127.48 MXN)
DEFAULT_PANTRY_STOCK.update(
    {
        "Flat steak": (2025.0, "g"),
        "Carne molida": (2875.0, "g"),
        "Lomo de salmón": (1780.0, "g"),
        "Fajitas de mojarra": (2720.0, "g"),
        "Pechuga de pavo": (1633.3, "g"),
        "Huevo": (224.0, "piezas"),
        "Pechuga de pollo": (313.3, "g"),
        "Pollo entero": (0.0, "piezas"),
        "Atún en agua": (40.0, "g"),
        "Sardinas": (0.0, "g"),
        "Queso manchego": (1130.0, "g"),
        "Queso cottage": (4840.0, "g"),
        "Yogur griego": (3640.0, "g"),
        "Mantequilla": (1208.0, "g"),
        "Queso Philadelphia": (260.0, "g"),
        "Queso doble crema": (140.0, "g"),
        "Queso mozzarella": (0.0, "g"),
        "Queso parmesano": (0.0, "g"),
        "Queso ricotta": (0.0, "g"),
        "Crema ácida": (920.0, "g"),
        "Leche de coco": (0.0, "ml"),
        "Nuez de la India": (2062.0, "g"),
        "Semillas y nueces mixtas": (1108.0, "g"),
        "Nueces mixtas": (1108.0, "g"),
        "Fresas": (1821.0, "g"),
        "Frambuesas": (340.0, "g"),
        "Zarzamora": (170.0, "g"),
        "Espinacas": (454.0, "g"),
        "Champiñón": (866.7, "g"),
        "Lechuga": (4.0, "piezas"),
        "Germinado": (640.0, "g"),
        "Botella de agua": (270.0, "botellas (355 ml)"),
        "Calabacitas": (93.3, "g"),
        "Ejotes": (80.0, "g"),
        "Jitomate": (0.0, "piezas"),
        "Tomate": (200.0, "g"),
        "Cebolla": (1.0, "piezas"),
        "Morrón": (0.0, "piezas"),
        "Aguacate": (0.0, "piezas"),
        "Brócoli": (0.0, "g"),
        "Coliflor": (0.0, "g"),
        "Pepino": (0.0, "g"),
        "Aceite de coco": (1328.0, "g"),
        "Aceite de oliva": (118.0, "ml"),
        "Almendras fileteadas": (100.0, "g"),
        "Pistaches": (0.0, "g"),
        "Aceitunas manzanilla": (5.0, "g"),
        "Alcaparras": (44.0, "g"),
        "Achiote": (92.0, "g"),
        "Ajo": (7.0, "g"),
        "Canela molida": (725.0, "g"),
        "Clavo de olor": (48.0, "g"),
        "Comino": (47.0, "g"),
        "Cúrcuma": (82.0, "g"),
        "Extracto de vainilla": (376.0, "ml"),
        "Grenetina": (32.0, "g"),
        "Hierbas finas": (13.0, "g"),
        "Hojas de laurel": (0.0, "g"),
        "Manzanilla": (12.0, "g"),
        "Mostaza": (0.0, "g"),
        "Orégano": (98.0, "g"),
        "Pimienta negra": (124.0, "g"),
        "Sal con ajo": (52.0, "g"),
        "Sal de mar": (2810.0, "g"),
        "Té chai": (38.0, "g"),
        "Tomillo": (8.0, "g"),
        "MultiSinergix®": (0.0, "g"),
        "AminoSinergix®": (0.0, "g"),
        "33Plus®": (0.0, "g"),
        "34Plus®": (0.0, "g"),
    }
)

S46_HISTORICAL_PANTRY_STOCK: Dict[str, Tuple[float, str]] = dict(DEFAULT_PANTRY_STOCK)

# Actualizar DEFAULT_PANTRY_STOCK con el Inventario Físico Actualizado por el usuario (14 Nov 2026 — Chrome LevelDB seq=279021)
# Nota Física S47: "Pollo entero": (6.0, "piezas") corresponde a 6 piezas anatómicas sueltas YA COCIDAS (2 muslos, 2 piernas y 2 alas)
# destinadas a UN SOLO SERVICIO de la Semana 47; "Fondo claro de pollo" = 0 ml disponibles de arranque.
DEFAULT_PANTRY_STOCK.update(
    {
        "Fajitas de mojarra": (2720.0, "g"),
        "Pechuga de pavo": (700.0, "g"),
        "Atún en agua": (560.0, "g"),
        "Carne molida": (300.0, "g"),
        "Sardinas": (260.0, "g"),
        "Huevo": (180.0, "piezas"),
        "Pollo entero": (6.0, "piezas"),
        "Flat steak": (0.0, "g"),
        "Lomo de salmón": (0.0, "g"),
        "Pechuga de pollo": (0.0, "g"),
        "Filete de atún": (0.0, "g"),
        "Yogur griego": (2000.0, "g"),
        "Queso manchego": (1000.0, "g"),
        "Mantequilla": (720.0, "g"),
        "Leche de coco": (500.0, "ml"),
        "Queso Philadelphia": (360.0, "g"),
        "Queso de cabra": (200.0, "g"),
        "Queso doble crema": (0.0, "g"),
        "Queso parmesano": (100.0, "g"),
        "Queso cottage": (0.0, "g"),
        "Crema ácida": (0.0, "g"),
        "Queso mozzarella": (0.0, "g"),
        "Queso ricotta": (0.0, "g"),
        "Aceite de coco": (1000.0, "g"),
        "Nuez de la India": (1000.0, "g"),
        "Semillas y nueces mixtas": (600.0, "g"),
        "Nueces mixtas": (600.0, "g"),
        "Mayonesa": (200.0, "g"),
        "Almendras fileteadas": (100.0, "g"),
        "Pistaches": (50.0, "g"),
        "Aceite de oliva": (0.0, "ml"),
        "Ajonjolí": (0.0, "g"),
        "Frambuesas": (220.0, "g"),
        "Fresas": (200.0, "g"),
        "Zarzamora": (0.0, "g"),
        "Apio": (500.0, "g"),
        "Espinacas": (260.0, "g"),
        "Germinado": (100.0, "g"),
        "Jitomate": (1.0, "piezas"),
        "Calabacitas": (0.0, "g"),
        "Cebolla": (0.0, "piezas"),
        "Champiñón": (0.0, "g"),
        "Ejotes": (0.0, "g"),
        "Lechuga": (0.0, "piezas"),
        "Tomate": (0.0, "g"),
        "Morrón": (0.0, "piezas"),
        "Aguacate": (0.0, "piezas"),
        "Brócoli": (0.0, "g"),
        "Coliflor": (0.0, "g"),
        "Pepino": (0.0, "g"),
        "Espárragos": (0.0, "g"),
        "Flor de calabaza": (0.0, "manojo"),
        "Sal de mar": (1000.0, "g"),
        "Ajo": (100.0, "g"),
        "Aceitunas manzanilla": (0.0, "g"),
        "Botella de agua": (140.0, "piezas"),
        "Chile güero": (0.0, "g"),
        "Premezcla navideña de manzana y especias": (250.0, "g"),
        "33Plus®": (0.0, "g"),
        "34Plus®": (0.0, "g"),
    }
)
DEFAULT_PANTRY_STOCK.pop("Rajas de jalapeño", None)
DEFAULT_PANTRY_STOCK.pop("Tajín", None)
DEFAULT_PANTRY_STOCK.pop("Salsa inglesa", None)
DEFAULT_PANTRY_STOCK.pop("MultiSinergix®", None)
DEFAULT_PANTRY_STOCK.pop("AminoSinergix®", None)

S47_HISTORICAL_PANTRY_STOCK: Dict[str, Tuple[float, str]] = dict(DEFAULT_PANTRY_STOCK)

# Actualizar DEFAULT_PANTRY_STOCK con la Orden de Alta Consolidada del Jueves 19 Nov 2026
# (Sam's Club Querétaro + Bodega Aurrera Tasquillo + Mercado Local sobre saldo vivo Chrome LevelDB seq=286761).
# Nota Crítica de Semántica: "Pollo entero": (1.0, "piezas") restaura el estándar de 1 ave cruda completa (~1,800 g),
# habilitando nuevamente la elaboración casera de "Fondo claro de pollo" a $0.00 MXN (FREE_KITCHEN_STAPLES).
DEFAULT_PANTRY_STOCK.update(
    {
        "Flat steak": (1930.0, "g"),
        "Lomo de salmón": (1470.0, "g"),
        "Huevo": (210.0, "piezas"),
        "Pechuga de pavo": (1400.0, "g"),
        "Atún en agua": (1400.0, "g"),
        "Pollo entero": (1.0, "piezas"),
        "Fajitas de mojarra": (2000.0, "g"),
        "Sardinas": (1600.0, "g"),
        "Carne molida": (400.0, "g"),
        "Pechuga de pollo": (0.0, "g"),
        "Filete de atún": (0.0, "g"),
        "Queso cottage": (5760.0, "g"),
        "Queso mozzarella": (2260.0, "g"),
        "Yogur griego": (2300.0, "g"),
        "Queso Philadelphia": (900.0, "g"),
        "Crema ácida": (900.0, "g"),
        "Mantequilla": (450.0, "g"),
        "Leche de coco": (500.0, "ml"),
        "Queso manchego": (400.0, "g"),
        "Queso parmesano": (100.0, "g"),
        "Queso de cabra": (0.0, "g"),
        "Queso ricotta": (0.0, "g"),
        "Queso doble crema": (0.0, "g"),
        "Fresas": (1814.0, "g"),
        "Zarzamora": (510.0, "g"),
        "Frambuesas": (0.0, "g"),
        "Champiñón": (700.0, "g"),
        "Germinado": (500.0, "g"),
        "Lechuga": (4.0, "piezas"),
        "Tomate": (1000.0, "g"),
        "Ejotes": (500.0, "g"),
        "Jitomate": (13.0, "piezas"),
        "Morrón": (9.0, "piezas"),
        "Calabacitas": (1200.0, "g"),
        "Cebolla": (9.0, "piezas"),
        "Aguacate": (6.0, "piezas"),
        "Pepino": (1200.0, "g"),
        "Brócoli": (1000.0, "g"),
        "Coliflor": (600.0, "g"),
        "Apio": (200.0, "g"),
        "Albahaca fresca": (100.0, "g"),
        "Manzanilla": (112.0, "g"),
        "Espinacas": (0.0, "g"),
        "Espárragos": (0.0, "g"),
        "Flor de calabaza": (0.0, "manojo"),
        "Mayonesa": (1100.0, "g"),
        "Grenetina": (168.0, "g"),
        "Coco rallado": (300.0, "g"),
        "Premezcla navideña de manzana y especias": (250.0, "g"),
        "Ajonjolí": (200.0, "g"),
        "Anís estrella": (50.0, "g"),
        "Botella de agua": (160.0, "piezas"),
        "Nuez de la India": (1000.0, "g"),
        "Aceite de coco": (800.0, "g"),
        "Semillas y nueces mixtas": (400.0, "g"),
        "Nueces mixtas": (400.0, "g"),
        "Almendras fileteadas": (100.0, "g"),
        "Pistaches": (50.0, "g"),
        "Aceite de oliva": (0.0, "ml"),
        "Sal de mar": (1000.0, "g"),
        "Canela molida": (725.0, "g"),
        "Extracto de vainilla": (376.0, "ml"),
        "Salsa de soya": (250.0, "ml"),
        "Vinagre de vino tinto": (250.0, "ml"),
        "Bicarbonato de sodio": (227.0, "g"),
        "Flor de Jamaica molida en polvo": (200.0, "g"),
        "Microdyn": (200.0, "ml"),
        "Aceitunas manzanilla": (175.0, "g"),
        "Ajo": (150.0, "g"),
        "Pimienta negra": (124.0, "g"),
        "Alcaparras": (110.0, "g"),
        "Polvo para hornear": (100.0, "g"),
        "Orégano": (98.0, "g"),
        "Cúrcuma": (82.0, "g"),
        "Achiote": (75.0, "g"),
        "Sal con ajo": (52.0, "g"),
        "Cebolla en polvo": (50.0, "g"),
        "Clavo de olor": (48.0, "g"),
        "Comino": (47.0, "g"),
        "Té chai": (38.0, "g"),
        "Hierbas finas": (13.0, "g"),
        "Tomillo": (8.0, "g"),
        "Chile güero": (0.0, "g"),
        "Hojas de laurel": (0.0, "g"),
        "Mostaza": (0.0, "g"),
        "33Plus®": (100.0, "g"),
        "34Plus®": (100.0, "g"),
    }
)
DEFAULT_PANTRY_STOCK.pop("Chile serrano", None)

S48_CONSOLIDATED_NOV19_PANTRY_STOCK: Dict[str, Tuple[float, str]] = dict(DEFAULT_PANTRY_STOCK)

LIVE_PANTRY_SSOT_PATH: Path = Path(__file__).resolve().parents[2] / "pantry_live_state.json"


def _resolve_active_ssot_path(override_path: Optional[Path] = None) -> Path:
    if override_path is not None:
        return Path(override_path)
    try:
        from app.config import settings
        vault_path = settings.get_pantry_ssot_path()
        if vault_path.exists() or os.getenv("ATELIER_VAULT_DIR", "").strip():
            return vault_path
    except Exception:
        pass
    return LIVE_PANTRY_SSOT_PATH


def load_live_pantry_ssot(skip_chrome_sync: bool = False, target_path: Optional[Path] = None) -> Dict[str, Any]:
    """
    Lee `pantry_live_state.json` desde la Bóveda activa (`C:\\TILO\\Vaults\\Atelier\\` o raíz local)
    como Fuente Única de Verdad (SSOT) y sincroniza `DEFAULT_PANTRY_STOCK` y `DEFAULT_FARM_HARVEST`.
    """
    from app.config import settings
    if not skip_chrome_sync and settings.CHROME_LOCAL_SYNC_ENABLED:
        try:
            from app.services.pantry_ssot_sync import sync_pantry_ssot_from_chrome

            sync_pantry_ssot_from_chrome(force=False)
        except Exception:
            pass

    active_ssot_path = _resolve_active_ssot_path(target_path)
    if not active_ssot_path.exists() and LIVE_PANTRY_SSOT_PATH.exists():
        active_ssot_path = LIVE_PANTRY_SSOT_PATH
    if not active_ssot_path.exists():
        return {
            "auditor_pantry": dict(DEFAULT_PANTRY_STOCK),
            "farm_harvest": list(DEFAULT_FARM_HARVEST),
            "raw_state": {},
        }
    try:
        raw_state = json.loads(active_ssot_path.read_text(encoding="utf-8"))
        quarantine_keys = set((raw_state.get("quarantineItems") or {}).keys()) | {"Chile serrano", "Rajas de jalapeño", "Tajín", "Chile chipotle"}
        deleted_keys = set(raw_state.get("deletedPantryItems") or [])
        aud_map: Dict[str, Tuple[float, str]] = {}
        if isinstance(raw_state.get("auditorPantryStock"), dict) and len(raw_state["auditorPantryStock"]) > 0:
            for k, val in raw_state["auditorPantryStock"].items():
                if k in quarantine_keys or k in deleted_keys:
                    continue
                if isinstance(val, (list, tuple)) and len(val) >= 2:
                    aud_map[k] = (float(val[0]), str(val[1]))
        elif isinstance(raw_state.get("pantryStock"), dict):
            aud_map = dict(DEFAULT_PANTRY_STOCK)
            units_map = raw_state.get("pantryCardUnits") or {}
            for k, qty_val in raw_state["pantryStock"].items():
                if k in ("Fondo claro de pollo", "Fondo de res", "Caldo de pollo", "Caldo de res", "Agua mineral"):
                    continue
                c_name = "Brócoli" if k == "Brocoli" else k
                if c_name in quarantine_keys:
                    aud_map.pop(c_name, None)
                    continue
                u_str = str(units_map.get(k) or aud_map.get(c_name, (0.0, "g"))[1])
                try:
                    q_num = float(qty_val)
                except Exception:
                    q_num = 0.0
                if c_name == "Sardinas" and "lata" in u_str.lower():
                    q_num = q_num * 425.0
                    u_str = "g"
                elif c_name == "Pepino":
                    if "pieza" in u_str.lower() and q_num > 0:
                        q_num = q_num * 300.0
                    u_str = "g"
                elif c_name in ("Coliflor", "Brócoli", "Calabacitas", "Apio", "Aceite de coco", "Albahaca fresca", "Coco rallado", "Anís estrella"):
                    u_str = "g"
                elif c_name == "Botella de agua":
                    u_str = "piezas"
                elif c_name == "Champiñón" and q_num < 1.0:
                    q_num = 0.0
                    u_str = "g"
                aud_map[c_name] = (q_num, u_str)
        for qk in quarantine_keys:
            aud_map.pop(qk, None)
        harvest_list = raw_state.get("selectedHarvest")
        if isinstance(harvest_list, list) and len(harvest_list) > 0:
            DEFAULT_FARM_HARVEST.clear()
            DEFAULT_FARM_HARVEST.extend(str(h) for h in harvest_list)
        DEFAULT_PANTRY_STOCK.clear()
        DEFAULT_PANTRY_STOCK.update(aud_map)
        return {
            "auditor_pantry": aud_map,
            "farm_harvest": list(DEFAULT_FARM_HARVEST),
            "meal_diners_state": raw_state.get("mealDinersState") or {},
            "raw_state": raw_state,
        }
    except Exception:
        return {
            "auditor_pantry": dict(DEFAULT_PANTRY_STOCK),
            "farm_harvest": list(DEFAULT_FARM_HARVEST),
            "meal_diners_state": {},
            "raw_state": {},
        }


def save_live_pantry_ssot(payload: Dict[str, Any], target_path: Optional[Path] = None) -> Dict[str, Any]:
    """
    Persiste en disco `pantry_live_state.json` en la Bóveda activa a partir del payload enviado por la UI
    y actualiza en memoria `DEFAULT_PANTRY_STOCK` y `DEFAULT_FARM_HARVEST`.
    """
    from datetime import datetime

    active_ssot_path = _resolve_active_ssot_path(target_path)
    existing: Dict[str, Any] = {}
    if active_ssot_path.exists():
        try:
            existing = json.loads(active_ssot_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
    elif LIVE_PANTRY_SSOT_PATH.exists():
        try:
            existing = json.loads(LIVE_PANTRY_SSOT_PATH.read_text(encoding="utf-8"))
        except Exception:
            existing = {}

    if (
        existing.get("v69_egm_button_cert_rev27")
        and not payload.get("v69_egm_button_cert_rev27")
        and not payload.get("auto_rescue")
        and "auditor_pantry" not in payload
    ):
        return load_live_pantry_ssot(skip_chrome_sync=True, target_path=active_ssot_path)

    merged = dict(existing)
    for key in (
        "activeWeek",
        "activeDiners",
        "selectedHarvest",
        "customFarmItems",
        "deletedFarmItems",
        "deletedPantryItems",
        "pantryStock",
        "pantryCardUnits",
        "pantryStockInventory",
        "dispatchedMeals",
        "checkedInMeals",
        "deductedMealIds",
        "mealDinersState",
        "checkedRows",
        "customGeneratedWeeks",
        "customDishesState",
        "mealFeedbackLedger",
    ):
        if key in payload and payload[key] is not None:
            merged[key] = payload[key]

    import time as _t_save
    merged["ssot_version"] = "v69_egm_s48_certified"
    merged["v68_consolidated_19nov2026_sync"] = True
    merged["v69_ponche_navideno_33plus_sync"] = True
    merged["v69_ponche_navideno_double_tasting_sync"] = True
    merged["v69_egm_button_cert_rev27"] = True
    merged["v70_live_ssot_shield_rev32"] = True
    merged["updated_at"] = datetime.now().isoformat()
    merged["api_saved_epoch"] = _t_save.time()
    merged["extracted_from"] = "Live UI API Sync (/api/pantry/save-ssot)"

    # Reconstruir auditorPantryStock limpio desde cero a partir de pantryStock (sin arrastrar fantasmas eliminados)
    ps = merged.get("pantryStock") or {}
    pcu = merged.get("pantryCardUnits") or {}
    deleted_names = set(merged.get("deletedPantryItems") or [])
    quarantine_names = set((merged.get("quarantineItems") or {}).keys()) | {"Chile serrano", "Rajas de jalapeño", "Tajín", "Chile chipotle"}
    prev_aud_units: Dict[str, str] = {
        k: str(v[1]) for k, v in (merged.get("auditorPantryStock") or {}).items()
        if isinstance(v, (list, tuple)) and len(v) >= 2
    }
    aud_stock: Dict[str, List[Any]] = {}
    for k, val in ps.items():
        if k in ("Fondo claro de pollo", "Fondo de res", "Caldo de pollo", "Caldo de res", "Agua mineral"):
            continue
        c_name = "Brócoli" if k == "Brocoli" else k
        if c_name in quarantine_names or c_name in deleted_names:
            continue
        u = str(pcu.get(k) or prev_aud_units.get(c_name, "g"))
        try:
            q = float(val)
        except Exception:
            q = 0.0
        if c_name == "Sardinas" and "lata" in u.lower():
            aud_stock[c_name] = [q * 425.0, "g"]
        elif c_name == "Pepino":
            if "pieza" in u.lower() and q > 0:
                q = q * 300.0
            aud_stock[c_name] = [q, "g"]
            pcu["Pepino"] = "g"
        elif c_name == "Coliflor" and u == "kg" and q == 500.0:
            aud_stock[c_name] = [500.0, "g"]
        elif c_name in ("Coliflor", "Brócoli", "Calabacitas", "Apio", "Aceite de coco", "Albahaca fresca", "Coco rallado", "Anís estrella", "Manzana deshidratada"):
            aud_stock[c_name] = [q, "g"]
            pcu[c_name] = "g"
        elif c_name == "Botella de agua":
            aud_stock[c_name] = [q, "piezas"]
            pcu["Botella de agua"] = "piezas"
        elif c_name == "Champiñón" and q < 1.0:
            aud_stock[c_name] = [0.0, "g"]
        else:
            aud_stock[c_name] = [q, u]
    merged["pantryCardUnits"] = pcu
    merged["auditorPantryStock"] = aud_stock

    active_ssot_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_ssot = active_ssot_path.with_suffix(active_ssot_path.suffix + ".tmp")
    tmp_ssot.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(str(tmp_ssot), str(active_ssot_path))
    return load_live_pantry_ssot(skip_chrome_sync=True, target_path=active_ssot_path)



FORBIDDEN_INGREDIENT_TOKENS = [
    "cerdo", "puerco", "tocino", "tocino de cerdo", "jamon de cerdo", "manteca", "manteca de cerdo", "chorizo", "chicharron",
    "azucar", "miel", "jarabe", "sacarosa", "maltitol", "eritritol", "estevia", "stevia", "maltodextrina",
    "higo", "durazno", "platano", "mango", "super malla biologica tropical",
    "frijol", "arroz", "maiz", "trigo", "harina de trigo", "pan integral", "gluten", "avena", "quinoa", "papa", "lenteja", "garbanzo", "granola",
    "chilaquiles", "chilaquil", "jitomate cherry", "tomate cherry", "cherry",
    "chile", "chipotle", "chile serrano", "jalapeno", "habanero", "cayena", "tajin", "picante", "paprika picante",
    "cafe", "cafe colombiano", "espresso", " descafeinado",
    "concentrado de caldo", "caldo de pollo en polvo",
    "salsa inglesa", "jugo maggi", "vinagre balsamico", "salsa bbq", "salsa catsup", "miguelito", "chamoy", "tang",
]

DOMINANT_AROMATIC_TOKENS: Dict[str, Tuple[str, ...]] = {
    "limones": ("limon", "limones"),
    "oregano": ("oregano",),
    "cilantro": ("cilantro",),
    "romero": ("romero",),
    "tomillo": ("tomillo",),
    "albahaca": ("albahaca",),
    "achiote": ("achiote",),
    "curcuma": ("curcuma",),
    "comino": ("comino",),
}

STRICT_DAIRY_AND_BUTTER_TOKENS: Tuple[str, ...] = (
    "queso", "ricotta", "cottage", "mozzarella", "manchego", "parmesano",
    "cabra", "philadelphia", "crema acida", "doble crema", "yogur",
    "mantequilla", "ghee",
)

HOT_COOKING_OLIVE_OIL_REGEX = re.compile(
    r"\b(sofreir|saltear|dorar|sellar|freir|hervir|ebullicion|rehogar|brasear|guisar|calentar|hornear|asar|cocinar)\b"
)

NIGHT_STIMULANT_TOKENS: Tuple[str, ...] = (
    "cacao", "chocolate", "teobromina", "te chai", "te verde", "te negro",
    "te matcha", "matcha", "cafe", "cafeina", "guarana", "teina",
)

WEEKDAY_NAMES_REGEX = re.compile(
    r"\b(lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# V17.0 — MATRIZ DE LAS 7 ESCUELAS CULINARIAS CANÓNICAS (HEPTÁGONO T.I.L.O.®)
# ---------------------------------------------------------------------------
SEVEN_CULINARY_SCHOOLS: Dict[str, Dict[str, Any]] = {
    "escuela_1_nizu_mexicano_autor": {
        "school_index": 1,
        "name": "🇲🇽 Escuela 1: Antojo y Desayuno Mexicano de Autor",
        "inspiration": "Nizú",
        "keto_vehicles": [
            "Penca de nopal asado al comal",
            "Costra dorada de queso manchego al comal",
            "Láminas tiernas de calabacita o pechuga para enchiladas sin maíz",
        ],
        "breakfast": [
            "huevo_peyis_tres_quesos",
            "huevo_nopal_macaria",
            "huevo_divorciados_nopal",
            "huevo_omelette_ericka_salmon",
        ],
        "starters": [
            "entrada_consome_nopal_cilantro",
            "entrada_ensalada_mexicana_pepino",
        ],
        "lunch_dinner": [
            "pavo_enchiladas_espuma_aguacate",
            "pollo_enchiladas_suizas_keto",
            "dobladitas_ines_champinon",
        ],
    },
    "escuela_2_ihop_brunch_grill": {
        "school_index": 2,
        "name": "🇺🇸 Escuela 2: Brunch & Grill Americano Clásico",
        "inspiration": "IHOP",
        "keto_vehicles": [
            "Crepa 100% de huevo sin harina",
            "Zoodles de calabacita a la mantequilla",
            "Skillet de hierro fundido y hojas de lechuga orejona",
        ],
        "breakfast": [
            "huevo_crepa_florentina_holandesa",
            "huevo_southwest_scramble",
            "huevo_crepa_ricotta_limon",
        ],
        "starters": [
            "entrada_ensalada_house_ranch_keto",
            "entrada_consome_americano_apio",
        ],
        "lunch_dinner": [
            "res_philly_cheese_steak_skillet",
            "res_garlic_burger_parrilla",
            "pavo_alfredo_mushroom_zoodles",
        ],
    },
    "escuela_3_teapaneco_sureste": {
        "school_index": 3,
        "name": "🌴 Escuela 3: Alta Cocina del Sureste Yucateco-Tabasqueño",
        "inspiration": "El Teapaneco",
        "keto_vehicles": [
            "Costra crujiente de queso manchego",
            "Penca de nopal asado",
            "Empanizado cetogénico de nuez pecana y nuez de la india",
        ],
        "breakfast": [
            "huevo_motulenos_costra_queso",
            "huevo_tortilla_embarazada_keto",
        ],
        "starters": [
            "entrada_sopa_lima_yucateca",
        ],
        "lunch_dinner": [
            "res_queso_relleno_yucateco",
            "res_sabanita_gratinada_nopal",
            "pollo_milanesa_costra_nuez",
        ],
    },
    "escuela_4_asador_castellano": {
        "school_index": 4,
        "name": "🇪🇸 Escuela 4: Asador Español y Tapas de Cazuela",
        "inspiration": "Asador Castellano",
        "keto_vehicles": [
            "Pimientos morrones enteros asados y rellenos",
            "Láminas de calabacita confitada en aceite de oliva",
            "Cazuela de hierro al ajillo y pimentón",
        ],
        "breakfast": [
            "huevo_revuelto_castellano_esparragos",
            "huevo_tortilla_espanola_calabacita",
        ],
        "starters": [
            "entrada_sopa_cebolla_castellana",
        ],
        "lunch_dinner": [
            "atun_pimientos_rellenos_gratinados",
            "pescado_tronco_asador_esparragos",
            "pescado_a_la_murciana_cazuela",
            "res_puntas_al_albanil_champinon",
        ],
    },
    "escuela_5_alda_bistro_europeo": {
        "school_index": 5,
        "name": "🇫🇷 Escuela 5: Bistró Europeo de Focaccias Keto y Ensaladas",
        "inspiration": "Alda Café",
        "keto_vehicles": [
            "Focaccia horneada de coliflor, queso manchego y queso ricotta",
            "Espejo de queso philadelphia y alcaparras",
            "Bouquet de hojas verdes con aderezo de ajonjolí y jengibre",
        ],
        "breakfast": [
            "focaccia_keto_tres_quesos_esparragos",
        ],
        "starters": [
            "entrada_veloute_bistro_coliflor",
            "entrada_ensalada_bistro_europea",
        ],
        "lunch_dinner": [
            "salmon_estilo_alda_philadelphia_alcaparras",
            "focaccia_keto_hongos_gratinados",
            "res_roast_beef_cebolla_caramelizada",
            "pavo_ensalada_asiatica_alda",
        ],
    },
    "escuela_6_pacifico_oriente": {
        "school_index": 6,
        "name": "🌊 Escuela 6: Pacífico & Oriente (Costa Mexicana, Teppanyaki & Curry Dorado)",
        "inspiration": "Contramar & Teppanyaki",
        "keto_vehicles": [
            "Arroz de coliflor salteado al wok",
            "Barquitas de lechuga fresca para lettuce wraps",
            "Plancha teppanyaki con germinado y aceite de ajonjolí",
        ],
        "breakfast": [
            "huevo_omurice_keto_coliflor",
        ],
        "starters": [
            "entrada_caldo_oriental_jengibre_germinado",
            "entrada_pepino_sunomono_ajonjoli",
        ],
        "lunch_dinner": [
            "salmon_curry_dorado_coco_curcuma",
            "res_teppanyaki_plancha_germinado",
            "mojarra_bicolor_estilo_contramar",
            "res_lettuce_wraps_orientales",
        ],
    },
    "escuela_7_mare_nostrum": {
        "school_index": 7,
        "name": "🇮🇹 Escuela 7: Mare Nostrum (Alta Trattoria Italiana & Islas Griegas)",
        "inspiration": "Trattoria Italiana & Taverna Griega",
        "keto_vehicles": [
            "Láminas de calabacita asada en capas tipo lasaña/moussaka",
            "Salsa tzatziki de yogur griego, pepino y eneldo",
            "Caldo acqua pazza de jitomate, aceitunas y alcaparras",
        ],
        "breakfast": [
            "huevo_uova_in_purgatorio",
            "huevo_strapatsada_griega",
        ],
        "starters": [
            "entrada_stracciatella_trattoria_espinaca",
            "entrada_ensalada_mare_nostrum_aceitunas",
        ],
        "lunch_dinner": [
            "res_moussaka_griega_horno",
            "res_lasana_bolognesa_calabacita",
            "pavo_shawarma_griego_tzatziki",
            "mojarra_all_acqua_pazza",
        ],
    },
}

# Banco Canónico de 4 Ciclos (Actualizado V17.0 con el Heptágono Culinario de 7 Escuelas + Retrocompatibilidad S41-S44)
CYCLE_ARCHETYPE_BANK: Dict[str, Dict[str, List[str]]] = {
    "A": {  # Semanas 45, 49, 53, 57... (Heptágono Rotación A — 1 Escuela por Día)
        "breakfast": [
            "huevo_peyis_tres_quesos",
            "huevo_crepa_florentina_holandesa",
            "huevo_motulenos_costra_queso",
            "huevo_revuelto_castellano_esparragos",
            "focaccia_keto_tres_quesos_esparragos",
            "huevo_omurice_keto_coliflor",
            "huevo_uova_in_purgatorio",
        ],
        "lunch_dinner": [
            "pavo_enchiladas_espuma_aguacate",
            "dobladitas_ines_champinon",
            "res_philly_cheese_steak_skillet",
            "pavo_alfredo_mushroom_zoodles",
            "res_queso_relleno_yucateco",
            "pollo_milanesa_costra_nuez",
            "atun_pimientos_rellenos_gratinados",
            "pescado_tronco_asador_esparragos",
            "salmon_estilo_alda_philadelphia_alcaparras",
            "focaccia_keto_hongos_gratinados",
            "salmon_curry_dorado_coco_curcuma",
            "mojarra_bicolor_estilo_contramar",
            "res_moussaka_griega_horno",
            "pavo_shawarma_griego_tzatziki",
        ],
    },
    "B": {  # Semanas 46, 50, 54, 58... (Heptágono Rotación B — 1 Escuela por Día)
        "breakfast": [
            "huevo_nopal_macaria",
            "huevo_southwest_scramble",
            "huevo_tortilla_embarazada_keto",
            "huevo_tortilla_espanola_calabacita",
            "huevo_omelette_ericka_salmon",
            "huevo_crepa_ricotta_limon",
            "huevo_strapatsada_griega",
        ],
        "lunch_dinner": [
            "pollo_enchiladas_suizas_keto",
            "res_garlic_burger_parrilla",
            "res_sabanita_gratinada_nopal",
            "pescado_a_la_murciana_cazuela",
            "res_puntas_al_albanil_champinon",
            "res_roast_beef_cebolla_caramelizada",
            "pavo_ensalada_asiatica_alda",
            "res_teppanyaki_plancha_germinado",
            "res_lettuce_wraps_orientales",
            "res_lasana_bolognesa_calabacita",
            "mojarra_all_acqua_pazza",
            "salmon_glaseado_limon",
            "atun_ensalada_nicoise",
            "cottage_tazon_proteico",
        ],
    },
    "C": {  # Semanas 43, 47, 51, 55, 59...
        "breakfast": [
            "huevo_divorciados_nopal",
            "frittata",
            "tamagoyaki",
            "anillo",
            "cilbir",
            "estrellados",
            "cazuela",
            "omelette",
        ],
        "lunch_dinner": [
            "fajitas",
            "albondigas",
            "hamburguesa",
            "carpaccio",
            "timbal",
            "salpicon",
            "barquitas",
            "piezas_pollo_horno",
            "papillote",
            "rollitos",
            "medallones",
            "juliana_wok",
            "corte_parrilla",
            "portobello_relleno",
            "salmon_costra",
            "lomos_horno",
        ],
    },
    "D": {  # Semanas 44, 48, 52, 56, 60...
        "breakfast": [
            "huevo_shakshuka_verde",
            "huevo_benedictino_holandesa",
            "huevo_souffle_gratinado",
            "huevo_al_plato_philadelphia_ricotta",
            "huevo_nube_montado",
            "huevo_roulade_ricotta",
            "huevo_crepa_rellena_acelgas",
        ],
        "lunch_dinner": [
            "salmon_glaseado_mostaza_sarten",
            "pavo_medallones_mantequilla_ajo",
            "res_tagliata_romero",
            "mojarra_veracruzana_sarten",
            "res_kofta_tzatziki",
            "champinon_fondue_manchego_ricotta",
            "sardina_pipian_nuez_india",
            "mojarra_meuniere_limon",
            "res_pastel_horno_manchego",
            "atun_croquetas_ricotta_sarten",
            "salmon_veloute_ricotta_romero",
            "pollo_cacciatora_cazadora",
            "res_involtini_braseado",
            "quenelles_ricotta_cottage_espejo_yogur",
        ],
    },
}

# Diccionario de raíces de arquetipos culinarios [R3] y [R10]
ARCHETYPE_PATTERNS: List[Tuple[str, List[str]]] = [
    # --- V17.0 Arquetipos del Heptágono Culinario (7 Escuelas de Restaurante) ---
    # Escuela 1: Nizú (Mexicano de Autor)
    ("huevo_peyis_tres_quesos", ["huevos peyis", "salsa fundente de 3 quesos", "salsa de 3 quesos"]),
    ("huevo_nopal_macaria", ["nopal macaria", "macaria asado al comal"]),
    ("huevo_divorciados_nopal", ["huevos divorciados sobre pencas", "huevos divorciados"]),
    ("huevo_omelette_ericka_salmon", ["omelette ericka", "ericka relleno de lajas de salmon"]),
    ("pavo_enchiladas_espuma_aguacate", ["enchiladas espuma", "rollos estilo enchiladas espuma"]),
    ("pollo_enchiladas_suizas_keto", ["rollos suizos", "enchiladas suizas keto"]),
    ("dobladitas_ines_champinon", ["dobladitas keto en costra", "dobladitas ines"]),
    # Escuela 2: IHOP (Brunch & Grill Americano)
    ("huevo_crepa_florentina_holandesa", ["crepas florentinas", "crepa florentina"]),
    ("huevo_southwest_scramble", ["southwest scramble", "scramble de huevos"]),
    ("huevo_crepa_ricotta_limon", ["crepas batidas de queso ricotta", "crepa de queso ricotta y limon"]),
    ("res_philly_cheese_steak_skillet", ["philly cheese steak", "cheese steak keto"]),
    ("res_garlic_burger_parrilla", ["garlic butter steakhouse burger", "steakhouse burger"]),
    ("pavo_alfredo_mushroom_zoodles", ["creamy mushroom alfredo", "zoodles alfredo"]),
    # Escuela 3: El Teapaneco (Sureste Yucateco-Tabasqueño)
    ("huevo_motulenos_costra_queso", ["huevos motulenos keto", "huevos motulenos"]),
    ("huevo_tortilla_embarazada_keto", ["tortilla embarazada tabasquena", "tortilla embarazada"]),
    ("entrada_sopa_lima_yucateca", ["sopa de lima yucateca"]),
    ("res_queso_relleno_yucateco", ["queso relleno yucateco", "cazuela de queso relleno"]),
    ("res_sabanita_gratinada_nopal", ["sabanita de flat steak", "sabanita de res"]),
    ("pollo_milanesa_costra_nuez", ["milanesa de pechuga en costra", "milanesa en costra crujiente de nuez"]),
    # Escuela 4: Asador Castellano (Asador Español y Tapas)
    ("huevo_revuelto_castellano_esparragos", ["revuelto castellano de huevos", "revuelto castellano"]),
    ("huevo_tortilla_espanola_calabacita", ["tortilla espanola cetogenica", "tortilla espanola de calabacita"]),
    ("entrada_sopa_cebolla_castellana", ["sopa castellana de cebolla", "sopa de cebolla castellana"]),
    ("atun_pimientos_rellenos_gratinados", ["pimientos morrones asados rellenos de atun", "pimientos rellenos de atun"]),
    ("pescado_tronco_asador_esparragos", ["pescado al tronco estilo asador", "al tronco estilo asador"]),
    ("pescado_a_la_murciana_cazuela", ["a la murciana en cazuela", "pescado a la murciana"]),
    ("res_puntas_al_albanil_champinon", ["puntas de flat steak al albanil", "puntas al albanil"]),
    # Escuela 5: Alda Café (Bistró Europeo)
    ("salmon_estilo_alda_philadelphia_alcaparras", ["lomo de salmon estilo alda", "salmon estilo alda"]),
    ("focaccia_keto_tres_quesos_esparragos", ["focaccia keto horneada de coliflor", "focaccia keto de 3 quesos"]),
    ("focaccia_keto_hongos_gratinados", ["focaccia keto de pollo entero", "focaccia keto de champinones", "focaccia horneada de coliflor y hongos"]),
    ("res_roast_beef_cebolla_caramelizada", ["roast beef de flat steak", "roast beef con cebolla caramelizada"]),
    ("pavo_ensalada_asiatica_alda", ["ensalada asiatica tibia estilo alda", "ensalada asiatica alda"]),
    # Escuela 6: Pacífico & Oriente
    ("huevo_omurice_keto_coliflor", ["omurice keto japones", "omurice keto"]),
    ("salmon_curry_dorado_coco_curcuma", ["salmon en curry dorado", "curry dorado tailandes"]),
    ("res_teppanyaki_plancha_germinado", ["teppanyaki de flat steak", "teppanyaki a la plancha"]),
    ("mojarra_bicolor_estilo_contramar", ["mojarra bicolor a las brasas estilo contramar", "bicolor estilo contramar"]),
    ("res_lettuce_wraps_orientales", ["lettuce wraps orientales", "lettuce wraps de carne molida"]),
    # Escuela 7: Mare Nostrum (Trattoria Italiana & Islas Griegas)
    ("huevo_uova_in_purgatorio", ["uova in purgatorio", "huevos en el purgatorio"]),
    ("huevo_strapatsada_griega", ["strapatsada de las islas griegas", "strapatsada griega"]),
    ("res_moussaka_griega_horno", ["moussaka griega al horno", "moussaka griega"]),
    ("res_lasana_bolognesa_calabacita", ["lasana cetogenica en capas", "lasana bolognesa de calabacita"]),
    ("pavo_shawarma_griego_tzatziki", ["shawarma griego de pechuga", "shawarma griego"]),
    ("mojarra_all_acqua_pazza", ["all'acqua pazza", "acqua pazza"]),
    # --- Arquetipos Específicos Ciclo D (Semana 44, 48, 52, 56, 60+) ---
    ("huevo_shakshuka_verde", ["shakshuka verde"]),
    ("huevo_benedictino_holandesa", ["estilo benedictino", "benedictino sobre nopal", "benedictinos sobre"]),
    ("huevo_souffle_gratinado", ["souffle dorado de huevos", "souffle de huevos", "souffle de huevo"]),
    ("huevo_nido_esparragos", ["nidos de huevo", "nido de huevo"]),
    ("huevo_al_plato_philadelphia_ricotta", ["huevos al plato", "oeufs sur le plat"]),
    ("huevo_nube_montado", ["huevos nube al horno", "huevos en nube", "a la orsini"]),
    ("huevo_roulade_ricotta", ["roulade de huevo", "roulade relleno de huevo"]),
    ("huevo_mollet_aguacate", ["huevos mollet", "huevo mollet"]),
    ("huevo_crepa_rellena_acelgas", ["crepas sin harina de huevo", "crepa gruesa de huevo", "crepas finas de huevo"]),
    ("salmon_glaseado_mostaza_sarten", ["lomo de salmon glaseado a la mostaza", "salmon glaseado a la mostaza"]),
    ("salmon_horno_limon_romero", ["lomo de salmon al horno con mantequilla"]),
    ("pavo_medallones_mantequilla_ajo", ["medallones de pechuga de pavo dorados", "medallones de pechuga de pavo"]),
    ("res_tagliata_romero", ["tagliata de flat steak", "tagliata de top sirloin"]),
    ("flat_steak_chimichurri_cilantro", ["medallones de flat steak al sarten con chimichurri"]),
    ("mojarra_veracruzana_sarten", ["a la veracruzana cetogenica", "mojarra salteadas a la veracruzana", "fajitas de mojarra a la veracruzana"]),
    ("res_kofta_tzatziki", ["koftas arabes", "koftas de carne molida"]),
    ("res_picadillo_seco_aceitunas", ["picadillo seco gourmet", "picadillo seco"]),
    ("champinon_fondue_manchego_ricotta", ["en fondue cremoso de queso manchego", "cazuela de champinones salteados al ajillo", "cazuela de champinones al sarten"]),
    ("sardina_pipian_nuez_india", ["enpipianados cetogenicos en salsa espesa de nuez de la india", "sardina enpipianados", "lomos de sardina al sarten en salsa cremosa"]),
    ("mojarra_meuniere_limon", ["mojarra blanca a la meuniere", "a la meuniere"]),
    ("res_pastel_horno_manchego", ["pastel de carne", "pastel horno de carne molida"]),
    ("atun_croquetas_ricotta_sarten", ["croquetas doradas de lomo de atun", "croquetas doradas de atun"]),
    ("salmon_veloute_ricotta_romero", ["salmon al horno en salsa cremosa de queso ricotta", "salsa cremosa de queso ricotta"]),
    ("pollo_cacciatora_cazadora", ["braseadas a la cazadora", "pollo entero de alacena braseado a la cazadora"]),
    ("res_involtini_braseado", ["rollos involtini de flat steak", "involtini de flat steak"]),
    ("quenelles_ricotta_cottage_espejo_yogur", ["quenelles templadas de queso ricotta", "espejo de yogur griego"]),
    # --- Arquetipos Ciclo C (Semana 43, 47, 51, 55, 59+) y Base ---
    ("fajitas", ["fajita", "fajitas"]),
    ("tamagoyaki", ["tamagoyaki", "rollo tamagoyaki"]),
    ("omelette", ["omelette"]),
    ("frittata", ["frittata"]),
    ("cazuela", ["cazuela", "cocotte", "shakshuka"]),
    ("anillo", ["en anillo", "anillo de"]),
    ("cilbir", ["cilbir", "çılbır", "turcos pochados"]),
    ("estrellados", ["estrellado", "estrellados", "sunny"]),
    ("albondigas", ["albondiga", "albondigas"]),
    ("hamburguesa", ["hamburguesa", "hamburguesas"]),
    ("carpaccio", ["carpaccio"]),
    ("timbal", ["timbal"]),
    ("salpicon", ["salpicon"]),
    ("barquitas", ["barquita", "barquitas", "barcas"]),
    ("piezas_pollo_horno", ["piezas de pollo entero", "suprema", "supremas"]),
    ("papillote", ["papillote"]),
    ("rollitos", ["rollito", "rollitos", "roulade"]),
    ("medallones", ["medallon", "medallones", "tataki"]),
    ("juliana_wok", ["juliana", "wok"]),
    ("corte_parrilla", ["corte de", "a la parrilla"]),
    ("portobello_relleno", ["portobello al horno", "champinones portobello al horno"]),
    ("salmon_costra", ["lomo de salmon", "costra de pistaches"]),
    ("lomos_horno", ["lomos de sardina del pacifico al horno", "sardina del pacifico al horno"]),
]

# Vegetales secundarios/base monitoreados para [R4] (intra-servicio e intra-día)
VEGETABLE_FAMILIES: Dict[str, List[str]] = {
    "flor_de_calabaza": ["flor de calabaza"],
    "esparragos": ["esparrago", "esparragos"],
    "brocoli": ["brocoli"],
    "coliflor": ["coliflor"],
    "ejotes": ["ejote", "ejotes"],
    "calabacitas": ["calabacita", "calabacitas", "zucchini", "zoodles"],
    "chayote": ["chayote", "chayotes"],
    "nopales": ["nopal", "nopales"],
    "acelgas": ["acelga", "acelgas"],
    "espinacas": ["espinaca", "espinacas"],
    "arugula": ["arugula"],
    "morron": ["morron", "pimiento"],
    "lechuga": ["lechuga"],
    "champinon": ["champinon", "portobello"],
    "pepino": ["pepino", "pepinos"],
}

FRUIT_FAMILIES: Dict[str, List[str]] = {
    "fresas": ["fresa", "fresas"],
    "zarzamora": ["zarzamora", "zarzamoras"],
    "frambuesas": ["frambuesa", "frambuesas"],
    "arandanos": ["arandano", "arandanos"],
    "granada": ["granada", "arilos de granada"],
    "pitaya": ["pitaya", "pitahaya"],
}


def extract_dish_archetype(dish: Dict[str, Any]) -> str:
    explicit_arch = _strip_accents(dish.get("archetype") or "")
    if explicit_arch and ("heptagon_" in explicit_arch or "_s46" in explicit_arch or "_s47" in explicit_arch):
        return explicit_arch
    title_norm = _strip_accents(dish.get("title") or dish.get("name") or "")
    tech_norm = _strip_accents(dish.get("technique") or dish.get("cooking_technique") or "")
    for arch_key, patterns in ARCHETYPE_PATTERNS:
        for pat in patterns:
            if _strip_accents(pat) in title_norm:
                return arch_key
    return explicit_arch or tech_norm or title_norm[:24]


def extract_veg_and_fruit_families(dish: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    vegs = set()
    fruits = set()
    for ing in dish.get("ingredients", []):
        ing_norm = _strip_accents(ing.get("name", ""))
        for v_key, tokens in VEGETABLE_FAMILIES.items():
            if any(tok in ing_norm for tok in tokens):
                vegs.add(v_key)
        for f_key, tokens in FRUIT_FAMILIES.items():
            if any(tok in ing_norm for tok in tokens):
                fruits.add(f_key)
    return sorted(vegs), sorted(fruits)


def classify_main_protein(main_dish: Dict[str, Any]) -> Dict[str, Any]:
    """
    Inspecciona `main_dish['ingredients']` para determinar la proteína principal real,
    su familia biológica y si es circadiana (apta para cena).
    """
    ing_names = [
        _strip_accents(i.get("name", ""))
        for i in main_dish.get("ingredients", [])
        if not any(b in _strip_accents(i.get("name", "")) for b in ("fondo claro", "caldo concentrado", "caldo de"))
    ]
    joined = " | ".join(ing_names)

    if str(main_dish.get("archetype", "")) in (
        "dobladitas_ines_champinon",
        "focaccia_keto_hongos_gratinados",
        "heptagon_s46_champinon_cazuela_ajillo",
    ):
        return {"key": "champinon", "family": "fungica", "circadian_dinner_ok": True, "is_dense": False}
    if str(main_dish.get("archetype", "")) == "mojarra_bicolor_estilo_contramar" and "sardina" in joined:
        return {"key": "sardinas", "family": "pescado_azul", "circadian_dinner_ok": True, "is_dense": False}
    if "s47" in str(main_dish.get("archetype", "")) and "pollo entero" in joined:
        return {"key": "pollo_cocido", "family": "pollo", "circadian_dinner_ok": True, "is_dense": False}
    if "s47" in str(main_dish.get("archetype", "")) and "sardina" in joined:
        return {"key": "sardinas", "family": "pescado_azul", "circadian_dinner_ok": True, "is_dense": True}

    if "flat steak" in joined or (re.search(r"\bres\b", joined) and "molida" not in joined):
        return {"key": "flat_steak", "family": "res", "circadian_dinner_ok": False, "is_dense": True}
    if "carne molida" in joined:
        return {"key": "carne_molida", "family": "res", "circadian_dinner_ok": False, "is_dense": True}
    if "salmon" in joined:
        return {"key": "salmon", "family": "pescado_azul", "circadian_dinner_ok": False, "is_dense": True}
    if "sardina" in joined:
        return {"key": "sardinas", "family": "pescado_azul", "circadian_dinner_ok": False, "is_dense": True}
    if "pechuga de pollo" in joined or re.search(r"\bpollo\b", joined):
        return {"key": "pechuga_pollo", "family": "pollo", "circadian_dinner_ok": True, "is_dense": False}
    if re.search(r"\bpavo\b", joined):
        return {"key": "pavo", "family": "pavo", "circadian_dinner_ok": True, "is_dense": False}
    if "mojarra" in joined or "robalo" in joined or "huachinango" in joined or "pescado blanco" in joined:
        return {"key": "mojarra", "family": "pescado_blanco", "circadian_dinner_ok": True, "is_dense": False}
    if "atun en agua" in joined:
        return {"key": "atun_agua", "family": "atun", "circadian_dinner_ok": True, "is_dense": False}
    if "filete de atun" in joined or re.search(r"\batun\b", joined):
        return {"key": "filete_atun", "family": "atun", "circadian_dinner_ok": True, "is_dense": False}
    if "huevo" in joined and (
        "huevo" in _strip_accents(main_dish.get("archetype", ""))
        or any(
            k in _strip_accents(main_dish.get("title", ""))
            for k in ("huevo", "omelette", "galette", "frittata", "crepa", "tamagoyaki", "motulenos", "purgatorio")
        )
    ):
        return {"key": "huevo", "family": "huevo", "circadian_dinner_ok": True, "is_dense": False}
    if "champinon" in joined or "portobello" in joined:
        return {"key": "champinon", "family": "fungica", "circadian_dinner_ok": True, "is_dense": False}
    if "huevo" in joined:
        return {"key": "huevo", "family": "huevo", "circadian_dinner_ok": True, "is_dense": False}
    if "queso cottage" in joined:
        return {"key": "queso_cottage", "family": "lactea_ligera", "circadian_dinner_ok": True, "is_dense": False}

    return {"key": "otra", "family": "otra", "circadian_dinner_ok": True, "is_dense": False}


def is_main_dish_metabolically_dense(main_dish: Dict[str, Any]) -> bool:
    """
    Determina si un plato fuerte es DENSO según sus ingredientes reales:
    - Contiene carne de res (`flat steak`, `carne molida`), pescado azul (`salmón`, `sardinas`),
      o quesos/cremas densas (`queso manchego`, `queso de cabra`, `queso philadelphia`,
      `queso ricotta`, `crema ácida`, `aguacate`).
    """
    for ing in main_dish.get("ingredients", []):
        nm = _strip_accents(ing.get("name", ""))
        if re.search(r"\bres\b", nm) or any(
            k in nm
            for k in [
                "flat steak", "carne molida", "sirloin", "ribeye", "arrachera",
                "salmon", "sardina",
                "queso manchego", "queso de cabra", "queso philadelphia", "queso ricotta",
                "crema acida", "aguacate", "mayonesa"
            ]
        ):
            return True
    return False


def has_heavy_lipid_or_dairy_in_side_or_starter(dish: Dict[str, Any], include_butter: bool = False) -> List[str]:
    """
    Inspecciona `dish['ingredients']` en Entrada o Acompañamiento para detectar
    ingredientes prohibidos cuando el plato fuerte es DENSO ([R2]).
    """
    heavy_found = []
    tokens = [
        "queso", "crema acida", "yogur", "mayonesa", "aguacate",
        "tocino", "manteca"
    ]
    if include_butter:
        tokens.append("mantequilla")
    for ing in dish.get("ingredients", []):
        nm = _strip_accents(ing.get("name", ""))
        if any(k in nm for k in tokens):
            heavy_found.append(ing.get("name", nm))
    return heavy_found


def is_super_dense_beef_dish(main_dish: Dict[str, Any]) -> bool:
    """
    Detecta cortes densos de res a la parrilla o de carne molida con queso/crema/guacamole
    (ej. Corte de Flat Steak a la Parrilla con Mantequilla, Albóndigas en Salsa Cremosa,
    Hamburguesa con Queso Manchego y Guacamole).
    Para estos platos, la Entrada debe ser obligatoriamente Ensalada Verde Fresca (no consomé/crema)
    y ni Entrada ni Guarnición pueden llevar mantequilla ni lácteos ([R2] Regla 2.3).
    """
    title_norm = _strip_accents(main_dish.get("title", ""))
    ings_norm = [_strip_accents(i.get("name", "")) for i in main_dish.get("ingredients", [])]
    joined = " | ".join(ings_norm)
    if "carne molida" in joined or "corte de flat steak" in title_norm or "hamburguesa" in title_norm or "albondiga" in title_norm:
        return True
    return False



def validate_no_fruit_dairy_mix(dish: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """
    [R4.6] validateNoFruitDairyMix:
    Prohíbe mezclar cualquier fruta (fresas, zarzamoras, frambuesas, etc.) con lácteos
    (yogur griego, queso cottage, queso ricotta, crema, queso, leche) en el mismo plato.
    """
    _, fruits_found = extract_veg_and_fruit_families(dish)
    dairy_found: List[str] = []
    for ing in dish.get("ingredients", []):
        nm = _strip_accents(ing.get("name", ""))
        if any(k in nm for k in ["yogur", "cottage", "ricotta", "queso", "crema acida", "leche de vaca"]):
            dairy_found.append(ing.get("name", nm))
    return fruits_found, dairy_found


_JACCARD_CANON_ING_TOKENS: List[Tuple[str, List[str]]] = [
    ("calabacitas", ["calabacita", "zucchini", "zoodles"]),
    ("coliflor", ["coliflor"]),
    ("brocoli", ["brocoli"]),
    ("esparragos", ["esparrago"]),
    ("espinacas", ["espinaca"]),
    ("acelgas", ["acelga"]),
    ("nopales", ["nopal"]),
    ("ejotes", ["ejote"]),
    ("pepino", ["pepino"]),
    ("lechuga", ["lechuga"]),
    ("champinon", ["champinon", "portobello"]),
    ("morron", ["morron", "pimiento"]),
    ("chayote", ["chayote"]),
    ("arugula", ["arugula"]),
    ("apio", ["apio"]),
    ("rabano", ["rabano"]),
    ("jitomate", ["jitomate"]),
    ("tomate", ["tomate verde", "tomate"]),
    ("cebolla", ["cebolla", "cebollin", "puerro"]),
    ("aguacate", ["aguacate"]),
    ("queso_ricotta", ["ricotta"]),
    ("queso_manchego", ["manchego"]),
    ("queso_philadelphia", ["philadelphia"]),
    ("queso_cottage", ["cottage"]),
    ("queso_doble_crema", ["doble crema"]),
    ("queso_gouda", ["gouda"]),
    ("queso_panela", ["panela"]),
    ("queso_parmesano", ["parmesano"]),
    ("queso_mozzarella", ["mozzarella"]),
    ("queso_cabra", ["queso de cabra"]),
    ("yogur_griego", ["yogur", "yoghurt"]),
    ("crema_acida", ["crema acida"]),
    ("mayonesa", ["mayonesa"]),
    ("mantequilla", ["mantequilla"]),
    ("leche_coco", ["leche de coco"]),
    ("aceite_coco", ["aceite de coco"]),
    ("nuez_india", ["nuez de la india"]),
    ("nuez_pecana", ["nuez pecana", "nueces pecanas", "nuez de castilla"]),
    ("almendras", ["almendra"]),
    ("pistaches", ["pistache"]),
    ("ajonjoli", ["ajonjoli", "sesamo"]),
    ("aceitunas", ["aceituna"]),
    ("alcaparras", ["alcaparra"]),
    ("mostaza", ["mostaza"]),
    ("germinado", ["germinado"]),
    ("cilantro", ["cilantro"]),
    ("romero", ["romero"]),
    ("tomillo", ["tomillo"]),
    ("oregano", ["oregano"]),
    ("laurel", ["laurel"]),
    ("comino", ["comino"]),
    ("eneldo", ["eneldo"]),
    ("epazote", ["epazote"]),
    ("hierbas_finas", ["hierbas finas", "finas hierbas"]),
]


def compute_dish_structural_dna(dish: Dict[str, Any]) -> Tuple[str, str, str, str]:
    """
    [R10-DNA] Calcula la Huella Física Inmutable de 4 Dimensiones:
    `(proteina_base, metodo_termico, morfologia, familia_salsa_o_cama)`
    inspeccionando `ingredients[]`, `technique`, `title` y `steps[]` (sin confiar en `archetype_id`).
    """
    t = _strip_accents(dish.get("title") or dish.get("name") or "")
    tech = _strip_accents(dish.get("technique") or dish.get("cooking_technique") or "")
    steps_txt = " ".join(_strip_accents(s) for s in (dish.get("steps") or []))
    ings_txt = " ".join(_strip_accents(i.get("name") or "") for i in (dish.get("ingredients") or []))
    full = f"{t} {tech} {ings_txt} {steps_txt}"

    # --- 9 Reglas Físicas Canónicas Anti-Camuflaje ---
    # 1. Huevo + (Acelgas o Espinacas) + cocción al horno / cazuela / florentina (excluyendo crepas al sartén)
    if "huevo" in ings_txt and ("acelga" in ings_txt or "espinaca" in ings_txt) and "crepa" not in t and any(
        w in f"{t} {tech}" for w in ("horno", "hornead", "cazuela", "florentina", "cocotte")
    ):
        return ("huevo", "horno", "cama_hoja_verde", "cazuela_florentina")
    # 2. Salmón + costra (Nuez / Pistaches / Ajonjolí / Almendra adherida)
    if "salmon" in ings_txt and "costra" in f"{t} {tech} {steps_txt}":
        return ("salmon", "sellado_horno", "costra", "semilla_nuez")
    # 3. Atún + costra o medallón sellado / tataki (excluyendo pimientos morrones rellenos al horno)
    if "atun" in ings_txt and "pimiento" not in t and any(w in f"{t} {tech}" for w in ("costra", "medallon", "tataki")):
        return ("atun", "sellado", "costra_tataki", "semilla_nuez")
    # 4. Champiñón + relleno / portobello / gratinado al horno con queso
    if ("champinon" in ings_txt or "portobello" in f"{t} {ings_txt}") and (
        "portobello" in t or "relleno" in t or ("horno" in f"{t} {tech}" and ("ricotta" in ings_txt or "gratinad" in t or "queso" in ings_txt))
    ):
        return ("champinon", "horno", "relleno_gratinado", "queso")
    # 5. Corte de Res (Flat steak / Ribeye / Arrachera) + parrilla / brasas / bife + Mantequilla
    if any(k in ings_txt for k in ("flat steak", "ribeye", "arrachera", "sirloin")) and "molida" not in ings_txt:
        if any(w in f"{t} {tech}" for w in ("parrilla", "brasas", "bife", "corte")) and "mantequilla" in ings_txt and "involtini" not in t:
            return ("res_corte", "parrilla", "mantequilla_hierbas", "corte_bife")
    # 6. Sardinas + horno + Tomate/Jitomate
    if "sardina" in ings_txt and any(w in f"{t} {tech}" for w in ("horno", "hornead")) and ("tomate" in ings_txt or "jitomate" in ings_txt):
        return ("sardina", "horno", "tomate", "lomos_enteros")
    # 7. Queso cottage + Yogur griego + timbal / molde frío
    if "cottage" in ings_txt and "yogur" in ings_txt and ("timbal" in f"{t} {tech}" or "molde" in t):
        return ("lacteo_frio", "ensamblaje", "timbal", "cottage_yogur")
    # 8. Huevo + revuelto / baveuse al sartén (no omelette)
    if "huevo" in ings_txt and ("revuelto" in f"{t} {tech}" or ("baveuse" in f"{t} {tech}" and "omelette" not in t)):
        return ("huevo", "sarten", "revuelto", "cremoso_vegetal")
    # 9. Mojarra + grill/plancha/sartén + ajo + cilantro + limón (mojo)
    if "mojarra" in ings_txt and ("ajo" in full and "cilantro" in full) and any(
        w in f"{t} {tech}" for w in ("grill", "mojo", "plancha")
    ) and not any(w in full for w in ("veracruzana", "meuniere", "aceituna", "alcaparra")):
        return ("mojarra", "plancha", "ajo_cilantro_limon", "mojo")

    # --- Extracción General Determinista de 4 Dimensiones ---
    prot = classify_main_protein(dish)["key"]
    if prot == "otra":
        vegs, fruits = extract_veg_and_fruit_families(dish)
        if vegs:
            prot = f"veg_{vegs[0]}"
        elif fruits:
            prot = f"fruit_{fruits[0]}"
        elif "caldo" in full or "fondo" in full:
            prot = "caldo_base"

    # Dimensión 2: Método Térmico
    t_tech = f"{t} {tech}"
    if any(w in t_tech for w in ("pochad", "escalfad", "poach")):
        metodo = "pochado"
    elif any(w in t_tech for w in ("horno", "hornead", "rostizad", "gratinad", "bake", "roast", "souffle")):
        metodo = "horno"
    elif any(w in t_tech for w in ("vapor", "papillote", "steam")):
        metodo = "vapor_papillote"
    elif any(w in t_tech for w in ("brasead", "cazadora", "cacciatora", "braise", "involtini")):
        metodo = "braseado"
    elif any(w in t_tech for w in ("parrilla", "plancha", "grill", "brasas")):
        metodo = "parrilla_plancha"
    elif "wok" in t_tech:
        metodo = "wok"
    elif any(w in t_tech for w in ("crema", "veloute", "cappuccino", "gazpacho", "emulsified")):
        metodo = "licuado_emulsion"
    elif any(w in t_tech for w in ("consome", "caldo", "sopa", "potaje", "potage", "broth")):
        metodo = "caldo_hervido"
    elif any(w in t_tech for w in ("sarten", "comal", "saltead", "dorad", "meuniere", "sellad", "skillet", "sear", "pan")):
        metodo = "sarten"
    else:
        metodo = "frio_ensamblaje"

    # Dimensión 3: Morfología Culinaria
    morf = "estandar"
    for m_key, m_tokens in [
        # --- V17.0 Morfologías del Heptágono Culinario (7 Escuelas) ---
        ("peyis_tres_quesos", ["huevos peyis", "salsa fundente de 3 quesos"]),
        ("nopal_macaria", ["nopal macaria"]),
        ("divorciados_nopal", ["huevos divorciados"]),
        ("omelette_ericka", ["omelette ericka"]),
        ("enchiladas_espuma", ["enchiladas espuma"]),
        ("enchiladas_suizas", ["rollos suizos", "enchiladas suizas"]),
        ("dobladitas_ines", ["dobladitas keto", "dobladitas ines"]),
        ("crepa_florentina_holandesa", ["crepas florentinas", "crepa florentina"]),
        ("southwest_scramble", ["southwest scramble"]),
        ("crepa_ricotta_limon", ["crepas batidas de queso ricotta"]),
        ("philly_cheese_steak", ["philly cheese steak"]),
        ("garlic_burger", ["garlic butter steakhouse burger", "steakhouse burger"]),
        ("zoodles_alfredo", ["creamy mushroom alfredo", "zoodles alfredo"]),
        ("motulenos_costra", ["huevos motulenos"]),
        ("tortilla_embarazada", ["tortilla embarazada"]),
        ("sopa_lima_yucateca", ["sopa de lima yucateca"]),
        ("queso_relleno_yucateco", ["queso relleno yucateco"]),
        ("sabanita_gratinada", ["sabanita de flat steak", "sabanita de res"]),
        ("milanesa_costra_nuez", ["milanesa de pechuga en costra"]),
        ("revuelto_castellano", ["revuelto castellano"]),
        ("tortilla_espanola_calabacita", ["tortilla espanola cetogenica", "tortilla espanola de calabacita"]),
        ("sopa_cebolla_castellana", ["sopa castellana de cebolla", "sopa de cebolla castellana"]),
        ("pimientos_rellenos_atun", ["pimientos morrones asados rellenos de atun", "pimientos rellenos de atun"]),
        ("tronco_asador", ["al tronco estilo asador"]),
        ("a_la_murciana", ["a la murciana"]),
        ("puntas_al_albanil", ["puntas de flat steak al albanil", "puntas al albanil"]),
        ("salmon_estilo_alda", ["lomo de salmon estilo alda", "salmon estilo alda"]),
        ("focaccia_tres_quesos", ["focaccia keto horneada de coliflor", "focaccia keto de 3 quesos"]),
        ("focaccia_hongos", ["focaccia keto de pollo entero", "focaccia keto de champinones", "focaccia horneada de coliflor y hongos"]),
        ("roast_beef_caramelizado", ["roast beef de flat steak", "roast beef con cebolla caramelizada"]),
        ("ensalada_asiatica_alda", ["ensalada asiatica tibia estilo alda", "ensalada asiatica alda"]),
        ("omurice_keto", ["omurice keto"]),
        ("curry_dorado_coco", ["curry dorado tailandes", "salmon en curry dorado"]),
        ("teppanyaki_plancha", ["teppanyaki de flat steak", "teppanyaki a la plancha"]),
        ("bicolor_contramar", ["bicolor a las brasas estilo contramar", "bicolor estilo contramar"]),
        ("lettuce_wraps", ["lettuce wraps"]),
        ("uova_in_purgatorio", ["uova in purgatorio"]),
        ("strapatsada_griega", ["strapatsada"]),
        ("moussaka_griega", ["moussaka griega"]),
        ("lasana_calabacita", ["lasana cetogenica en capas", "lasana bolognesa de calabacita"]),
        ("shawarma_tzatziki", ["shawarma griego"]),
        ("acqua_pazza", ["acqua pazza"]),
        # --- Morfologías Ciclo C/D (S41-S44) ---
        ("shakshuka", ["shakshuka"]),
        ("benedictino", ["benedictin"]),
        ("flan_bano_maria", ["flan salado", "bano maria"]),
        ("clafoutis", ["clafoutis"]),
        ("souffle", ["souffle"]),
        ("oeufs_plat", ["al plato", "sur le plat"]),
        ("nube_orsini", ["nube", "orsini"]),
        ("roulade", ["roulade"]),
        ("crepa", ["crepa", "crepe"]),
        ("tamagoyaki", ["tamagoyaki"]),
        ("omelette", ["omelette"]),
        ("frittata", ["frittata"]),
        ("anillo", ["anillo"]),
        ("cilbir", ["cilbir"]),
        ("estrellados", ["estrellad"]),
        ("compota", ["compota"]),
        ("reduccion_fruta", ["reduccion templada"]),
        ("coulis", ["coulis"]),
        ("macerado_brunoise", ["macerado"]),
        ("glaseado", ["glasead", "glaze"]),
        ("tagliata", ["tagliata"]),
        ("veracruzana", ["veracruzana"]),
        ("kofta", ["kofta", "kefta"]),
        ("fondue_cazuela", ["fondue"]),
        ("terrina", ["terrina"]),
        ("pipian", ["enpipianad", "pipian"]),
        ("blanquette", ["blanquette"]),
        ("meuniere", ["meuniere"]),
        ("pastel_carne", ["pastel de carne", "meatloaf"]),
        ("croquetas", ["croqueta"]),
        ("veloute_horno", ["salsa cremosa de queso ricotta"]),
        ("cacciatora", ["cazadora", "cacciatora"]),
        ("involtini", ["involtini"]),
        ("quenelles", ["quenelle"]),
        ("albondigas", ["albondiga"]),
        ("hamburguesa", ["hamburguesa"]),
        ("barquitas", ["barquita", "tostada", "taco"]),
        ("salpicon", ["salpicon"]),
        ("tiradito", ["tiradito"]),
        ("cazuelita_salteada", ["cazuelita tibia"]),
        ("medallones_braseados", ["medallones de calabacita"]),
        ("mosaico_vapor", ["mosaico templado"]),
        ("cuscus", ["cuscus"]),
        ("duxelles", ["duxelles"]),
        ("milhojas", ["milhojas"]),
        ("puntas_braseadas", ["puntas de esparragos"]),
        ("juliana_wok", ["juliana"]),
        ("tartar_brunoise", ["tartar", "brunoise"]),
        ("carpaccio", ["carpaccio", "abanico"]),
        ("potaje_trozos", ["potaje", "floretes de coliflor enteros"]),
        ("crema_veloute", ["crema", "veloute", "cappuccino"]),
        ("consome_caldo", ["consome", "caldo", "sopa"]),
        ("ensalada_griega", ["ensalada griega"]),
        ("ensalada_mediterranea", ["ensalada mediterranea"]),
        ("ensalada_corazones_plancha", ["corazones de lechuga"]),
        ("ensalada", ["ensalada"]),
        ("bastones", ["bastones"]),
    ]:
        if any(tok in t_tech for tok in m_tokens):
            morf = m_key
            break

    explicit_arch = _strip_accents(dish.get("archetype") or "")
    if explicit_arch and ("heptagon_" in explicit_arch or "_s46" in explicit_arch or "_s47" in explicit_arch):
        morf = explicit_arch

    # Dimensión 4: Familia de Salsa o Cama
    cama_tokens = []
    for c_key, c_pats in _JACCARD_CANON_ING_TOKENS:
        if any(p in ings_txt for p in c_pats):
            cama_tokens.append(c_key)
    familia_cama = "+".join(sorted(cama_tokens)[:4]) if cama_tokens else "natural"
    return (prot, metodo, morf, familia_cama)


def compute_dish_jaccard_features(dish: Dict[str, Any]) -> Set[str]:
    """
    [R10-DNA] Extrae el conjunto de características físico-culinarias de un platillo:
    Ingredientes canónicos significativos (excluyendo comodines universales de aderezo/salmuera)
    + tokens del ADN estructural (`metodo_termico` y `morfologia`).
    """
    ings_txt = " | ".join(_strip_accents(i.get("name") or "") for i in (dish.get("ingredients") or []))
    features: Set[str] = set()
    for c_key, c_pats in _JACCARD_CANON_ING_TOKENS:
        if any(p in ings_txt for p in c_pats):
            features.add(f"ing:{c_key}")
    dna = compute_dish_structural_dna(dish)
    features.add(f"metodo:{dna[1]}")
    features.add(f"morfo:{dna[2]}")
    return features


def compute_dish_jaccard_similarity(dish_a: Dict[str, Any], dish_b: Dict[str, Any]) -> float:
    """
    Calcula el índice de similitud de Jaccard [0.0, 1.0] entre dos platillos.
    """
    fa = compute_dish_jaccard_features(dish_a)
    fb = compute_dish_jaccard_features(dish_b)
    if not fa or not fb:
        return 0.0
    union_len = len(fa | fb)
    if union_len == 0:
        return 0.0
    return len(fa & fb) / float(union_len)


NOMINAL_DISH_CONCEPT_PATTERNS: List[Tuple[str, Any]] = [
    ("philly_skillet", lambda t, full: "philly" in t),
    ("huevos_motulenos", lambda t, full: "motulen" in t),
    ("cazuela_murciana", lambda t, full: "murcian" in t),
    ("pimientos_rellenos_atun", lambda t, full: ("pimiento" in t or "morron" in t) and "rellen" in t and "atun" in full),
    ("ensalada_sunomono", lambda t, full: "sunomono" in t),
    ("teppanyaki_wok", lambda t, full: "teppanyaki" in t),
    ("uova_in_purgatorio", lambda t, full: "purgatorio" in t),
    ("zoodles_pavo", lambda t, full: "zoodles" in t and "pavo" in full),
    ("enchiladas", lambda t, full: "enchilada" in t),
    ("sopa_lima", lambda t, full: "sopa de lima" in t),
    ("sopa_castellana_cebolla", lambda t, full: "sopa castellana" in t and "cebolla" in t),
    ("huevos_peyis", lambda t, full: "huevos peyis" in t),
    ("strapatsada", lambda t, full: "strapatsada" in t),
    ("polpette", lambda t, full: "polpette" in t),
    ("tuna_melt", lambda t, full: "tuna melt" in t),
    ("tikin_xic", lambda t, full: "tikin xic" in t),
    ("grenobloise", lambda t, full: "grenobloise" in t),
    ("donostiarra", lambda t, full: "donostiarra" in t),
    ("brouillade", lambda t, full: "brouillade" in t),
    ("tamagoyaki", lambda t, full: "tamagoyaki" in t),
]

INTRA_WEEK_MORPHOLOGY_FAMILIES: List[Tuple[str, List[str]]] = [
    ("focaccia", ["focaccia"]),
    ("crepa", ["crepa", "crepe"]),
    ("tortilla_espanola", ["tortilla espanola", "tortilla abierta", "tortilla embarazada"]),
    ("omelette", ["omelette"]),
    ("frittata", ["frittata"]),
    ("moussaka", ["moussaka"]),
    ("shawarma", ["shawarma"]),
    ("dobladitas", ["dobladitas"]),
    ("milanesa", ["milanesa"]),
]


def extract_nominal_dish_concepts(dish: Dict[str, Any]) -> Set[str]:
    t = _strip_accents(dish.get("title") or dish.get("name") or "")
    tech = _strip_accents(dish.get("technique") or dish.get("cooking_technique") or "")
    ings = " ".join(_strip_accents(i.get("name") or "") for i in (dish.get("ingredients") or []))
    t_tech = f"{t} {tech}"
    full = f"{t_tech} {ings}"
    found: Set[str] = set()
    for concept_id, pred in NOMINAL_DISH_CONCEPT_PATTERNS:
        if pred(t_tech, full):
            found.add(concept_id)
    return found


def extract_intra_week_morphology_family(dish: Dict[str, Any]) -> Optional[str]:
    t = _strip_accents(dish.get("title") or dish.get("name") or "")
    tech = _strip_accents(dish.get("technique") or dish.get("cooking_technique") or "")
    t_tech = f"{t} {tech}"
    for fam_id, pats in INTRA_WEEK_MORPHOLOGY_FAMILIES:
        if any(p in t_tech for p in pats):
            return fam_id
    return None


HOLIDAY_CHRISTMAS_PUNCH_TECHNIQUE = "ruby_christmas_apple_punch_33plus_s47"
HOLIDAY_CHRISTMAS_PUNCH_TECHNIQUES = {
    "ruby_christmas_apple_punch_33plus_s47",
    "holiday_clarified_apple_clove_punch_33plus",
}


def is_holiday_christmas_punch_exempt(course: Optional[Dict[str, Any]], curr_wnum: int) -> bool:
    """
    Excepción única autorizada por el usuario (19–20 Nov 2026):
    El 'Ponche Navideño Rubí de Autor de Manzana Especiada y Flor de Jamaica (50°C) con 33Plus®'
    puede entregarse UNA VEZ POR SEMANA de aquí a Navidad (Semanas 47 a 52 inclusive: 15 Nov al 26 Dic 2026),
    omitiendo la regla inter-semanal de no repetición exclusivamente para esta receta, más la cata
    organoléptica autorizada Viernes 20 Nov (`R#48`) + Sábado 21 Nov (`R#57`) únicamente en Semana 47.
    - Expira automáticamente a partir de la Semana 53 (27 Dic 2026 en adelante).
    """
    if not course or not isinstance(course, dict):
        return False
    if not (47 <= int(curr_wnum) <= 52):
        return False
    tech = _strip_accents(course.get("technique") or course.get("cooking_technique") or "")
    if tech in HOLIDAY_CHRISTMAS_PUNCH_TECHNIQUES:
        return True
    title_n = _strip_accents(course.get("title") or course.get("name") or "")
    ings_n = " | ".join(_strip_accents(i.get("name") or "") for i in (course.get("ingredients") or []))
    return "ponche navideno" in title_n and ("premezcla navidena" in ings_n or "manzana deshidratada" in ings_n)


def compute_functional_prep_dna(course: Dict[str, Any]) -> Tuple[str, str, str]:
    """
    [R10-DNA] Calcula la huella física de 3 dimensiones de un Preparado Funcional
    (`Desayuno · Tiempo 3` con `33Plus®` o `Cena · Tiempo 3` con `34Plus®`):
    `(formato_vehiculo, ingrediente_base_principal, botanico_dominante)`.
    """
    t = _strip_accents(course.get("title") or course.get("name") or "")
    tech = _strip_accents(course.get("technique") or course.get("cooking_technique") or "")
    ings_txt = " | ".join(_strip_accents(i.get("name") or "") for i in (course.get("ingredients") or []))
    t_tech = f"{t} {tech}"
    full = f"{t_tech} {ings_txt}"

    # 1. Formato / Vehículo
    if "ponche cremoso invernal" in t_tech or "winter_coconut_apple_punch_34plus" in tech:
        fmt = "ponche_cremoso_invernal"
    elif "ponche navideno" in t_tech or any(pt in tech for pt in HOLIDAY_CHRISTMAS_PUNCH_TECHNIQUES):
        fmt = "ponche_navideno"
    elif any(w in t_tech for w in ("sorbete", "nice-cream", "nice cream")):
        fmt = "sorbete_nice_cream"
    elif "iced matcha" in t_tech or ("matcha" in full and "espuma" in t_tech):
        fmt = "iced_matcha_espuma"
    elif "cappuccino vegetal" in t_tech or "cappuccino" in t_tech:
        fmt = "cappuccino_vegetal"
    elif "tonic botanico" in t_tech or "tonico botanico" in t_tech:
        fmt = "tonic_botanico"
    elif "flan frio" in t_tech:
        fmt = "flan_frio_colageno"
    elif "tiramisu" in t_tech:
        fmt = "tiramisu_keto"
    elif "crema catalana" in t_tech:
        fmt = "crema_catalana_keto"
    elif "espuma fria" in t_tech:
        fmt = "espuma_fria_frutal"
    elif "emulsion de ajonjoli" in t_tech or "emulsion ajonjoli" in t_tech:
        fmt = "emulsion_ajonjoli"
    elif "nectar prensado" in t_tech:
        fmt = "nectar_prensado"
    elif "copa crocante" in t_tech:
        fmt = "copa_semillas_crocante"
    elif "veloute dulce" in t_tech:
        fmt = "veloute_dulce_nuez"
    elif "granita cristalina" in t_tech:
        fmt = "granita_cristalina"
    elif "bombones helados" in t_tech:
        fmt = "bombones_frios"
    elif any(w in t_tech for w in ("batido", "smoothie")):
        fmt = "batido_smoothie"
    elif any(w in t_tech for w in ("porridge", "no-oats")):
        fmt = "porridge_no_oats"
    elif "lassi" in t_tech:
        fmt = "lassi"
    elif "agua botanica" in t_tech:
        fmt = "agua_botanica_espumosa"
    elif "horchata" in t_tech:
        fmt = "horchata"
    elif "leche persa" in t_tech:
        fmt = "leche_persa"
    elif "halva" in t_tech or "crema helada" in t_tech:
        fmt = "crema_helada_halva"
    elif "atole" in t_tech:
        fmt = "atole"
    elif "cheesecake" in t_tech:
        fmt = "cheesecake_deconstruido"
    elif "trufa" in t_tech or "fat bomb" in t_tech:
        fmt = "trufas_fat_bombs"
    elif "panna cotta" in t_tech:
        fmt = "panna_cotta"
    elif "bavarois" in t_tech:
        fmt = "bavarois"
    elif "mousse" in t_tech:
        fmt = "mousse"
    elif "parfait" in t_tech:
        fmt = "parfait"
    elif "pudding" in t_tech:
        fmt = "pudding_chia"
    elif "natilla" in t_tech:
        fmt = "natilla"
    elif "granizado" in t_tech or "slushie" in t_tech:
        fmt = "granizado_slushie"
    elif "elixir verde" in t_tech or "prensado en frio" in t_tech:
        fmt = "elixir_verde"
    elif "leche dorada" in t_tech or "golden milk" in t_tech:
        fmt = "leche_dorada"
    elif "chai latte" in t_tech:
        fmt = "chai_latte"
    elif "crema" in t_tech:
        fmt = "crema_tibia"
    elif "gelatina" in t_tech or "grenetina" in ings_txt:
        fmt = "gelatina"
    elif any(w in t_tech for w in ("tisana", "infusion", "elixir")):
        fmt = "tisana_infusion"
    else:
        fmt = "funcional_estandar"

    # 2. Ingrediente Base Principal
    base = "agua_botanica"
    for b_key, b_pats in [
        ("leche_coco_invernal", ["winter_coconut_apple_punch", "ponche cremoso invernal"]),
        ("premezcla_manzana_especias", ["premezcla navidena", "manzana deshidratada"]),
        ("te_matcha", ["matcha"]),
        ("rooibos_rojo", ["rooibos"]),
        ("corazones_canamo_linaza", ["canamo", "linaza"]),
        ("pulpa_maracuya", ["maracuya"]),
        ("lavanda_pasiflora", ["lavanda"]),
        ("hojas_higo", ["hojas de higo", "hoja de higo"]),
        ("semilla_calabaza", ["semilla de calabaza", "pepita"]),
        ("tahini_ajonjoli", ["tahini"]),
        ("ajonjoli", ["ajonjoli"]),
        ("mora_azul", ["mora azul", "blueberry"]),
        ("aguacate", ["aguacate"]),
        ("pistaches", ["pistache"]),
        ("almendras_fileteadas", ["almendras fileteadas", "almendra fileteada"]),
        ("flor_tila_toronjil", ["tila", "toronjil"]),
        ("cacao", ["cacao"]),
        ("semillas_chia", ["chia"]),
        ("queso_cottage", ["cottage"]),
        ("queso_philadelphia", ["philadelphia"]),
        ("yogur_griego", ["yogur"]),
        ("nuez_india", ["nuez de la india"]),
        ("nuez_pecana", ["nuez pecana"]),
        ("semillas_mixtas", ["semillas y nueces mixtas", "nueces mixtas"]),
        ("coco_rallado", ["coco rallado"]),
        ("granada", ["granada"]),
        ("frambuesas", ["frambuesa"]),
        ("zarzamora", ["zarzamora"]),
        ("fresas", ["fresa"]),
        ("jamaica", ["jamaica"]),
        ("te_chai", ["chai"]),
        ("manzanilla", ["manzanilla"]),
        ("curcuma", ["curcuma"]),
        ("apio_pepino", ["apio", "pepino"]),
        ("limon", ["limon"]),
    ]:
        if any(p in full for p in b_pats):
            base = b_key
            break

    # 3. Botánico / Aromático Dominante
    bot = "neutro"
    for bot_key, bot_pats in [
        ("albahaca", ["albahaca"]),
        ("anis_estrella", ["anis estrella", "anis"]),
        ("cardamomo_verde", ["cardamomo"]),
        ("hierbabuena", ["hierbabuena"]),
        ("pasiflora", ["pasiflora"]),
        ("agua_azahar", ["azahar"]),
        ("cedron_hinojo", ["cedron", "hinojo"]),
        ("coco_rallado", ["coco rallado"]),
        ("leche_coco", ["leche de coco"]),
        ("leche_almendra", ["leche de almendra"]),
        ("menta", ["menta"]),
        ("jengibre", ["jengibre"]),
        ("tomillo", ["tomillo"]),
        ("romero", ["romero"]),
        ("clavo", ["clavo"]),
        ("oregano", ["oregano"]),
        ("hierbas_finas", ["hierbas finas"]),
        ("canela", ["canela"]),
        ("vainilla", ["vainilla"]),
        ("limon", ["limon"]),
    ]:
        if any(p in full for p in bot_pats) and bot_key != base:
            bot = bot_key
            break

    return (fmt, base, bot)


def compute_functional_prep_jaccard_features(course: Dict[str, Any]) -> Set[str]:
    """
    [R10-DNA] Extrae el conjunto de características culinarias y estructurales de un
    preparado funcional (excluyendo el vehículo universal `Agua purificada`, las fórmulas
    `33Plus®`/`34Plus®`/`MultiSinergix®`/`AminoSinergix®` y los micro-aromáticos universales
    `Extracto de vainilla`, `Limones` y `Pimienta negra` cuando ya existen ingredientes base propios).
    """
    dna = compute_functional_prep_dna(course)
    feats: Set[str] = {
        f"fmt:{dna[0]}",
        f"base:{dna[1]}",
        f"bot:{dna[2]}",
    }
    raw_ings = [
        _strip_accents(i.get("name") or "")
        for i in (course.get("ingredients") or [])
    ]
    ignored_universal = {
        "agua purificada",
        "33plus®",
        "34plus®",
        "33plus",
        "34plus",
        "multisinergix®",
        "aminosinergix®",
        "multisinergix",
        "aminosinergix",
        "extracto de vainilla",
        "pimienta negra",
    }
    primary_ings = [
        nm for nm in raw_ings
        if nm and nm not in ignored_universal and not any(u in nm for u in ("33plus", "34plus", "sinergix", "agua purificada"))
    ]
    non_citrus_ings = [nm for nm in primary_ings if nm not in ("limones", "limon", "canela molida")]
    for nm in (non_citrus_ings if len(non_citrus_ings) >= 1 else primary_ings):
        feats.add(f"ing:{nm}")
    return feats


def compute_functional_prep_jaccard_similarity(course_a: Dict[str, Any], course_b: Dict[str, Any]) -> float:
    """
    Calcula la similitud de Jaccard [0.0, 1.0] entre dos preparados funcionales (`Desayuno · side` o `Cena · side`).
    """
    fa = compute_functional_prep_jaccard_features(course_a)
    fb = compute_functional_prep_jaccard_features(course_b)
    if not fa or not fb:
        return 0.0
    union_len = len(fa | fb)
    if union_len == 0:
        return 0.0
    return len(fa & fb) / float(union_len)


def extract_structural_signature(dish: Dict[str, Any]) -> Optional[str]:
    """
    [R10] Wrapper de compatibilidad hacia atrás que retorna la firma si el platillo
    cae en cualquiera de las 9 huellas físicas canónicas de S41-S43 o cremas/caldos repetidos.
    """
    dna = compute_dish_structural_dna(dish)
    t = _strip_accents(dish.get("title") or "")
    ings = " ".join(_strip_accents(i.get("name") or "") for i in dish.get("ingredients", []))
    full = f"{t} {ings}"

    if dna[:3] == ("salmon", "sellado_horno", "costra"):
        return "sig_salmon_costra"
    if dna[:3] == ("champinon", "horno", "relleno_gratinado"):
        return "sig_portobello_relleno_horno"
    if dna[:3] == ("sardina", "horno", "tomate"):
        return "sig_sardina_horno"
    if dna[:3] == ("atun", "sellado", "costra_tataki"):
        return "sig_atun_costra_medallon"
    if dna[:3] == ("res_corte", "parrilla", "mantequilla_hierbas"):
        return "sig_res_parrilla_mantequilla"
    if dna[:3] == ("lacteo_frio", "ensamblaje", "timbal"):
        return "sig_timbal_cottage_yogur"
    if dna[:3] == ("huevo", "horno", "cama_hoja_verde"):
        return "sig_huevo_horno_hojas_verdes"
    if dna[:3] == ("huevo", "sarten", "revuelto"):
        return "sig_huevo_revuelto"
    if dna[:3] == ("mojarra", "plancha", "ajo_cilantro_limon"):
        return "sig_mojarra_ajo_cilantro"
    if "coliflor" in full and ("crema" in t.replace("doble crema", "").replace("crema acida", "") or "veloute" in t):
        return "sig_starter_crema_coliflor"
    if "calabacita" in full and ("juliana" in t or ("caldo" in t and "laurel" in full and "cilantro" in full)):
        return "sig_starter_caldo_calabacitas_laurel"
    return None



def compute_repeat_weight_modifier(
    dish_title: str,
    feedback_ledger: Optional[List[Dict[str, Any]]] = None,
) -> float:
    """
    [R11] Calcula el multiplicador de peso de repetición según el historial en MEAL_FEEDBACK_LEDGER:
      - 1 estrella -> 0.20x (bloqueo / penalización severa)
      - 2 estrellas -> 0.45x
      - 3 estrellas -> 0.75x
      - 4 estrellas -> 1.00x
      - 5 estrellas -> 1.15x (o 1.35x si además tuvo digestión ligera)
      - Digestión pesada -> 0.50x (bloqueo de repetición en la misma estructura)
    """
    if not feedback_ledger or not dish_title:
        return 1.0
    norm_target = _strip_accents(dish_title)
    is_target_reformulated = norm_target.startswith("version digestiva ligera al vapor")
    modifier = 1.0
    for entry in feedback_ledger:
        if not isinstance(entry, dict):
            continue
        entry_dish = _strip_accents(
            str(
                entry.get("main_dish_title")
                or entry.get("dish_name")
                or entry.get("dish")
                or entry.get("dish_title")
                or entry.get("title")
                or ""
            )
        )
        if not entry_dish:
            continue
        is_entry_reformulated = entry_dish.startswith("version digestiva ligera al vapor")
        if is_target_reformulated and not is_entry_reformulated:
            continue
        if entry_dish not in norm_target and norm_target not in entry_dish:
            continue
        rating = int(entry.get("rating_stars", entry.get("rating", entry.get("stars", 4))) or 4)
        digestion = _strip_accents(str(entry.get("digestion_tolerance") or entry.get("digestion") or "ligera"))
        if rating <= 1:
            modifier = min(modifier, 0.20)
        elif rating == 2:
            modifier = min(modifier, 0.45)
        elif rating == 3:
            modifier = min(modifier, 0.75)
        elif rating >= 5:
            modifier = max(modifier, 1.35 if ("ligera" in digestion or "optima" in digestion) else 1.15)
        if "pesada" in digestion:
            modifier = min(modifier, 0.50)
    return round(modifier, 2)


def scale_ing_for_diners(amt6: float, unit: str, diners: int) -> float:
    """
    Escala la cantidad base de 6 comensales (`amt6`) al número de comensales del servicio (`diners`),
    aplicando la misma regla de redondeo que `normalizeQuantity` y `calculateActiveMenuBOM` en `atelier.html`:
      - Si `diners == 6`, retorna `round(float(amt6), 2)`.
      - Si `unit` es conteo físico (`piezas`, `manojo`, `huevo`, `unidad`), aplica `math.ceil`.
      - En masa/volumen (`g`, `ml`), redondea a 1 decimal (`round(clean_raw, 1)`).
    """
    if int(diners) == 6:
        return round(float(amt6), 2)
    import math
    raw = float(amt6) * (float(diners) / 6.0)
    clean_raw = round(raw + 1e-12, 2)
    u_low = str(unit or "").lower()
    if any(k in u_low for k in ("piez", "huevo", "unidad", "hoja", "manojo")):
        return float(math.ceil(clean_raw - 1e-6))
    return round(clean_raw, 1)


def resolve_meal_diners(
    week_label: str,
    day_idx: int,
    meal_type: str,
    meal_diners_state: Optional[Dict[str, Any]] = None,
    default_diners: int = 6,
) -> int:
    if not meal_diners_state or not isinstance(meal_diners_state, dict):
        return int(default_diners)
    k1 = f"{week_label}_day_{day_idx}_{meal_type}"
    k2 = f"day_{day_idx}_{meal_type}"
    if k1 in meal_diners_state and meal_diners_state[k1] is not None:
        return int(meal_diners_state[k1])
    if k2 in meal_diners_state and meal_diners_state[k2] is not None:
        return int(meal_diners_state[k2])
    for mk, mv in meal_diners_state.items():
        if mk.endswith(f"_day_{day_idx}_{meal_type}") and mv is not None:
            return int(mv)
    return int(default_diners)


# ---------------------------------------------------------------------------
# AUDITOR UNIVERSAL DE LAS REGLAS DURAS [R1] - [R11]
# ---------------------------------------------------------------------------
def audit_week_plan(
    week_data: Dict[str, Any],
    pantry_stock: Optional[Dict[str, Tuple[float, str]]] = None,
    farm_harvest: Optional[List[str]] = None,
    enforce_pantry_overdraft: bool = True,
    prev_week_data: Optional[Dict[str, Any]] = None,
    feedback_ledger: Optional[List[Dict[str, Any]]] = None,
    meal_diners_state: Optional[Dict[str, Any]] = None,
    history_weeks: Optional[List[Dict[str, Any]]] = None,
    quarantine_items: Optional[List[str]] = None,
    deleted_pantry_items: Optional[List[str]] = None,
    deleted_farm_items: Optional[List[str]] = None,
    require_cook_mode_recipes: bool = False,
) -> Dict[str, Any]:
    """
    Ejecuta la auditoría forense completa [R1]–[R12] + Protocolo EGM 100/100 sobre `week_data`.
    Devuelve un diccionario con `passed` (bool), `violations` (List[str]), y `bom_summary`.
    """
    violations: List[str] = []
    w_full_label = str(week_data.get("week_label") or week_data.get("week_name") or "")
    w_lbl_early = _strip_accents(w_full_label)
    m_wnum_early = re.search(r"semana\s+(\d+)", w_lbl_early)
    curr_wnum_early = int(m_wnum_early.group(1)) if m_wnum_early else (45 if bool(week_data.get("heptagon_v17")) else 44)
    is_s45_or_later = bool(week_data.get("heptagon_v17")) or curr_wnum_early >= 45
    is_egm_s48_plus = curr_wnum_early >= 48
    is_s49_surgical = curr_wnum_early == 49 or (
        curr_wnum_early >= 49 and str(week_data.get("cycle_id") or "").strip().upper() == "A"
    )
    live_ssot_loaded = load_live_pantry_ssot() if is_s45_or_later else None
    raw_live_state = (live_ssot_loaded.get("raw_state") if isinstance(live_ssot_loaded, dict) else None) or {}

    active_quarantine_norm: Set[str] = set()
    if quarantine_items is not None:
        active_quarantine_norm = {_strip_accents(q) for q in quarantine_items if str(q).strip()}
    elif isinstance(raw_live_state.get("quarantineItems"), dict):
        active_quarantine_norm = {_strip_accents(q) for q in raw_live_state["quarantineItems"].keys() if str(q).strip()}

    active_deleted_pantry_norm: Set[str] = set()
    if deleted_pantry_items is not None:
        active_deleted_pantry_norm = {_strip_accents(d) for d in deleted_pantry_items if str(d).strip()}
    elif is_egm_s48_plus and isinstance(raw_live_state.get("deletedPantryItems"), list):
        active_deleted_pantry_norm = {_strip_accents(d) for d in raw_live_state["deletedPantryItems"] if str(d).strip()}

    active_deleted_farm_norm: Set[str] = set()
    if deleted_farm_items is not None:
        active_deleted_farm_norm = {_strip_accents(d) for d in deleted_farm_items if str(d).strip()}
    elif is_egm_s48_plus and isinstance(raw_live_state.get("deletedFarmItems"), list):
        active_deleted_farm_norm = {_strip_accents(d) for d in raw_live_state["deletedFarmItems"] if str(d).strip()}
    if pantry_stock is not None:
        pantry = pantry_stock
    elif "semana 45" in w_lbl_early:
        pantry = S45_HISTORICAL_PANTRY_STOCK
    elif "semana 46" in w_lbl_early:
        pantry = S46_HISTORICAL_PANTRY_STOCK
    elif "semana 47" in w_lbl_early:
        pantry = S47_HISTORICAL_PANTRY_STOCK
    elif is_s45_or_later and live_ssot_loaded is not None:
        pantry = live_ssot_loaded["auditor_pantry"]
    else:
        pantry = S43_S44_HISTORICAL_PANTRY_STOCK
    harvest = farm_harvest if farm_harvest is not None else DEFAULT_FARM_HARVEST
    active_meal_diners_state: Dict[str, Any] = (
        meal_diners_state
        if meal_diners_state is not None
        else (
            week_data.get("meal_diners_state")
            or (live_ssot_loaded.get("meal_diners_state") if (is_s45_or_later and "semana 45" in w_lbl_early and live_ssot_loaded) else {})
            or {}
        )
    )

    harvest_norm_set = set()
    for h in harvest:
        hn = _strip_accents(h)
        if is_egm_s48_plus and hn in active_deleted_farm_norm:
            violations.append(
                f"[R1] El insumo '{h}' figura en deletedFarmItems pero fue declarado activo en Granja El Herami."
            )
            continue
        harvest_norm_set.add(hn)
        harvest_norm_set.add(re.sub(r"\s*\bfresc[oa]s?\b", "", hn).strip())
    harvest_norm_set.add("hojas de higo")
    harvest_norm_set.add("hoja de higo")

    pantry_norm_map: Dict[str, Tuple[str, float, str]] = {
        _strip_accents(k): (k, float(v[0]), v[1]) for k, v in pantry.items()
    }
    if "albahaca fresca" in pantry_norm_map and "albahaca" not in pantry_norm_map:
        _, alb_q, alb_u = pantry_norm_map["albahaca fresca"]
        pantry_norm_map["albahaca"] = ("Albahaca", alb_q, alb_u)
    if "coco rallado" in pantry_norm_map and "coco rallado sin azucar" not in pantry_norm_map:
        _, coco_q, coco_u = pantry_norm_map["coco rallado"]
        pantry_norm_map["coco rallado sin azucar"] = ("Coco rallado sin azúcar", coco_q, coco_u)

    days = week_data.get("days", [])
    if len(days) != 7:
        violations.append(f"[R1] La semana debe contener exactamente 7 días (encontrados: {len(days)}).")

    weekly_fat_g = 0.0
    weekly_prot_g = 0.0
    weekly_carbs_g = 0.0

    breakfast_archetypes: Dict[str, str] = {}
    lunch_dinner_archetypes: Dict[str, str] = {}
    seen_main_techniques: Dict[str, str] = {}
    seen_main_titles: Dict[str, str] = {}
    seen_lunch_side_titles: Dict[str, str] = {}
    seen_lunch_dinner_starter_titles: Dict[str, str] = {}

    lunch_proteins_by_day: List[Tuple[str, str]] = []
    dinner_proteins_by_day: List[Tuple[str, str]] = []
    lunch_dinner_protein_counts: Dict[str, int] = {}
    weekly_breakfast_gelatinas_count = 0
    weekly_veg_family_counts: Dict[str, int] = {}
    seen_lunch_side_vegs: Dict[str, str] = {}
    weekly_breakfast_starter_fruits: Set[str] = set()
    seen_culinary_schools: Set[str] = set()
    seen_morph_families: Dict[str, str] = {}
    daily_fats_list: List[float] = []
    daily_prots_list: List[float] = []

    bom_totals: Dict[str, Dict[str, Any]] = {}

    if is_egm_s48_plus and not bool(week_data.get("heptagon_v17")):
        violations.append(f"[R10-DNA] {w_full_label}: Debe activar obligatoriamente el Heptágono Culinario V17.0 (heptagon_v17=True).")

    for d_idx, day in enumerate(days):
        day_name = day.get("day", f"Día {d_idx + 1}")
        if is_egm_s48_plus:
            sc_id = str(day.get("culinary_school_id") or "").strip()
            if not sc_id or sc_id not in SEVEN_CULINARY_SCHOOLS:
                violations.append(
                    f"[R10-DNA] {day_name}: Día sin Escuela Culinaria válida del Heptágono V17.0 ('{sc_id}')."
                )
            else:
                seen_culinary_schools.add(sc_id)
        meals = day.get("meals", [])
        if len(meals) != 3:
            violations.append(f"[R1] {day_name}: Debe tener exactamente 3 servicios (encontrados: {len(meals)}).")
            continue

        day_fat = 0.0
        day_prot = 0.0
        day_carbs = 0.0

        day_veg_to_meals: Dict[str, List[str]] = {}
        day_avocado_locations: List[str] = []
        day_aroma_counts: Dict[str, int] = {ak: 0 for ak in DOMINANT_AROMATIC_TOKENS}
        day_lunch_prot_key: Optional[str] = None
        day_dinner_prot_key: Optional[str] = None

        for m_idx, meal in enumerate(meals):
            m_type = meal.get("meal_type", f"Servicio {m_idx + 1}")
            loc_label = f"{day_name} - {m_type}"

            fat_g = float(meal.get("fat_g", 0.0))
            prot_g = float(meal.get("protein_g", 0.0))
            carbs_g = float(meal.get("net_carbs_g", 0.0))

            # [R1] Tope de Carbs Netos por servicio (<= 5.0g en S43-S48; <= 9.5g en bromatología real 3-tiempos S49+ con tope diario <= 22g y <= 5% Kcal)
            max_meal_carbs = 9.5 if is_s49_surgical else 5.0
            if carbs_g > max_meal_carbs or carbs_g <= 0.0:
                violations.append(
                    f"[R1] {loc_label}: net_carbs_g={carbs_g}g viola el umbral estricto (0 < net_carbs <= {max_meal_carbs}g)."
                )

            day_fat += fat_g
            day_prot += prot_g
            day_carbs += carbs_g

            starter = meal.get("starter") or {}
            main = meal.get("main") or {}
            side = meal.get("side") or {}

            # [R7/SPLIT-BRAIN] Prohibición absoluta de desincronización entre nombres de cabecera y objetos de receta
            if "starter_name" in meal and meal.get("starter_name") != starter.get("title"):
                violations.append(
                    f"[R7/SPLIT-BRAIN] {loc_label}: starter_name ('{meal.get('starter_name')}') != starter.title ('{starter.get('title')}')."
                )
            if "main_dish_name" in meal and meal.get("main_dish_name") != main.get("title"):
                violations.append(
                    f"[R7/SPLIT-BRAIN] {loc_label}: main_dish_name ('{meal.get('main_dish_name')}') != main.title ('{main.get('title')}')."
                )
            if "side_dish_name" in meal and meal.get("side_dish_name") != side.get("title"):
                violations.append(
                    f"[R7/SPLIT-BRAIN] {loc_label}: side_dish_name ('{meal.get('side_dish_name')}') != side.title ('{side.get('title')}')."
                )

            if require_cook_mode_recipes:
                for r_field, base_field in [("starter_recipe", starter), ("main_recipe", main), ("side_recipe", side)]:
                    r_obj = meal.get(r_field)
                    if not isinstance(r_obj, dict) or not r_obj.get("ingredient_groups") or not r_obj.get("steps"):
                        violations.append(
                            f"[R11-EGM] {loc_label}: Falta comanda unificada '{r_field}' para 👩‍🍳 Modo Cocinero."
                        )
                    elif r_obj.get("title") != base_field.get("title"):
                        violations.append(
                            f"[R11-EGM] {loc_label}: Desincronización de título en '{r_field}' ('{r_obj.get('title')}' != '{base_field.get('title')}')."
                        )

            meal_aroma_counts: Dict[str, int] = {ak: 0 for ak in DOMINANT_AROMATIC_TOKENS}
            m_type_norm_early = _strip_accents(m_type)

            for c_role, dish in [("starter", starter), ("main", main), ("side", side)]:
                c_label = f"{loc_label} ({c_role}: '{dish.get('title', '')}')"
                ings = dish.get("ingredients", [])
                steps = dish.get("steps", [])
                if not ings:
                    violations.append(f"[R1] {c_label}: No contiene lista de ingredients[].")
                if not steps:
                    violations.append(f"[R1] {c_label}: No contiene pasos de preparación steps[].")

                # Verificar ingredientes prohibidos en ingredients[] y título
                title_and_ings_text = _strip_accents(dish.get("title", "")) + " " + " ".join(
                    _strip_accents(i.get("name", "")) for i in ings
                )
                title_and_ings_for_forbidden = re.sub(
                    r"\b(sin\s+azucar|hojas?\s+de\s+higo)\b",
                    "",
                    title_and_ings_text,
                )
                for forbidden in FORBIDDEN_INGREDIENT_TOKENS:
                    if _strip_accents(forbidden) in title_and_ings_for_forbidden:
                        violations.append(
                            f"[R1/R3.4] {c_label}: Detectado insumo prohibido o picante irritante '{forbidden}'."
                        )

                # [R1] Verificación dinámica de Cuarentena (`quarantineItems`) y Eliminados (`deletedPantryItems`)
                for ing_q in ings:
                    ing_q_norm = _strip_accents(ing_q.get("name", ""))
                    if ing_q_norm in active_quarantine_norm:
                        violations.append(
                            f"[R1/NOM-004] {c_label}: Detectado insumo en Cuarentena Activa ('{ing_q.get('name')}')."
                        )
                    if is_egm_s48_plus and ing_q_norm in active_deleted_pantry_norm:
                        violations.append(
                            f"[R1] {c_label}: Detectado insumo eliminado en deletedPantryItems ('{ing_q.get('name')}')."
                        )

                # [R8] Confidencialidad marcaria absoluta (S47+): 0% exposición de MultiSinergix® / AminoSinergix®
                if curr_wnum_early >= 47:
                    full_dish_dump = _strip_accents(json.dumps(dish, ensure_ascii=False))
                    if "multisinergix" in full_dish_dump or "aminosinergix" in full_dish_dump:
                        violations.append(
                            f"[R8] {c_label}: Exposición prohibida de denominación interna confidencial (debe figurar únicamente 33Plus® / 34Plus®)."
                        )

                # Reglas estrictas Protocolo EGM (Semana 48+): [R2], [R4-AROMA], [R5/R12], [R8]
                if is_egm_s48_plus:
                    # [R2] 0% Lácteos y 0% Mantequilla en todas las Entradas y en Guarniciones de Comida
                    if c_role == "starter" or (c_role == "side" and m_type_norm_early == "comida"):
                        for ing_d in ings:
                            nm_d = _strip_accents(ing_d.get("name", ""))
                            if "leche de coco" in nm_d or "leche de almendra" in nm_d:
                                continue
                            if any(dt in nm_d for dt in STRICT_DAIRY_AND_BUTTER_TOKENS) or nm_d == "leche":
                                violations.append(
                                    f"[R2] {c_label}: Prohibido usar lácteos o mantequilla ('{ing_d.get('name')}') en Entradas o Guarniciones de Comida."
                                )

                    # [R2] Regla Térmica Circadiana de Grasas: Prohibido calentar/sofreír/hervir Aceite de oliva
                    if any("aceite de oliva" in _strip_accents(i.get("name", "")) for i in ings):
                        t_dish_norm = _strip_accents(dish.get("title", ""))
                        if any(hw in t_dish_norm for hw in ("caldo", "consome", "sopa", "potaje", "veloute", "infusion", "tisana", "ponche")):
                            violations.append(
                                f"[R2] {c_label}: Prohibido emplear Aceite de oliva en caldos, consomés o preparaciones hervidas calientes (usar Aceite de coco neutro)."
                            )
                        for st_line in steps:
                            st_norm = _strip_accents(st_line)
                            st_sanitized = re.sub(
                                r"\b(fuera\s+del\s+fuego|retirar\s+del\s+fuego|apagar\s+el\s+fuego|en\s+frio|al\s+emplatar)\b",
                                "",
                                st_norm,
                            )
                            if "aceite de oliva" in st_sanitized and HOT_COOKING_OLIVE_OIL_REGEX.search(st_sanitized):
                                violations.append(
                                    f"[R2] {c_label}: Prohibido usar Aceite de oliva en cocción/sofrito caliente ('{st_line}')."
                                )

                    # [R4-AROMA] Conteo de ácidos y hierbas/especias dominantes por tiempo y día
                    course_ing_norms = [_strip_accents(i.get("name", "")) for i in ings]
                    for ak, a_toks in DOMINANT_AROMATIC_TOKENS.items():
                        if any(any(tk in inm for tk in a_toks) for inm in course_ing_norms):
                            meal_aroma_counts[ak] += 1
                            day_aroma_counts[ak] += 1

                    # [R12] 0 Huevos fuera de Desayuno · Plato Fuerte
                    if not (m_type_norm_early == "desayuno" and c_role == "main"):
                        if any(_strip_accents(i.get("name", "")) == "huevo" for i in ings):
                            violations.append(
                                f"[R12] {c_label}: Prohibido incluir Huevo fuera del Plato Fuerte del Desayuno."
                            )

                    # [R5/R12] Cero micro-dosis simbólicas (< 30 g para 6 comensales en insumos sólidos/vegetales/proteicos)
                    MICRO_DOSE_EXEMPT_TOKENS = (
                        "sal", "pimienta", "oregano", "comino", "curcuma", "clavo", "canela",
                        "vainilla", "ajo", "romero", "tomillo", "hierbas", "laurel", "achiote",
                        "anis", "manzanilla", "chai", "albahaca", "cilantro", "hierbabuena",
                        "menta", "jengibre", "grenetina", "vinagre", "soya", "aceite", "jamaica",
                        "alcaparra", "premezcla", "cardamomo", "cedron", "lavanda", "tila",
                        "rooibos", "matcha", "azahar", "mostaza", "semillas de chia",
                        "33plus", "34plus", "bicarbonato", "polvo para hornear",
                    )
                    for ing_m in ings:
                        nm_m = _strip_accents(ing_m.get("name", ""))
                        u_m = _strip_accents(ing_m.get("unit", "g"))
                        amt6_m = float(ing_m.get("amount", 0.0) or 0.0)
                        if u_m in ("g", "ml") and amt6_m < 30.0 and not any(ex in nm_m for ex in MICRO_DOSE_EXEMPT_TOKENS):
                            violations.append(
                                f"[R5/R12] {c_label}: Micro-dosis simbólica prohibida para 6 comensales en '{ing_m.get('name')}' ({amt6_m} {ing_m.get('unit')}; mínimo >= 30 g)."
                            )

                    # [R8] Controles térmicos y circadianos estrictos en Preparados Funcionales
                    if c_role == "side" and m_type_norm_early in ("desayuno", "cena"):
                        temp_str = str(dish.get("serving_temp_c") or "")
                        m_temp = re.search(r"(\d+(?:\.\d+)?)", temp_str)
                        if m_temp:
                            t_val = float(m_temp.group(1))
                            max_t = 55.0 if m_type_norm_early == "desayuno" else 58.0
                            if t_val > max_t:
                                violations.append(
                                    f"[R8] {c_label}: Temperatura de servicio {t_val}°C excede el límite termolábil ({max_t}°C)."
                                )
                        if m_type_norm_early == "cena":
                            for stim in NIGHT_STIMULANT_TOKENS:
                                if stim in title_and_ings_text:
                                    violations.append(
                                        f"[R8] {c_label}: Prohibido incluir estimulantes nocturnos (teína/cafeína/cacao/teobromina: '{stim}') en Cena · Tiempo 3."
                                    )

                # [R4.6] validateNoFruitDairyMix: prohibido mezclar fruta con lácteos en el mismo plato
                # Excepción Semana 46+: Tiempo 3 de Desayuno (Parfait de Yogur Griego con Granada/Fresas y Mousse de Frambuesa con Queso Philadelphia/Yogur Griego)
                is_s46_functional_side = (
                    c_role == "side"
                    and _strip_accents(m_type) == "desayuno"
                    and (
                        curr_wnum_early >= 46
                        or "parfait" in title_and_ings_text
                        or "mousse" in title_and_ings_text
                    )
                )
                fr_mix, dairy_mix = validate_no_fruit_dairy_mix(dish)
                if fr_mix and dairy_mix and not is_s46_functional_side:
                    violations.append(
                        f"[R4.6] {c_label}: Violación a validateNoFruitDairyMix — prohibido mezclar fruta ({fr_mix}) con lácteos ({dairy_mix}) en el mismo plato."
                    )

                # [R6] Cero diuréticos en Cena (prohibido usar Flor de Jamaica en la noche)
                if _strip_accents(m_type) == "cena" and "jamaica" in title_and_ings_text:
                    violations.append(
                        f"[R6] {c_label}: Prohibido usar diuréticos ('jamaica') en infusiones o platos de Cena."
                    )

                # [R5] Conteo diario de Aguacate en los 9 tiempos del día
                for ing in ings:
                    ing_nm_norm = _strip_accents(ing.get("name", ""))
                    if "aguacate" in ing_nm_norm:
                        day_avocado_locations.append(c_label)

                    # Acumular BOM (escalado según comensales activos del servicio)
                    raw_name = ing.get("name", "").strip()
                    unit = ing.get("unit", "g").strip()
                    amt6 = float(ing.get("amount", round(float(ing.get("per_guest", 0.0)) * 6, 2)))
                    m_diners = resolve_meal_diners(w_full_label, d_idx, m_type, active_meal_diners_state, default_diners=6)
                    amt = scale_ing_for_diners(amt6, unit, m_diners)
                    b_key = _strip_accents(raw_name)
                    if b_key not in bom_totals:
                        bom_totals[b_key] = {
                            "name": raw_name,
                            "unit": unit,
                            "total": 0.0,
                            "category": ing.get("category", ""),
                        }
                    bom_totals[b_key]["total"] = round(bom_totals[b_key]["total"] + amt, 2)

                # [R7] Cero menciones a días de la semana en notas organolépticas
                note_text = str(dish.get("note", "")) + " " + json.dumps(dish.get("coct_reasoning", {}), ensure_ascii=False)
                m_day = WEEKDAY_NAMES_REGEX.search(note_text)
                if m_day:
                    violations.append(
                        f"[R7] {c_label}: La nota organoléptica menciona un día de la semana ('{m_day.group(0)}')."
                    )

                # [R7] Coherencia bidireccional title <-> ingredients[]
                _check_title_ingredient_coherence(c_label, dish, violations)

                # [R7-STEPS] Cero ingredientes mencionados en steps[] ausentes del BOM (S49+ Quirúrgico)
                if is_s49_surgical:
                    ings_joined_s49 = " | ".join(_strip_accents(i.get("name", "")) for i in ings)
                    steps_joined_s49 = _strip_accents(" ".join(dish.get("steps", [])))
                    STEP_DECLARED_CHECKS = [
                        ("limon", ["limon"]),
                        ("cilantro", ["cilantro"]),
                        ("oregano", ["oregano"]),
                        ("romero", ["romero"]),
                        ("tomillo", ["tomillo"]),
                        ("albahaca", ["albahaca"]),
                        ("curcuma", ["curcuma"]),
                        ("comino", ["comino"]),
                        ("achiote", ["achiote"]),
                        ("canela", ["canela"]),
                        ("vainilla", ["vainilla"]),
                        ("anis", ["anis"]),
                        ("clavo", ["clavo"]),
                        ("laurel", ["laurel"]),
                        ("mostaza", ["mostaza"]),
                        ("vinagre", ["vinagre"]),
                        ("aceite de oliva", ["aceite de oliva"]),
                        ("aceite de coco", ["aceite de coco"]),
                        ("mantequilla", ["mantequilla"]),
                        ("soya", ["soya"]),
                        ("alcaparra", ["alcaparra"]),
                        ("aceituna", ["aceituna"]),
                        ("ajonjoli", ["ajonjoli"]),
                        ("pistache", ["pistache"]),
                        ("almendra", ["almendra"]),
                        ("grenetina", ["grenetina"]),
                        ("manzanilla", ["manzanilla"]),
                        ("jamaica", ["jamaica"]),
                        ("chai", ["chai"]),
                    ]
                    for st_tok, req_ing_toks in STEP_DECLARED_CHECKS:
                        if re.search(rf"\b{st_tok}", steps_joined_s49) and not any(rt in ings_joined_s49 for rt in req_ing_toks):
                            violations.append(
                                f"[R7-STEPS] {c_label}: Los pasos de preparación mencionan '{st_tok}' pero no está declarado en ingredients[]."
                            )

            # [R2] Balance de Carga Metabólica (enforceMetabolicLoadBalance)
            m_type_norm = _strip_accents(m_type)
            if m_type_norm in ("comida", "cena") and is_main_dish_metabolically_dense(main):
                super_dense_beef = is_super_dense_beef_dish(main)
                heavy_st = has_heavy_lipid_or_dairy_in_side_or_starter(starter, include_butter=super_dense_beef)
                heavy_sd = (
                    has_heavy_lipid_or_dairy_in_side_or_starter(side, include_butter=super_dense_beef)
                    if m_type_norm == "comida"
                    else ""
                )
                if heavy_st:
                    violations.append(
                        f"[R2] {loc_label}: Plato principal DENSO ('{main.get('title')}') con Entrada pesada ({heavy_st})."
                    )
                if heavy_sd:
                    violations.append(
                        f"[R2] {loc_label}: Plato principal DENSO ('{main.get('title')}') con Acompañamiento pesado ({heavy_sd})."
                    )
                if super_dense_beef and "ensalada" not in _strip_accents(starter.get("title", "")):
                    violations.append(
                        f"[R2] {loc_label}: Corte denso de res ('{main.get('title')}') exige obligatoriamente Ensalada Verde en la Entrada (encontrado: '{starter.get('title')}')."
                    )

            # [R3] Unicidad de Arquetipo Culinario y Técnica en Plato Principal
            arch = extract_dish_archetype(main)
            tech = _strip_accents(main.get("technique") or "")
            m_title_norm = _strip_accents(main.get("title") or "")

            if m_title_norm in seen_main_titles:
                violations.append(
                    f"[R3] {loc_label}: Plato principal repetido ('{main.get('title')}') ya usado en {seen_main_titles[m_title_norm]}."
                )
            else:
                seen_main_titles[m_title_norm] = loc_label

            if tech in seen_main_techniques:
                violations.append(
                    f"[R3] {loc_label}: Técnica culinaria '{tech}' repetida (ya usada en {seen_main_techniques[tech]})."
                )
            else:
                seen_main_techniques[tech] = loc_label

            if m_type_norm == "desayuno":
                if arch in breakfast_archetypes:
                    violations.append(
                        f"[R3] {loc_label}: Arquetipo matutino '{arch}' repetido en la semana (ya usado en {breakfast_archetypes[arch]})."
                    )
                else:
                    breakfast_archetypes[arch] = loc_label
            else:
                if arch in lunch_dinner_archetypes:
                    violations.append(
                        f"[R3] {loc_label}: Arquetipo culinario '{arch}' repetido en comidas/cenas (ya usado en {lunch_dinner_archetypes[arch]})."
                    )
                else:
                    lunch_dinner_archetypes[arch] = loc_label

            if is_s49_surgical:
                morph_fam = extract_intra_week_morphology_family(main)
                if morph_fam:
                    if morph_fam in seen_morph_families:
                        violations.append(
                            f"[R10-DNA] {loc_label}: Familia morfológica '{morph_fam}' repetida en la misma semana ('{main.get('title')}' vs {seen_morph_families[morph_fam]})."
                        )
                    else:
                        seen_morph_families[morph_fam] = loc_label

                st_title_norm = _strip_accents(starter.get("title") or "")
                if st_title_norm in seen_lunch_dinner_starter_titles:
                    violations.append(
                        f"[R3] {loc_label}: Entrada de comida/cena repetida en la semana ('{starter.get('title')}') ya usada en {seen_lunch_dinner_starter_titles[st_title_norm]}."
                    )
                else:
                    seen_lunch_dinner_starter_titles[st_title_norm] = loc_label

            # [R4] Cero repetición de vegetal o fruta intra-servicio e intra-día
            st_vegs, st_fruits = extract_veg_and_fruit_families(starter)
            mn_vegs, mn_fruits = extract_veg_and_fruit_families(main)
            sd_vegs, sd_fruits = extract_veg_and_fruit_families(side)

            # Intra-servicio: ningún vegetal ni fruta se repite en 2 tiempos del mismo servicio
            for v in set(st_vegs + mn_vegs + sd_vegs):
                count_in_meal = (1 if v in st_vegs else 0) + (1 if v in mn_vegs else 0) + (1 if v in sd_vegs else 0)
                if count_in_meal > 1:
                    violations.append(
                        f"[R4] {loc_label}: El vegetal '{v}' se repite en múltiples tiempos del mismo servicio."
                    )
                day_veg_to_meals.setdefault(v, []).append(m_type)
                weekly_veg_family_counts[v] = weekly_veg_family_counts.get(v, 0) + count_in_meal

            for fr in set(st_fruits + mn_fruits + sd_fruits):
                count_fr = (1 if fr in st_fruits else 0) + (1 if fr in mn_fruits else 0) + (1 if fr in sd_fruits else 0)
                if count_fr > 1:
                    violations.append(
                        f"[R4] {loc_label}: La fruta '{fr}' se repite en Entrada y Acompañamiento/Gelatina del mismo servicio."
                    )

            # Reglas específicas por tipo de servicio (Desayuno / Comida / Cena)
            if m_type_norm == "desayuno":
                weekly_breakfast_starter_fruits.update(st_fruits)
                # Exigencia de Nuez pecana de la granja y Semillas de chía en las 7 entradas de desayuno
                starter_ings_norm = {_strip_accents(i.get("name", "")): i for i in starter.get("ingredients", [])}
                if not any("nuez pecana" in k for k in starter_ings_norm):
                    violations.append(
                        f"[R8] {loc_label}: La entrada del desayuno debe incluir obligatoriamente 'Nuez pecana de la granja'."
                    )
                if not any("chia" in k or "semillas y nueces mixtas" in k for k in starter_ings_norm):
                    violations.append(
                        f"[R8] {loc_label}: La entrada del desayuno debe incluir obligatoriamente 'Semillas de chía orgánicas' o 'Semillas y nueces mixtas'."
                    )

                # 3 huevos enteros por comensal y MultiSinergix en acompañamiento
                main_ings_norm = {_strip_accents(i.get("name", "")): i for i in main.get("ingredients", [])}
                if "huevo" not in main_ings_norm or float(main_ings_norm["huevo"].get("per_guest", 0)) != 3.0:
                    violations.append(
                        f"[R5] {loc_label}: El plato fuerte de desayuno debe contener exactamente 3 huevos enteros por comensal."
                    )
                side_ings_norm = {_strip_accents(i.get("name", "")): i for i in side.get("ingredients", [])}
                if not any("multisinergix" in k or "33plus" in k for k in side_ings_norm):
                    violations.append(
                        f"[R8] {loc_label}: El acompañamiento matutino debe incluir MultiSinergix® (33Plus®)."
                    )
                if any("grenetina" in k for k in side_ings_norm) and "gelatina" in _strip_accents(side.get("title", "")):
                    weekly_breakfast_gelatinas_count += 1
            else:
                prot_info = classify_main_protein(main)
                p_key = prot_info["key"]
                lunch_dinner_protein_counts[p_key] = lunch_dinner_protein_counts.get(p_key, 0) + 1

                if is_egm_s48_plus:
                    animal_prot_mass_g = 0.0
                    dairy_prot_mass_g = 0.0
                    for ing_p in main.get("ingredients", []):
                        nm_p = _strip_accents(ing_p.get("name", ""))
                        u_p = _strip_accents(ing_p.get("unit", "g"))
                        amt6_p = float(ing_p.get("amount", 0.0) or 0.0)
                        if "pollo entero" in nm_p and "piez" in u_p:
                            animal_prot_mass_g += amt6_p * 1800.0
                        elif any(
                            pk in nm_p
                            for pk in (
                                "flat steak", "carne molida", "salmon", "mojarra", "pavo",
                                "pollo", "atun", "sardina",
                            )
                        ):
                            animal_prot_mass_g += amt6_p
                        elif any(
                            dk in nm_p
                            for dk in ("queso cottage", "queso mozzarella", "queso manchego", "queso ricotta")
                        ):
                            dairy_prot_mass_g += amt6_p
                    prot_mass_g = animal_prot_mass_g if (curr_wnum_early >= 49 and animal_prot_mass_g > 0) else (animal_prot_mass_g + dairy_prot_mass_g)
                    if prot_mass_g < 660.0 - 1e-6:
                        violations.append(
                            f"[R5/R12] {loc_label}: Porción proteica insuficiente en Plato Principal ({prot_mass_g:.1f} g para 6 comensales < 660.0 g = 110 g/comensal) en '{main.get('title')}'."
                        )

                if m_type_norm == "comida":
                    day_lunch_prot_key = p_key
                    lunch_proteins_by_day.append((day_name, p_key))
                    side_title_norm = _strip_accents(side.get("title") or "")
                    if side_title_norm in seen_lunch_side_titles:
                        violations.append(
                            f"[R10] {loc_label}: Guarnición de comida repetida en la misma semana ('{side.get('title')}') ya usada en {seen_lunch_side_titles[side_title_norm]}."
                        )
                    else:
                        seen_lunch_side_titles[side_title_norm] = loc_label

                    # [R4-SIDE] Diversidad estricta de las 7 guarniciones de Comida (7/7 vegetales principales distintos)
                    w_lbl_check = _strip_accents(week_data.get("week_name") or week_data.get("week_label") or "")
                    if "semana 44" in w_lbl_check or bool(week_data.get("heptagon_v17")):
                        primary_side_veg = (
                            "_".join(sd_vegs)
                            if (len(sd_vegs) >= 2 and bool(week_data.get("heptagon_v17")) and not is_egm_s48_plus)
                            else (sd_vegs[0] if sd_vegs else "")
                        )
                        if not primary_side_veg:
                            violations.append(
                                f"[R4-SIDE] {loc_label}: La guarnición de comida ('{side.get('title')}') no contiene un vegetal principal reconocible."
                            )
                        elif primary_side_veg in seen_lunch_side_vegs:
                            violations.append(
                                f"[R4-SIDE] {loc_label}: El vegetal de guarnición de comida '{primary_side_veg}' ('{side.get('title')}') se repite en la misma semana (ya usado en {seen_lunch_side_vegs[primary_side_veg]}). Se exigen 7/7 vegetales distintos."
                            )
                        else:
                            seen_lunch_side_vegs[primary_side_veg] = loc_label
                elif m_type_norm == "cena":
                    day_dinner_prot_key = p_key
                    dinner_proteins_by_day.append((day_name, p_key))
                    if not prot_info["circadian_dinner_ok"]:
                        violations.append(
                            f"[R6] {loc_label}: Proteína '{p_key}' ({prot_info['family']}) prohibida en Cena por Regla Circadiana."
                        )
                    if is_egm_s48_plus:
                        for c_r_bf in (starter, main, side):
                            for ing_bf in c_r_bf.get("ingredients", []):
                                nm_bf = _strip_accents(ing_bf.get("name", ""))
                                if "sardina" in nm_bf or "salmon" in nm_bf:
                                    violations.append(
                                        f"[R6] {loc_label}: Pescado azul ('{ing_bf.get('name')}') prohibido en Cena; debe asignarse exclusivamente a Comida (14:30 hrs)."
                                    )
                    side_ings_norm = {_strip_accents(i.get("name", "")): i for i in side.get("ingredients", [])}
                    if not any("aminosinergix" in k or "34plus" in k for k in side_ings_norm):
                        violations.append(
                            f"[R8] {loc_label}: El acompañamiento nocturno debe incluir AminoSinergix® (34Plus®)."
                        )

            if is_egm_s48_plus:
                for ak, a_cnt in meal_aroma_counts.items():
                    if a_cnt > 1:
                        violations.append(
                            f"[R4-AROMA] {loc_label}: El ácido/aromático dominante '{ak}' se repite en {a_cnt} tiempos del mismo servicio (máximo permitido: 1 tiempo por servicio)."
                        )

            # [R11] Verificación contra MEAL_FEEDBACK_LEDGER (si aplica)
            if feedback_ledger:
                for c_role, dish in [("starter", starter), ("main", main), ("side", side)]:
                    d_title = dish.get("title", "")
                    mod = compute_repeat_weight_modifier(d_title, feedback_ledger)
                    if mod <= 0.50:
                        violations.append(
                            f"[R11] {loc_label} ({c_role}: '{d_title}'): Platillo penalizado en MEAL_FEEDBACK_LEDGER (modifier={mod}x <= 0.50x por baja calificación o digestión pesada)."
                        )

        # [R4] Intra-día: ningún vegetal secundario/base puede repetirse en dos servicios del mismo día
        for v_key, used_meals in day_veg_to_meals.items():
            if len(used_meals) > 1:
                violations.append(
                    f"[R4] {day_name}: El vegetal '{v_key}' se repite en múltiples servicios del mismo día ({', '.join(used_meals)})."
                )

        if is_egm_s48_plus:
            if day_aroma_counts.get("oregano", 0) > 1:
                violations.append(
                    f"[R4-AROMA] {day_name}: 'Orégano' aparece {day_aroma_counts['oregano']} veces en el mismo día (tope máximo diario: 1)."
                )
            if day_aroma_counts.get("limones", 0) > 2:
                violations.append(
                    f"[R4-AROMA] {day_name}: 'Limones' aparece {day_aroma_counts['limones']} veces en el mismo día (tope máximo diario: 2)."
                )
            if is_s49_surgical:
                for strict_ak, strict_lbl in (("romero", "Romero"), ("curcuma", "Cúrcuma"), ("cilantro", "Cilantro")):
                    if day_aroma_counts.get(strict_ak, 0) > 1:
                        violations.append(
                            f"[R4-AROMA] {day_name}: '{strict_lbl}' aparece {day_aroma_counts[strict_ak]} veces en el mismo día (tope máximo diario: 1)."
                        )

        # [R5] Unicidad estricta de Aguacate (<= 1 vez por día en los 9 tiempos)
        if len(day_avocado_locations) > 1:
            violations.append(
                f"[R5] {day_name}: Aguacate aparece {len(day_avocado_locations)} veces en el mismo día ({'; '.join(day_avocado_locations)}). Máximo permitido: 1."
            )

        # [R6] Comida y Cena del mismo día no pueden repetir proteína
        if day_lunch_prot_key and day_dinner_prot_key and day_lunch_prot_key == day_dinner_prot_key:
            violations.append(
                f"[R6] {day_name}: Misma proteína principal ('{day_lunch_prot_key}') repetida en Comida y Cena del mismo día."
            )

        # [R1] Proporción energética cetogénica diaria (Grasa 70-78%, Proteína 20-25%, Carbs <= 5%)
        day_kcal = (day_fat * 9.0) + (day_prot * 4.0) + (day_carbs * 4.0)
        if day_kcal > 0:
            f_pct = (day_fat * 9.0 / day_kcal) * 100.0
            p_pct = (day_prot * 4.0 / day_kcal) * 100.0
            c_pct = (day_carbs * 4.0 / day_kcal) * 100.0
            if not (70.0 <= f_pct <= 78.0):
                violations.append(
                    f"[R1] {day_name}: Grasa diaria fuera de banda cetogénica ({f_pct:.1f}%, requerido 70-78%)."
                )
            if not (20.0 <= p_pct <= 25.0):
                violations.append(
                    f"[R1] {day_name}: Proteína diaria fuera de banda cetogénica ({p_pct:.1f}%, requerido 20-25%)."
                )
            if c_pct > 5.0:
                violations.append(
                    f"[R1] {day_name}: Carbohidratos netos diarios fuera de banda ({c_pct:.1f}%, requerido <= 5.0%)."
                )

        weekly_fat_g += day_fat
        weekly_prot_g += day_prot
        weekly_carbs_g += day_carbs
        daily_fats_list.append(round(day_fat, 1))
        daily_prots_list.append(round(day_prot, 1))

    if is_s49_surgical and len(daily_fats_list) == 7:
        if (max(daily_fats_list) - min(daily_fats_list)) < 0.5 or (max(daily_prots_list) - min(daily_prots_list)) < 0.5:
            violations.append(
                f"[R1-BROMAT] {w_full_label}: Se detectaron macros diarios estáticos/sintéticos (grasas={daily_fats_list}, proteínas={daily_prots_list}); deben calcularse dinámicamente sobre el BOM real."
            )

    if is_egm_s48_plus:
        if len(days) == 7 and len(seen_culinary_schools) < 7:
            violations.append(
                f"[R10-DNA] El Heptágono V17.0 exige las 7 Escuelas Culinarias distintas (1 por día; encontradas: {len(seen_culinary_schools)})."
            )
        if len(weekly_breakfast_starter_fruits) < 2:
            violations.append(
                f"[R4.6] Monotonía de fruta matutina detectada ({sorted(weekly_breakfast_starter_fruits)}): se exige diversidad >= 2 frutas distintas en las 7 entradas de desayuno."
            )

    # [R8] Exigencia de mínimo 5 Gelatinas de Grenetina con 33Plus® por semana en acompañamiento matutino (S43-S45; en S46+ se exigen 7 preparados matutinos diversos)
    if curr_wnum_early < 46 and weekly_breakfast_gelatinas_count < 5:
        violations.append(
            f"[R8] El acompañamiento matutino debe incluir mínimo 5 Gelatinas Artesanales de Grenetina con 33Plus® (4°C) por semana (encontradas: {weekly_breakfast_gelatinas_count})."
        )

    # [R4] Tope estricto semanal de Acelgas y Nopales
    max_farm_veg_cap = 4 if bool(week_data.get("heptagon_v17")) else 2
    if weekly_veg_family_counts.get("acelgas", 0) > max_farm_veg_cap:
        violations.append(
            f"[R4] Acelgas aparece {weekly_veg_family_counts['acelgas']} veces en la semana (máximo permitido: {max_farm_veg_cap})."
        )
    if weekly_veg_family_counts.get("nopales", 0) > max_farm_veg_cap:
        violations.append(
            f"[R4] Nopales aparece {weekly_veg_family_counts['nopales']} veces en la semana (máximo permitido: {max_farm_veg_cap})."
        )

    # [R6] Cero repetición de proteína en cenas consecutivas y comidas consecutivas
    for i in range(len(dinner_proteins_by_day) - 1):
        d1, p1 = dinner_proteins_by_day[i]
        d2, p2 = dinner_proteins_by_day[i + 1]
        if p1 == p2:
            violations.append(
                f"[R6] Cenas consecutivas ({d1} y {d2}) repiten la misma proteína principal ('{p1}')."
            )
    for i in range(len(lunch_proteins_by_day) - 1):
        d1, p1 = lunch_proteins_by_day[i]
        d2, p2 = lunch_proteins_by_day[i + 1]
        if p1 == p2:
            violations.append(
                f"[R6] Comidas consecutivas ({d1} y {d2}) repiten el mismo corte proteico ('{p1}')."
            )

    # [R6] Máximo 2 apariciones de cualquier proteína en las 14 comidas/cenas (en S47 se permiten 3 de Fajitas de mojarra para agotar los 2,720 g reales en alacena)
    for p_key, cnt in lunch_dinner_protein_counts.items():
        max_prot_cap = 3 if (p_key == "mojarra" and "semana 47" in w_lbl_early) else 2
        if cnt > max_prot_cap:
            violations.append(
                f"[R6] La proteína '{p_key}' aparece {cnt} veces en las 14 comidas/cenas (máximo permitido: {max_prot_cap})."
            )

    w_label_norm = _strip_accents(week_data.get("week_name") or week_data.get("week_label") or "")
    is_week_44_plus = "semana 43" not in w_label_norm
    is_strict_s44 = "semana 44" in w_label_norm or bool(week_data.get("heptagon_v17"))

    # [R9] y [R10] Validaciones Inter-Semanales Hacia Adelante (contra prev_week_data en modo Read-Only)
    if prev_week_data and isinstance(prev_week_data, dict):
        prev_days = prev_week_data.get("days", [])
        if len(prev_days) == 7 and len(days) == 7:
            # [R9] Continuidad de Frontera Sábado(W-1) -> Domingo(W)
            prev_sat_meals = prev_days[6].get("meals", [])
            curr_sun_meals = days[0].get("meals", [])
            if len(prev_sat_meals) == 3 and len(curr_sun_meals) == 3:
                _, prev_b_fruits = extract_veg_and_fruit_families(prev_sat_meals[0].get("starter") or {})
                _, curr_b_fruits = extract_veg_and_fruit_families(curr_sun_meals[0].get("starter") or {})
                shared_b_fruits = set(prev_b_fruits) & set(curr_b_fruits)
                if shared_b_fruits:
                    violations.append(
                        f"[R9] Frontera Sábado(W-1)->Domingo(W) (Desayuno): Repite la misma fruta en entrada ('{', '.join(sorted(shared_b_fruits))}')."
                    )
                prev_b_arch = extract_dish_archetype(prev_sat_meals[0].get("main") or {})
                curr_b_arch = extract_dish_archetype(curr_sun_meals[0].get("main") or {})
                if prev_b_arch == curr_b_arch:
                    violations.append(
                        f"[R9] Frontera Sábado(W-1)->Domingo(W) (Desayuno): Repite el mismo arquetipo matutino ('{curr_b_arch}')."
                    )
                for m_idx, m_label in [(1, "Comida"), (2, "Cena")]:
                    pm_main = prev_sat_meals[m_idx].get("main") or {}
                    cm_main = curr_sun_meals[m_idx].get("main") or {}
                    pp = classify_main_protein(pm_main)
                    cp = classify_main_protein(cm_main)
                    if pp["family"] == cp["family"] or pp["key"] == cp["key"]:
                        violations.append(
                            f"[R9] Frontera Sábado(W-1)->Domingo(W) ({m_label}): Repite la misma proteína/familia proteica en días consecutivos ('{pp['family']}/{pp['key']}' -> '{cp['family']}/{cp['key']}')."
                        )
                    p_arch = extract_dish_archetype(pm_main)
                    c_arch = extract_dish_archetype(cm_main)
                    if p_arch == c_arch:
                        violations.append(
                            f"[R9] Frontera Sábado(W-1)->Domingo(W) ({m_label}): Repite el mismo arquetipo culinario ('{c_arch}')."
                        )

            # [R10] Anti-Clonación Inter-Semanal Global (Disjunción 7x7 contra toda la Semana W-1)
            prev_all_main_titles: Dict[str, str] = {}
            prev_all_main_archs: Dict[str, str] = {}
            prev_all_starter_titles: Dict[str, str] = {}
            for pd_idx in range(7):
                pd_label = prev_days[pd_idx].get("day", f"Día {pd_idx + 1}")
                for pm_idx, pm_label in [(0, "Desayuno"), (1, "Comida"), (2, "Cena")]:
                    p_meals_list = prev_days[pd_idx].get("meals", [])
                    if len(p_meals_list) == 3:
                        pm_obj = p_meals_list[pm_idx]
                        pm_m = pm_obj.get("main") or {}
                        pm_t = _strip_accents(pm_m.get("title") or "")
                        pm_a = extract_dish_archetype(pm_m)
                        pm_s = _strip_accents((pm_obj.get("starter") or {}).get("title") or "")
                        if pm_t:
                            prev_all_main_titles[pm_t] = f"{pd_label} {pm_label}"
                        if pm_a:
                            prev_all_main_archs[pm_a] = f"{pd_label} {pm_label}"
                        if pm_s:
                            prev_all_starter_titles[pm_s] = f"{pd_label} {pm_label}"

            for d_idx in range(7):
                p_meals = prev_days[d_idx].get("meals", [])
                c_meals = days[d_idx].get("meals", [])
                d_label = days[d_idx].get("day", f"Día {d_idx + 1}")
                if len(p_meals) == 3 and len(c_meals) == 3:
                    for m_idx, m_label in [(0, "Desayuno"), (1, "Comida"), (2, "Cena")]:
                        pm = p_meals[m_idx]
                        cm = c_meals[m_idx]
                        pm_main = pm.get("main") or {}
                        cm_main = cm.get("main") or {}
                        pm_title = _strip_accents(pm_main.get("title") or "")
                        cm_title = _strip_accents(cm_main.get("title") or "")
                        pm_arch = extract_dish_archetype(pm_main)
                        cm_arch = extract_dish_archetype(cm_main)
                        pm_st = _strip_accents((pm.get("starter") or {}).get("title") or "")
                        cm_st = _strip_accents((cm.get("starter") or {}).get("title") or "")
                        pm_sd = _strip_accents((pm.get("side") or {}).get("title") or "")
                        cm_sd = _strip_accents((cm.get("side") or {}).get("title") or "")
                        punch_exempt_r10 = is_holiday_christmas_punch_exempt(cm.get("side") or {}, curr_wnum_early)
                        same_side_r10 = bool(pm_sd and pm_sd == cm_sd and not punch_exempt_r10)
                        same_main_title = bool(pm_title and pm_title == cm_title)
                        same_arch_on_same_weekday = bool(
                            pm_arch and pm_arch == cm_arch and (is_week_44_plus or pm_st == cm_st or same_side_r10)
                        )
                        if same_main_title or same_arch_on_same_weekday:
                            violations.append(
                                f"[R10] Anti-Clonación Inter-Semanal ({d_label} - {m_label}): Repite el mismo plato fuerte o arquetipo ('{cm_main.get('title')}') en el mismo día de la semana que en la semana inmediata anterior."
                            )
                        if pm_st and same_side_r10 and pm_st == cm_st:
                            violations.append(
                                f"[R10] Anti-Clonación Inter-Semanal ({d_label} - {m_label}): Repite el misma combinación Entrada+Guarnición en el mismo día de la semana que en la semana inmediata anterior."
                            )
                        # Chequeo Global 7x7 contra permutación de días de la semana anterior
                        if cm_title in prev_all_main_titles:
                            violations.append(
                                f"[R10] Permutación Inter-Semanal Prohibida ({d_label} - {m_label}): El plato fuerte '{cm_main.get('title')}' ya se sirvió en {prev_all_main_titles[cm_title]} de la semana anterior."
                            )
                        if is_week_44_plus and cm_arch in prev_all_main_archs:
                            violations.append(
                                f"[R10] Permutación de Arquetipo Prohibida ({d_label} - {m_label}): El arquetipo '{cm_arch}' ya se usó en {prev_all_main_archs[cm_arch]} de la semana anterior."
                            )
                        if cm_st in prev_all_starter_titles:
                            violations.append(
                                f"[R10] Permutación de Entrada Prohibida ({d_label} - {m_label}): La entrada '{(cm.get('starter') or {}).get('title')}' ya se sirvió en {prev_all_starter_titles[cm_st]} de la semana anterior."
                            )

    # [R10-DNA] Bloqueo por Huella Física Inmutable (`compute_dish_structural_dna`) y Similitud de Jaccard (< 0.60)
    # en Ventana Móvil de 5 Semanas ([W-4, W-3, W-2, W-1, W] = S40, S41, S42, S43 y S44)
    if is_strict_s44 and len(days) == 7:
        root_dir = Path(__file__).resolve().parents[2]
        rolling_prev_weeks: List[Tuple[str, Dict[str, Any]]] = []
        m_wnum = re.search(r"semana\s+(\d+)", w_lbl_early)
        curr_wnum = int(m_wnum.group(1)) if m_wnum else (45 if bool(week_data.get("heptagon_v17")) else 44)
        if curr_wnum <= 47:
            w_nums_to_check = tuple(range(max(40, curr_wnum - 4), curr_wnum))
        else:
            w_nums_to_check = tuple(range(max(44, curr_wnum - 3), curr_wnum))
        in_mem_by_num: Dict[int, Dict[str, Any]] = {}
        for hw_cand in list(history_weeks or []) + ([prev_week_data] if isinstance(prev_week_data, dict) else []):
            if isinstance(hw_cand, dict):
                hw_lbl = _strip_accents(str(hw_cand.get("week_label") or hw_cand.get("week_name") or ""))
                m_hw = re.search(r"semana\s+(\d+)", hw_lbl)
                if m_hw:
                    in_mem_by_num[int(m_hw.group(1))] = hw_cand
        for w_num in w_nums_to_check:
            if w_num in in_mem_by_num:
                rolling_prev_weeks.append((f"S{w_num}", in_mem_by_num[w_num]))
                continue
            w_path = root_dir / f"semana_{w_num}_master.json"
            if w_path.exists():
                try:
                    rolling_prev_weeks.append((f"S{w_num}", json.loads(w_path.read_text(encoding="utf-8"))))
                except Exception:
                    pass

        for d_idx in range(7):
            d_label = days[d_idx].get("day", f"Día {d_idx + 1}")
            c_meals = days[d_idx].get("meals", [])
            if len(c_meals) == 3:
                for m_idx, m_label in [(0, "Desayuno"), (1, "Comida"), (2, "Cena")]:
                    cm = c_meals[m_idx]
                    c_main = cm.get("main") or {}
                    c_starter = cm.get("starter") or {}
                    sig_main = extract_structural_signature(c_main)
                    if sig_main:
                        violations.append(
                            f"[R10-DNA] Huella Estructural Repetida de S40-S43 ({d_label} - {m_label}): '{c_main.get('title')}' colisiona con huella '{sig_main}'."
                        )
                    sig_starter = extract_structural_signature(c_starter)
                    if sig_starter:
                        violations.append(
                            f"[R10-DNA] Huella Estructural de Entrada Repetida de S40-S43 ({d_label} - {m_label}): '{c_starter.get('title')}' colisiona con huella '{sig_starter}'."
                        )

                    dna_main_c = compute_dish_structural_dna(c_main)
                    dna_st_c = compute_dish_structural_dna(c_starter)
                    concepts_main_c = extract_nominal_dish_concepts(c_main) if is_s49_surgical else set()
                    concepts_st_c = extract_nominal_dish_concepts(c_starter) if is_s49_surgical else set()
                    main_jaccard_cap = 0.50 if is_s49_surgical else 0.60

                    for w_tag, pw_data in rolling_prev_weeks:
                        # Para S40 comparamos estrictamente los días regenerados (Martes 27 a Sábado 31, d_idx >= 2);
                        # para S41-S44 comparamos los 7 días completos
                        if w_tag == "S40" and d_idx < 2:
                            continue
                        for pd_obj in pw_data.get("days", []):
                            pd_name = pd_obj.get("day", "")
                            for pm_idx, pm_obj in enumerate(pd_obj.get("meals", [])):
                                pm_type = pm_obj.get("meal_type", "")
                                p_main = pm_obj.get("main") or {}
                                dna_main_p = compute_dish_structural_dna(p_main)
                                c_title_m = _strip_accents(c_main.get("title") or "")
                                p_title_m = _strip_accents(p_main.get("title") or "")
                                if is_s49_surgical:
                                    shared_concepts_m = concepts_main_c & extract_nominal_dish_concepts(p_main)
                                    if shared_concepts_m:
                                        violations.append(
                                            f"[R10-DNA] Clonación Nominal de Concepto Culinario ({sorted(shared_concepts_m)}) en {d_label} {m_label} ('{c_main.get('title')}') contra {w_tag} {pd_name} {pm_type} ('{p_main.get('title')}')."
                                        )
                                if is_egm_s48_plus and c_title_m and c_title_m == p_title_m:
                                    violations.append(
                                        f"[R10-DNA] Plato Principal Repetido en Ventana de 4 Semanas en {d_label} {m_label} ('{c_main.get('title')}') contra {w_tag} {pd_name} {pm_type}."
                                    )
                                elif dna_main_c == dna_main_p:
                                    violations.append(
                                        f"[R10-DNA] Colisión de ADN Estructural {dna_main_c} en {d_label} {m_label} ('{c_main.get('title')}') contra {w_tag} {pd_name} {pm_type} ('{p_main.get('title')}')."
                                    )
                                elif is_egm_s48_plus or dna_main_c[0] == dna_main_p[0]:
                                    jac_m = compute_dish_jaccard_similarity(c_main, p_main)
                                    if jac_m >= main_jaccard_cap:
                                        violations.append(
                                            f"[R10-DNA] Violación de Compuerta Jaccard (J={jac_m:.2f} >= {main_jaccard_cap:.2f}) en {d_label} {m_label} ('{c_main.get('title')}') contra {w_tag} {pd_name} {pm_type} ('{p_main.get('title')}')."
                                        )

                                if m_idx in (1, 2) and pm_idx in (1, 2):
                                    p_st = pm_obj.get("starter") or {}
                                    if is_s49_surgical:
                                        shared_concepts_s = concepts_st_c & extract_nominal_dish_concepts(p_st)
                                        if shared_concepts_s:
                                            violations.append(
                                                f"[R10-DNA] Clonación Nominal de Entrada ({sorted(shared_concepts_s)}) en {d_label} {m_label} ('{c_starter.get('title')}') contra {w_tag} {pd_name} {pm_type} ('{p_st.get('title')}')."
                                            )
                                    dna_st_p = compute_dish_structural_dna(p_st)
                                    if (
                                        dna_st_c[0] == dna_st_p[0]
                                        and not dna_st_c[2].startswith("ensalada")
                                        and dna_st_c[2] != "consome_caldo"
                                    ):
                                        if dna_st_c == dna_st_p:
                                            violations.append(
                                                f"[R10-DNA] Colisión de ADN Estructural de Entrada {dna_st_c} en {d_label} {m_label} ('{c_starter.get('title')}') contra {w_tag} {pd_name} {pm_type} ('{p_st.get('title')}')."
                                            )
                                        else:
                                            jac_s = compute_dish_jaccard_similarity(c_starter, p_st)
                                            if jac_s >= 0.60:
                                                violations.append(
                                                    f"[R10-DNA] Violación de Compuerta Jaccard en Entrada (J={jac_s:.2f} >= 0.60) en {d_label} {m_label} ('{c_starter.get('title')}') contra {w_tag} {pd_name} {pm_type} ('{p_st.get('title')}')."
                                                )

        # [R10-DNA] Extensión del Candado de Ventana Móvil de 4 Semanas a los 14 Preparados Funcionales (`Desayuno · Tiempo 3` y `Cena · Tiempo 3`)
        if curr_wnum >= 46:
            seen_func_dnas_intra: Dict[Tuple[str, str, str], str] = {}
            seen_func_courses_intra: List[Tuple[str, Dict[str, Any]]] = []
            func_prev_weeks = [
                (w_tag, pw_data)
                for (w_tag, pw_data) in rolling_prev_weeks
                if int(re.sub(r"\D", "", w_tag) or 0) >= max(44, curr_wnum - 3)
            ]
            for d_idx in range(7):
                d_label = days[d_idx].get("day", f"Día {d_idx + 1}")
                c_meals = days[d_idx].get("meals", [])
                if len(c_meals) == 3:
                    for m_idx, m_label in [(0, "Desayuno"), (2, "Cena")]:
                        c_side = c_meals[m_idx].get("side") or {}
                        f_dna_c = compute_functional_prep_dna(c_side)
                        loc_f = f"{d_label} {m_label}"
                        is_authorized_s47_fri_sat_tasting = (
                            curr_wnum == 47
                            and d_idx == 6
                            and m_idx == 0
                            and is_holiday_christmas_punch_exempt(c_side, curr_wnum)
                            and _strip_accents(seen_func_dnas_intra.get(f_dna_c, "")) == "viernes desayuno"
                        )
                        if f_dna_c in seen_func_dnas_intra and not is_authorized_s47_fri_sat_tasting:
                            violations.append(
                                f"[R10-DNA] Colisión Intra-Semanal de Preparado Funcional {f_dna_c} en {loc_f} ('{c_side.get('title')}') ya usado en {seen_func_dnas_intra[f_dna_c]}."
                            )
                        elif f_dna_c not in seen_func_dnas_intra:
                            seen_func_dnas_intra[f_dna_c] = loc_f

                        if curr_wnum >= 47:
                            for prev_loc_f, prev_course_intra in seen_func_courses_intra:
                                if is_authorized_s47_fri_sat_tasting and _strip_accents(prev_loc_f) == "viernes desayuno":
                                    continue
                                prev_dna_intra = compute_functional_prep_dna(prev_course_intra)
                                if is_egm_s48_plus and f_dna_c[0] == prev_dna_intra[0] and f_dna_c[0] != "tisana_infusion":
                                    violations.append(
                                        f"[R10-DNA] Formato Funcional Repetido Intra-Semana ('{f_dna_c[0]}') en {loc_f} ('{c_side.get('title')}') contra {prev_loc_f} ('{prev_course_intra.get('title')}')."
                                    )
                                jac_intra = compute_functional_prep_jaccard_similarity(c_side, prev_course_intra)
                                if jac_intra >= 0.45:
                                    violations.append(
                                        f"[R10-DNA] Similitud Intra-Semanal de Preparado Funcional (J={jac_intra:.2f} >= 0.45) en {loc_f} ('{c_side.get('title')}') contra {prev_loc_f} ('{prev_course_intra.get('title')}')."
                                    )
                            seen_func_courses_intra.append((loc_f, c_side))

                            # Excepción única autorizada: Ponche Navideño 33Plus® (1x/semana en S47–S52 hasta Navidad)
                            if is_s49_surgical:
                                c_side_ings_txt = " | ".join(_strip_accents(i.get("name", "")) for i in c_side.get("ingredients", []))
                                if "jamaica" in c_side_ings_txt and not is_holiday_christmas_punch_exempt(c_side, curr_wnum):
                                    violations.append(
                                        f"[R10-FUNC-DNA] {loc_f}: Prohibido repetir Jamaica fuera del Ponche Navideño Rubí autorizado 1x/semana ('{c_side.get('title')}')."
                                    )
                                prev_chai_count = 0
                                prev_manzanilla_count = 0
                                for _, pw_d_chk in func_prev_weeks:
                                    for pd_chk in pw_d_chk.get("days", []):
                                        for pmi_chk in (0, 2):
                                            ps_chk = (pd_chk.get("meals", [{}, {}, {}])[pmi_chk].get("side") or {})
                                            ps_ings_chk = " | ".join(_strip_accents(i.get("name", "")) for i in ps_chk.get("ingredients", []))
                                            if "chai" in ps_ings_chk:
                                                prev_chai_count += 1
                                            if "manzanilla" in ps_ings_chk:
                                                prev_manzanilla_count += 1
                                if "chai" in c_side_ings_txt and prev_chai_count >= 1:
                                    violations.append(
                                        f"[R10-FUNC-DNA] {loc_f}: Prohibido repetir Té Chai en ventana de 4 semanas ('{c_side.get('title')}')."
                                    )
                                if "manzanilla" in c_side_ings_txt and prev_manzanilla_count >= 2:
                                    violations.append(
                                        f"[R10-FUNC-DNA] {loc_f}: Prohibido repetir Manzanilla saturada en ventana de 4 semanas ('{c_side.get('title')}')."
                                    )
                            if not is_holiday_christmas_punch_exempt(c_side, curr_wnum):
                                for w_tag, pw_data in func_prev_weeks:
                                    for pd_obj in pw_data.get("days", []):
                                        pd_name = pd_obj.get("day", "")
                                        p_meals_list = pd_obj.get("meals", [])
                                        if len(p_meals_list) == 3:
                                            for pm_idx, pm_label in [(0, "Desayuno"), (2, "Cena")]:
                                                p_side = p_meals_list[pm_idx].get("side") or {}
                                                f_dna_p = compute_functional_prep_dna(p_side)
                                                if f_dna_c == f_dna_p or (
                                                    f_dna_c[0] == f_dna_p[0]
                                                    and f_dna_c[0] not in ("tisana_infusion", "gelatina", "lassi", "horchata", "batido_smoothie")
                                                ):
                                                    violations.append(
                                                        f"[R10-DNA] Colisión de Preparado Funcional en Ventana de 4 Semanas {f_dna_c} en {loc_f} ('{c_side.get('title')}') contra {w_tag} {pd_name} {pm_label} ('{p_side.get('title')}' {f_dna_p})."
                                                    )
                                                else:
                                                    jac_f = compute_functional_prep_jaccard_similarity(c_side, p_side)
                                                    if jac_f >= 0.45:
                                                        violations.append(
                                                            f"[R10-DNA] Violación de Similitud Jaccard en Preparado Funcional (J={jac_f:.2f} >= 0.45) en {loc_f} ('{c_side.get('title')}') contra {w_tag} {pd_name} {pm_label} ('{p_side.get('title')}')."
                                                        )

    # [R12] Compuerta de Invariante Estricta de 126 Huevos Semanales (7 desayunos x 18 huevos; 0 en comida/cena)
    total_weekly_eggs = bom_totals.get("huevo", {}).get("total", 0.0)
    if is_strict_s44 and abs(total_weekly_eggs - 126.0) > 0.01:
        violations.append(
            f"[R12] Invariante semanal de Huevo violada: total={total_weekly_eggs} piezas (debe ser exactamente 126 piezas = 7 desayunos x 18 huevos, con 0 huevos en comidas y cenas)."
        )


    # [R8] Reconciliación matemática exacta del BOM (incluyendo las 4 tomas diarias de Sinergix®)
    # En recetas están incluidas Toma 2 (MultiSinergix® en Desayunos) y Toma 3 (AminoSinergix® en Cenas).
    # Sumamos Toma 1 (07:00 = 210g MultiSinergix®) y Toma 4 (22:30 = 210g AminoSinergix®) para el BOM total.
    expected_multi_recipe_qty = sum(
        5.0 * resolve_meal_diners(w_full_label, d_i, "Desayuno", active_meal_diners_state, default_diners=6)
        for d_i in range(len(days))
    )
    expected_amino_recipe_qty = sum(
        5.0 * resolve_meal_diners(w_full_label, d_i, "Cena", active_meal_diners_state, default_diners=6)
        for d_i in range(len(days))
    )
    for s_keys, s_display, exp_qty in [
        (("multisinergix", "33plus"), "33Plus®", expected_multi_recipe_qty),
        (("aminosinergix", "34plus"), "34Plus®", expected_amino_recipe_qty),
    ]:
        matched_bom_key = next((k for k in bom_totals if any(sk in k for sk in s_keys)), None)
        if matched_bom_key:
            recipe_qty = bom_totals[matched_bom_key]["total"]
            if abs(recipe_qty - exp_qty) > 0.5:
                violations.append(
                    f"[R8] {s_display}: La suma en recetas de los 7 días es {recipe_qty}g (debe ser exactamente {exp_qty}g según comensales por servicio)."
                )
            bom_totals[matched_bom_key]["total_with_protocol_4_tomas"] = round(recipe_qty + 210.0, 2)
        else:
            violations.append(f"[R8] No se encontró {s_display} en los ingredientes de las recetas de la semana.")

    bom_reconciliation = {
        "farm_harvest_items": [],
        "pantry_covered_items": [],
        "market_purchases": [],
    }

    STRICT_NO_OVERDRAFT_S44_PLUS = {
        "flat steak", "carne molida", "lomo de salmon", "fajitas de mojarra",
        "pechuga de pavo", "huevo", "queso ricotta", "queso manchego",
        "yogur griego", "mantequilla", "aceite de coco", "nuez de la india",
        "frambuesas", "zarzamora", "esparragos", "germinado",
    }

    for b_key, info in sorted(bom_totals.items()):
        total_req = info.get("total_with_protocol_4_tomas", info["total"])
        raw_name = info["name"]
        unit = info["unit"]

        if b_key in harvest_norm_set:
            bom_reconciliation["farm_harvest_items"].append({
                "name": raw_name,
                "required": total_req,
                "unit": unit,
                "source": "Granja El Herami ($0)",
                "net_to_buy": 0.0,
            })
        elif b_key in FREE_KITCHEN_STAPLES:
            bom_reconciliation.setdefault("kitchen_prepared_items", []).append({
                "name": raw_name,
                "required": total_req,
                "unit": unit,
                "source": "Insumo Base de Cocina Preparado en Casa ($0)",
                "net_to_buy": 0.0,
            })
        elif b_key in pantry_norm_map:
            canon_name, stock_val, stock_unit = pantry_norm_map[b_key]
            diff = round(total_req - stock_val, 2)
            if diff > 0:
                is_authorized_partial = any(km in b_key for km in KNOWN_MARKET_PURCHASE_ITEMS)
                if is_strict_s44 and not is_s45_or_later and b_key in STRICT_NO_OVERDRAFT_S44_PLUS and stock_val > 0:
                    is_authorized_partial = False
                if enforce_pantry_overdraft and not is_authorized_partial:
                    violations.append(
                        f"[R8/R12] Sobregiro de stock en Alacena para '{canon_name}': requerido={total_req} {unit}, stock={stock_val} {stock_unit} (faltante={diff} {unit})."
                    )
                bom_reconciliation["market_purchases"].append({
                    "name": canon_name,
                    "required": total_req,
                    "stock": stock_val,
                    "net_to_buy": diff,
                    "unit": unit,
                })
            else:
                bom_reconciliation["pantry_covered_items"].append({
                    "name": canon_name,
                    "required": total_req,
                    "stock": stock_val,
                    "remaining_stock": round(stock_val - total_req, 2),
                    "unit": unit,
                })
        elif any(km in b_key for km in KNOWN_MARKET_PURCHASE_ITEMS):
            bom_reconciliation["market_purchases"].append({
                "name": raw_name,
                "required": total_req,
                "stock": 0.0,
                "net_to_buy": total_req,
                "unit": unit,
            })
        else:
            violations.append(
                f"[R8] Ingrediente huérfano '{raw_name}' ({total_req} {unit}): no existe en Granja El Herami, ni en Alacena Canónica, ni en Compras Netas autorizadas."
            )

    # [R8/SPLIT-BRAIN] Aserción matemática exacta (tolerancia 0.01) entre suma de las 63 recetas y Tablas 3.1, 3.2 y 3.3
    reconciled_by_key: Dict[str, float] = {}
    for bucket in ("farm_harvest_items", "kitchen_prepared_items", "pantry_covered_items", "market_purchases"):
        for item in bom_reconciliation.get(bucket, []):
            k_norm = _strip_accents(item["name"])
            reconciled_by_key[k_norm] = round(reconciled_by_key.get(k_norm, 0.0) + float(item["required"]), 2)
    for b_key, info in bom_totals.items():
        expected_req = float(info.get("total_with_protocol_4_tomas", info["total"]))
        actual_req = reconciled_by_key.get(b_key, 0.0)
        if abs(expected_req - actual_req) > 0.01:
            violations.append(
                f"[R8/SPLIT-BRAIN] Discrepancia matemática en '{info['name']}': suma en 63 recetas={expected_req}, suma en Tablas 3.1/3.2/3.3={actual_req}."
            )


    if curr_wnum_early >= 49:
        has_beef_bone = any(
            any(bk in k for bk in ("hueso", "chambarete", "retazo", "tuetano", "cola de res"))
            for k in bom_totals
        )
        if "fondo de res" in bom_totals and not has_beef_bone:
            violations.append(
                "[R8-LOGISTICS] Prohibido declarar 'Fondo de res ($0.00)' sin corte de res con hueso en el BOM (Flat steak y Carne molida carecen de hueso para fondo)."
            )
    if is_s49_surgical:
        for mp_item in bom_reconciliation.get("market_purchases", []):
            mp_u = _strip_accents(str(mp_item.get("unit", "")))
            mp_net = float(mp_item.get("net_to_buy", 0.0) or 0.0)
            if mp_u in ("g", "ml") and 0.0 < mp_net < 15.0:
                violations.append(
                    f"[R8-LOGISTICS] Micro-compra logística prohibida en #v-shop para '{mp_item.get('name')}': {mp_net} {mp_item.get('unit')} (< 15 g/ml). Ajuste la receta a las existencias reales de alacena."
                )

    return {
        "passed": len(violations) == 0,
        "violations_count": len(violations),
        "violations": violations,
        "bom_summary": bom_reconciliation,
    }


def _check_title_ingredient_coherence(c_label: str, dish: Dict[str, Any], violations: List[str]) -> None:
    """
    Verifica coherencia estricta [R7] entre las palabras clave del `title` del plato y sus `ingredients[]`.
    """
    title_norm = _strip_accents(dish.get("title", ""))
    ings_norm_str = " | ".join(_strip_accents(i.get("name", "")) for i in dish.get("ingredients", []))

    keyword_checks = [
        ("fresa", "fresa"),
        ("zarzamora", "zarzamora"),
        ("frambuesa", "frambuesa"),
        ("espinaca", "espinaca"),
        ("calabacita", "calabacita"),
        ("zoodles", "calabacita"),
        ("brocoli", "brocoli"),
        ("coliflor", "coliflor"),
        ("ejote", "ejote"),
        ("esparrago", "esparrago"),
        ("nopal", "nopal"),
        ("acelga", "acelga"),
        ("pepino", "pepino"),
        ("flor de calabaza", "flor de calabaza"),
        ("aguacate", "aguacate"),
        ("guacamole", "aguacate"),
        ("champinon", "champinon"),
        ("portobello", "champinon"),
        ("salmon", "salmon"),
        ("mojarra", "mojarra"),
        ("sardina", "sardina"),
        ("pavo", "pavo"),
        ("flat steak", "flat steak"),
        ("carne molida", "carne molida"),
        ("germinado", "germinado"),
        ("ricotta", "ricotta"),
        ("cottage", "cottage"),
        ("doble crema", "doble crema"),
        ("manchego", "manchego"),
        ("cabra", "cabra"),
        ("philadelphia", "philadelphia"),
        ("yogur", "yogur"),
        ("pistache", "pistache"),
        ("almendra", "almendra"),
        ("nuez de la india", "nuez de la india"),
        ("nuez pecana", "nuez pecana"),
        ("ajonjoli", "ajonjoli"),
        ("alcaparra", "alcaparra"),
        ("aceituna", "aceituna"),
        ("chipotle", "chipotle"),
        ("morron", "morron"),
        ("jitomate", "jitomate"),
        ("arugula", "arugula"),
        ("lechuga", "lechuga"),
        ("manzanilla", "manzanilla"),
        ("jamaica", "jamaica"),
        ("chai", "chai"),
        ("epazote", "epazote"),
        ("cardamomo", "cardamomo"),
        ("nuez moscada", "nuez moscada"),
        ("eneldo", "eneldo"),
    ]

    for title_kw, ing_kw in keyword_checks:
        if title_kw in title_norm and ing_kw not in ings_norm_str:
            violations.append(
                f"[R7] {c_label}: El título menciona '{title_kw}' pero no existe '{ing_kw}' en ingredients[]."
            )

    if "33plus" in title_norm and not ("multisinergix" in ings_norm_str or "33plus" in ings_norm_str):
        violations.append(
            f"[R7] {c_label}: El título menciona '33plus' pero no existe '33Plus®' ni 'MultiSinergix®' en ingredients[]."
        )
    if "34plus" in title_norm and not ("aminosinergix" in ings_norm_str or "34plus" in ings_norm_str):
        violations.append(
            f"[R7] {c_label}: El título menciona '34plus' pero no existe '34Plus®' ni 'AminoSinergix®' en ingredients[]."
        )

    # Verificar que si hay un vegetal secundario/base en ingredients[], esté reflejado en title o note
    title_and_note_norm = title_norm + " " + _strip_accents(dish.get("note", ""))
    for v_key, tokens in VEGETABLE_FAMILIES.items():
        if any(tok in ings_norm_str for tok in tokens):
            if not any(tok in title_and_note_norm for tok in tokens):
                violations.append(
                    f"[R7] {c_label}: ingredients[] contiene '{v_key}' pero no se menciona ni en title ni en note."
                )

    # Verificar que coct_reasoning y steps no mencionen un vegetal de VEGETABLE_FAMILIES ausente de ingredients[]
    coct_and_steps_norm = _strip_accents(
        json.dumps(dish.get("coct_reasoning", {}), ensure_ascii=False)
        + " "
        + " ".join(dish.get("steps", []))
    )
    for v_key, tokens in VEGETABLE_FAMILIES.items():
        if any(tok in coct_and_steps_norm for tok in tokens) and not any(tok in ings_norm_str for tok in tokens):
            violations.append(
                f"[R7] {c_label}: coct_reasoning/steps menciona '{v_key}' pero no existe en ingredients[]."
            )

    # Verificar que insumos medidos en 'piezas' o 'manojo' tengan cantidad entera para 6 comensales (evita discrepancias de redondeo entre Sección 2 y Tabla 3.2)
    for ing in dish.get("ingredients", []):
        u_low = str(ing.get("unit", "")).strip().lower()
        if "piez" in u_low or "manojo" in u_low:
            amt_val = float(ing.get("amount", 0.0))
            if abs(amt_val - round(amt_val)) > 1e-6:
                violations.append(
                    f"[R6] {c_label}: El ingrediente '{ing.get('name')}' ({amt_val} {ing.get('unit')}) debe tener una cantidad entera para 6 comensales."
                )

    # Prohibición del adjetivo 'fresco/fresca/frescos/frescas' en títulos, notas, CoCT, pasos e ingredientes
    full_dish_text = f"{title_norm} {title_and_note_norm} {coct_and_steps_norm} {ings_norm_str}"
    full_dish_text_sanitized = re.sub(r"\b(menta\s+fresca|jengibre\s+fresco)\b", "", full_dish_text)
    if re.search(r"\bfresc[oa]s?\b", full_dish_text_sanitized):
        violations.append(
            f"[R7] {c_label}: Prohibido usar el adjetivo 'fresco/fresca/frescos/frescas' en recetas o insumos."
        )




def assert_zero_violations(
    week_data: Dict[str, Any],
    pantry_stock: Optional[Dict[str, Tuple[float, str]]] = None,
    farm_harvest: Optional[List[str]] = None,
    enforce_pantry_overdraft: bool = True,
    prev_week_data: Optional[Dict[str, Any]] = None,
    feedback_ledger: Optional[List[Dict[str, Any]]] = None,
    meal_diners_state: Optional[Dict[str, Any]] = None,
    history_weeks: Optional[List[Dict[str, Any]]] = None,
    quarantine_items: Optional[List[str]] = None,
    deleted_pantry_items: Optional[List[str]] = None,
    deleted_farm_items: Optional[List[str]] = None,
    require_cook_mode_recipes: bool = False,
) -> Dict[str, Any]:
    """
    Compuerta Dura (Hard-Gate) de Compilación:
    Ejecuta `audit_week_plan` y lanza `RuntimeError` si existe siquiera 1 violación en [R1]–[R12].
    """
    report = audit_week_plan(
        week_data=week_data,
        pantry_stock=pantry_stock,
        farm_harvest=farm_harvest,
        enforce_pantry_overdraft=enforce_pantry_overdraft,
        prev_week_data=prev_week_data,
        feedback_ledger=feedback_ledger,
        meal_diners_state=meal_diners_state,
        history_weeks=history_weeks,
        quarantine_items=quarantine_items,
        deleted_pantry_items=deleted_pantry_items,
        deleted_farm_items=deleted_farm_items,
        require_cook_mode_recipes=require_cook_mode_recipes,
    )
    if not report["passed"]:
        w_label = week_data.get("week_label") or week_data.get("week_name") or "Semana Desconocida"
        formatted_errors = "\n  - ".join(report["violations"])
        raise RuntimeError(
            f"🚨 [HARD-GATE COMPILER ABORT] {w_label} presenta {report['violations_count']} violación(es) a las reglas canónicas [R1]-[R11]:\n  - {formatted_errors}"
        )
    return report


def generate_validated_week_plan(
    target_week_num: int,
    base_week_data: Dict[str, Any],
    pantry_stock: Optional[Dict[str, Tuple[float, str]]] = None,
    farm_harvest: Optional[List[str]] = None,
    prev_week_data: Optional[Dict[str, Any]] = None,
    feedback_ledger: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Motor de Generación por Backtracking y Satisfacción de Restricciones (CSP Solver) para Semana 44+.
    Construye una nueva semana combinando los 7 Desayunos, 7 Comidas y 7 Cenas canónicos de tal forma que:
    - Ningún servicio se repita en la semana (biyección exacta 7x7x7 -> BOM idéntico al 100%, 0 sobregiro [R8]).
    - En cada día (d = 0..6), la tripleta (Desayuno_b, Comida_l, Cena_d) cumpla estrictamente:
      * [R1] Macros diarios dentro de la banda cetogénica (Grasa 70-78%, Proteína 20-25%, Carbs <= 5%).
      * [R4] Cero repetición de vegetal o fruta entre Desayuno, Comida y Cena del mismo día.
      * [R5] Aguacate máximo 1 vez al día en los 9 platos sumados.
      * [R6] Proteína de Comida != Proteína de Cena del mismo día, Comida(d) != Comida(d-1), Cena(d) != Cena(d-1).
      * [R7] Limpieza de cualquier mención a nombres de días de la semana en notas/descripciones.
      * [R9] Continuidad de frontera Sábado(W-1) -> Domingo(W) (cero repetición de familia proteica, arquetipo o fruta matutina).
      * [R10] Anti-clonación inter-semanal W-1 -> W (ningún servicio repite en el mismo día de la semana que en W-1).
      * [R11] Integración con MEAL_FEEDBACK_LEDGER (`compute_repeat_weight_modifier`): adapta/reemplaza platillos penalizados (<= 0.50x).
    - Finalmente ejecuta `assert_zero_violations` sobre la semana generada antes de retornarla.
    """
    import copy
    from datetime import date, timedelta

    next_week_num = int(target_week_num)
    if next_week_num in (43, 44) and str(next_week_num) in str(base_week_data.get("week_label", "")) and not feedback_ledger:
        assert_zero_violations(
            base_week_data,
            pantry_stock,
            farm_harvest,
            prev_week_data=prev_week_data,
            feedback_ledger=feedback_ledger,
        )
        return copy.deepcopy(base_week_data)
    if next_week_num == 44 and not feedback_ledger:
        from pathlib import Path
        s44_file = Path(__file__).resolve().parents[2] / "semana_44_master.json"
        if s44_file.exists():
            try:
                s44_data = json.loads(s44_file.read_text(encoding="utf-8"))
                assert_zero_violations(
                    s44_data,
                    pantry_stock,
                    farm_harvest,
                    prev_week_data=prev_week_data or base_week_data,
                    feedback_ledger=feedback_ledger,
                )
                return s44_data
            except Exception:
                pass
    if next_week_num >= 45 and not feedback_ledger and pantry_stock is None:
        try:
            from app.services.tilo_menu_cortex import generate_week_with_tilo_cortex
            prev_w = prev_week_data
            if prev_w is None:
                prev_file = Path(__file__).resolve().parents[2] / f"semana_{next_week_num - 1}_master.json"
                if prev_file.exists():
                    prev_w = json.loads(prev_file.read_text(encoding="utf-8"))
                elif next_week_num > 45:
                    prev_w = generate_week_with_tilo_cortex(next_week_num - 1)
                else:
                    prev_w = base_week_data
            return generate_week_with_tilo_cortex(next_week_num, history_weeks=[prev_w] if prev_w else [])
        except Exception:
            pass

    # Si no se pasó prev_week_data explícitamente para W >= 44, encadenamos desde la semana W-1
    if prev_week_data is None and next_week_num > 43:
        if next_week_num == 44:
            prev_week_data = base_week_data
        else:
            prev_week_data = generate_validated_week_plan(
                next_week_num - 1,
                base_week_data,
                pantry_stock=pantry_stock,
                farm_harvest=farm_harvest,
                feedback_ledger=feedback_ledger,
            )

    base_days = base_week_data.get("days", [])
    if len(base_days) != 7:
        raise ValueError("base_week_data debe contener exactamente 7 días canónicos.")

    breakfasts = [copy.deepcopy(d["meals"][0]) for d in base_days]
    lunches = [copy.deepcopy(d["meals"][1]) for d in base_days]
    dinners = [copy.deepcopy(d["meals"][2]) for d in base_days]

    # [R11] Si MEAL_FEEDBACK_LEDGER reporta un platillo con 1★ o digestión pesada (modifier <= 0.50),
    # reformulamos su técnica y presentación conservando 100% sus ingredients[] para mantener el BOM intacto.
    if feedback_ledger:
        for slot_idx, pool in enumerate((breakfasts, lunches, dinners)):
            for m_idx, m_obj in enumerate(pool):
                for c_key in ("starter", "main", "side"):
                    dish = m_obj.get(c_key)
                    if not isinstance(dish, dict):
                        continue
                    old_title = dish.get("title", "")
                    mod = compute_repeat_weight_modifier(old_title, feedback_ledger)
                    if mod <= 0.50:
                        alt_title = f"Versión Digestiva Ligera al Vapor — {old_title}"
                        dish["title"] = alt_title
                        if c_key == "starter":
                            m_obj["starter_name"] = alt_title
                        elif c_key == "main":
                            m_obj["main_dish_name"] = alt_title
                            dish["technique"] = f"gentle_steam_reformulated_{slot_idx}_{m_idx}"
                            dish["archetype"] = f"reformulated_light_{slot_idx}_{m_idx}"
                        elif c_key == "side":
                            m_obj["side_dish_name"] = alt_title

    def meal_meta(meal_obj: Dict[str, Any]) -> Dict[str, Any]:
        vegs: Set[str] = set()
        fruits: Set[str] = set()
        avo = 0
        for c_key in ("starter", "main", "side"):
            dish = meal_obj.get(c_key, {})
            v_list, f_list = extract_veg_and_fruit_families(dish)
            vegs.update(v_list)
            fruits.update(f_list)
            for ing in dish.get("ingredients", []):
                if "aguacate" in _strip_accents(ing.get("name", "")):
                    avo += 1
        _, starter_fruits = extract_veg_and_fruit_families(meal_obj.get("starter") or {})
        main_dish = meal_obj.get("main") or {}
        prot_info = classify_main_protein(main_dish)
        return {
            "vegs": vegs,
            "fruits": fruits,
            "starter_fruits": set(starter_fruits),
            "avo": avo,
            "prot": prot_info["key"],
            "prot_family": prot_info["family"],
            "arch": extract_dish_archetype(main_dish),
            "title": _strip_accents(main_dish.get("title") or ""),
            "weight_mod": compute_repeat_weight_modifier(main_dish.get("title") or "", feedback_ledger),
            "fat": float(meal_obj.get("fat_g", 0.0)),
            "prot_g": float(meal_obj.get("protein_g", 0.0)),
            "carbs": float(meal_obj.get("net_carbs_g", 0.0)),
        }

    b_meta = [meal_meta(m) for m in breakfasts]
    l_meta = [meal_meta(m) for m in lunches]
    d_meta = [meal_meta(m) for m in dinners]

    prev_days_meta: Optional[List[Dict[str, Dict[str, Any]]]] = None
    if prev_week_data and isinstance(prev_week_data, dict) and len(prev_week_data.get("days", [])) == 7:
        prev_days_meta = []
        for pd in prev_week_data["days"]:
            pms = pd.get("meals", [])
            prev_days_meta.append({
                "b": meal_meta(pms[0]),
                "l": meal_meta(pms[1]),
                "d": meal_meta(pms[2]),
            })

    # Orden de exploración determinista pero desplazado según target_week_num y ponderado por [R11]
    seed_shift = max(1, next_week_num - 43)
    b_candidates_order = [(i + seed_shift) % 7 for i in range(7)]
    l_candidates_order = [(i + seed_shift * 2 + 1) % 7 for i in range(7)]
    d_candidates_order = [(i + seed_shift * 3 + 2) % 7 for i in range(7)]

    used_b = [False] * 7
    used_l = [False] * 7
    used_d = [False] * 7
    assignment: List[Tuple[int, int, int]] = []

    def is_valid_day_triplet(day_idx: int, b_i: int, l_i: int, d_i: int) -> bool:
        bm, lm, dm = b_meta[b_i], l_meta[l_i], d_meta[d_i]

        # [R9] Continuidad de frontera Sábado(W-1) -> Domingo(W) (day_idx == 0)
        if day_idx == 0 and prev_days_meta is not None:
            psat = prev_days_meta[6]
            if (bm["starter_fruits"] & psat["b"]["starter_fruits"]) or bm["arch"] == psat["b"]["arch"]:
                return False
            if lm["prot_family"] == psat["l"]["prot_family"] or lm["prot"] == psat["l"]["prot"] or lm["arch"] == psat["l"]["arch"]:
                return False
            if dm["prot_family"] == psat["d"]["prot_family"] or dm["prot"] == psat["d"]["prot"] or dm["arch"] == psat["d"]["arch"]:
                return False

        # [R10] Anti-clonación inter-semanal (ningún servicio repite en el mismo día de la semana que en W-1)
        if prev_days_meta is not None:
            pday = prev_days_meta[day_idx]
            if bm["arch"] == pday["b"]["arch"] or bm["title"] == pday["b"]["title"]:
                return False
            if lm["arch"] == pday["l"]["arch"] or lm["title"] == pday["l"]["title"]:
                return False
            if dm["arch"] == pday["d"]["arch"] or dm["title"] == pday["d"]["title"]:
                return False
        else:
            if next_week_num != 43 and (b_i == day_idx or l_i == day_idx or d_i == day_idx):
                return False

        # [R5] Aguacate <= 1 por día
        if (bm["avo"] + lm["avo"] + dm["avo"]) > 1:
            return False

        # [R4] Cero colisión de vegetales entre tiempos del mismo día
        if (bm["vegs"] & lm["vegs"]) or (bm["vegs"] & dm["vegs"]) or (lm["vegs"] & dm["vegs"]):
            return False

        # [R4] Cero colisión de frutas entre tiempos del mismo día
        if (bm["fruits"] & lm["fruits"]) or (bm["fruits"] & dm["fruits"]) or (lm["fruits"] & dm["fruits"]):
            return False

        # [R6] Proteína de Comida != Proteína de Cena del mismo día
        if lm["prot"] == dm["prot"]:
            return False

        # [R6] No repetir proteína en comidas consecutivas ni cenas consecutivas
        if day_idx > 0:
            prev_b, prev_l, prev_d = assignment[day_idx - 1]
            if l_meta[prev_l]["prot"] == lm["prot"]:
                return False
            if d_meta[prev_d]["prot"] == dm["prot"]:
                return False

        # [R1] Banda cetogénica diaria (70-78% Grasa, 20-25% Proteína, <=5% Carbs)
        tot_f = bm["fat"] + lm["fat"] + dm["fat"]
        tot_p = bm["prot_g"] + lm["prot_g"] + dm["prot_g"]
        tot_c = bm["carbs"] + lm["carbs"] + dm["carbs"]
        kcal = tot_f * 9.0 + tot_p * 4.0 + tot_c * 4.0
        if kcal <= 0:
            return False
        f_pct = (tot_f * 9.0 / kcal) * 100.0
        p_pct = (tot_p * 4.0 / kcal) * 100.0
        c_pct = (tot_c * 4.0 / kcal) * 100.0
        if not (70.0 <= f_pct <= 78.0 and 20.0 <= p_pct <= 25.0 and c_pct <= 5.0):
            return False

        return True

    def backtrack(day_idx: int) -> bool:
        if day_idx == 7:
            return True
        for b_idx in range(7):
            b_i = (b_candidates_order[b_idx] + day_idx) % 7
            if used_b[b_i]:
                continue
            for l_idx in range(7):
                l_i = (l_candidates_order[l_idx] + day_idx * 2) % 7
                if used_l[l_i]:
                    continue
                for d_idx in range(7):
                    d_i = (d_candidates_order[d_idx] + day_idx * 3) % 7
                    if used_d[d_i]:
                        continue
                    if is_valid_day_triplet(day_idx, b_i, l_i, d_i):
                        used_b[b_i] = True
                        used_l[l_i] = True
                        used_d[d_i] = True
                        assignment.append((b_i, l_i, d_i))
                        if backtrack(day_idx + 1):
                            return True
                        assignment.pop()
                        used_b[b_i] = False
                        used_l[l_i] = False
                        used_d[d_i] = False
        return False

    if not backtrack(0):
        raise RuntimeError(f"No se encontró asignación válida por backtracking para la Semana {next_week_num}.")

    # Fechas de la semana solicitada (Semana 42 inició Domingo 2026-10-11)
    offset_days = (next_week_num - 42) * 7
    start_dt = date(2026, 10, 11) + timedelta(days=offset_days)
    end_dt = start_dt + timedelta(days=6)

    months_full = [
        "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
        "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
    ]
    months_short = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
    days_names = ["Domingo", "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"]

    start_d = f"{start_dt.day:02d}"
    end_d = f"{end_dt.day:02d}"
    start_m_full = months_full[start_dt.month - 1]
    end_m_full = months_full[end_dt.month - 1]
    end_y = end_dt.year

    if start_dt.month == end_dt.month:
        date_range_str = f"{start_d} al {end_d} de {start_m_full} de {end_y}"
    else:
        date_range_str = f"{start_d} de {start_m_full} al {end_d} de {end_m_full} de {end_y}"

    week_title = f"Semana {next_week_num} ({date_range_str})"
    week_iso_start = start_dt.isoformat()

    new_days = []
    for i in range(7):
        cur_dt = start_dt + timedelta(days=i)
        d_name = days_names[i]
        d_num = f"{cur_dt.day:02d}"
        m_short = months_short[cur_dt.month - 1]
        iso_date = cur_dt.isoformat()
        date_str = f"{d_num} {m_short}"

        b_i, l_i, d_i = assignment[i]
        day_meals = [
            copy.deepcopy(breakfasts[b_i]),
            copy.deepcopy(lunches[l_i]),
            copy.deepcopy(dinners[d_i]),
        ]

        # [R7] Garantizar cero menciones a días de la semana en notas/descripciones
        for m_obj in day_meals:
            for c_key in ("starter", "main", "side", "starter_recipe", "main_recipe", "side_recipe"):
                sub = m_obj.get(c_key)
                if isinstance(sub, dict):
                    for field in ("note", "sensory_description"):
                        if isinstance(sub.get(field), str):
                            sub[field] = WEEKDAY_NAMES_REGEX.sub("día", sub[field])

        new_days.append({
            "day": d_name,
            "day_num": d_num,
            "date_str": date_str,
            "iso_date": iso_date,
            "full_date_title": f"Menú Completo para el {d_name} {date_str}",
            "meals": day_meals,
        })

    generated_week = {
        "week_name": f"Semana {next_week_num}",
        "week_label": week_title,
        "week_start": week_iso_start,
        "date_range": date_range_str,
        "diners_count": int(base_week_data.get("diners_count", 6)),
        "days": new_days,
    }

    assert_zero_violations(
        generated_week,
        pantry_stock,
        farm_harvest,
        prev_week_data=prev_week_data,
        feedback_ledger=feedback_ledger,
    )
    return generated_week


