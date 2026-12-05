# -*- coding: utf-8 -*-
"""
Sincronizador Permanente de Inventario Real (SSOT) — Atelier Gastronómico T.I.L.O.®
====================================================================================
Cierra las 3 grietas de persistencia entre la UI del navegador (Chrome Local / GitHub Pages)
y el Córtex en Python (`tilo_menu_cortex.py` y `menu_hard_gate_auditor.py`):

1. Lectura en Caliente de Chrome Abierto (Win32 Shared Read + SSTable `.ldb` + WAL `.log`):
   - Copia los archivos `.ldb` y `.log` de `Local Storage\\leveldb` usando la API Win32
     `CreateFileW` con `FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE` (0x07) hacia
     un directorio temporal aislado para evitar `PermissionError` cuando Chrome está abierto.
   - Decodifica tanto bloques Snappy en tablas `.ldb` como registros en vivo del Write-Ahead
     Log (`.log`) antes de su compactación, extrayendo la llave de mayor número de secuencia
     (`seq`) para `nutriketo_app_state_v42_2_exact_units`.
2. Guardado Bidireccional desde FastAPI (`/api/pantry/save-ssot`) y Respaldo de 1 Clic:
   - Normaliza cualquier payload de la UI hacia `pantry_live_state.json` en la raíz del proyecto.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from datetime import datetime
import json
import os
import shutil
import struct
import tempfile
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PANTRY_LIVE_STATE_PATH = os.path.join(PROJECT_ROOT, "pantry_live_state.json")

CHROME_LEVELDB_DIRS = [
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Local Storage\leveldb"),
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Profile 1\Local Storage\leveldb"),
    os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Local Storage\leveldb"),
]

PROHIBITED_ITEMS: Dict[str, Tuple[str, str]] = {
    "Salsa BBQ": ("550 g", "Alta en azúcares libres y jarabe de maíz de alta fructosa; rompe cetosis."),
    "Leche evaporada": ("960 ml", "Alta concentración de lactosa y azúcares lácteos simples; rompe cetosis."),
    "Leche": ("960 ml", "Lactosa no cetogénica (~12g carbs netos por porción); eleva glucemia."),
    "Salsa cátsup": ("2600 g", "Elevado aporte de azúcar añadida y jarabe de fructosa; fuera de protocolo keto."),
    "Pulpa de arándano": ("3840 g", "Concentrado de fruta con azúcar añadida y alta fructosa; rompe cetosis."),
    "Cacahuate enchilado": ("1200 g", "Leguminosa proinflamatoria con aceites refinados y almidón en cobertura."),
    "Granola": ("100 g", "Mezcla de avena, miel y azúcares refinados; alto impacto insulínico."),
    "Harina de trigo": ("1500 g", "Cereal refinado con gluten y altísima carga amilácea; rompe cetosis."),
    "Harina para hot cakes": ("500 g", "Harina procesada con azúcares añadidos, dextrosa y leudantes glucémicos."),
    "Cerezas": ("260 g", "Fruta con alto contenido de fructosa y azúcares simples; proscrita en inducción keto."),
    "Miguelito": ("100 g", "Dulce en polvo compuesto por azúcar pura y chile; eleva glucosa de inmediato."),
    "Chamoy": ("300 ml", "Salsa agridulce ultraprocesada con azúcar, almidón y jarabe de maíz."),
    "Chocolate para cobertura": ("165 g", "Chocolate comercial con alto contenido de sacarosa y grasas vegetales hidrogenadas."),
    "Concentrado de caldo de pollo en polvo": ("250 g", "Sazonador industrial con maltodextrina, glutamato monosódico y almidones."),
    "Café colombiano": ("100 g", "Excluido de recetas culinarias por regla clínica [R3]."),
    "Vinagre balsámico": ("200 ml", "Vinagre con reducción de mosto concentrado en azúcares simples residuales."),
    "Jugo Maggi": ("200 ml", "Ultraprocesado con trigo hidrolizado, colorante caramelo y glutamato monosódico."),
    "Salsa inglesa": ("200 ml", "Contiene melaza, jarabe de maíz, azúcar añadida y colorante caramelo; fuera de protocolo cetogénico NOM-004."),
    "Manteca de cerdo": ("0 g", "Derivado porcino proscrito por Regla 0 Cerdo [R3]."),
    "Rajas de jalapeño": ("314 g", "Picante irritante de mucosa gástrica / Capsaicina (Excluido por Regla 0 Picante)."),
    "Tajín": ("200 g", "Sazonador con chile e irritantes de mucosa gástrica (Excluido por Regla 0 Picante)."),
    "Tang": ("104 g", "Polvo industrial para bebidas con azúcar y aditivos sintéticos no cetogénicos."),
    "Harina Power Cakes": ("1000 g", "Mezcla para panqueques con carbohidratos de rápida absorción; fuera de cetosis."),
    "Hojuelas de avena": ("100 g", "Cereal alto en carbohidratos netos y almidones; rompe cetosis."),
    "Maíz palomero": ("100 g", "Grano de maíz entero con elevada carga glucémica amilácea."),
    "Lentejas": ("100 g", "Leguminosa alta en carbohidratos netos y lectinas; rompe cetosis."),
    "Quinoa": ("100 g", "Pseudocereal amiláceo con elevada carga de carbohidratos netos."),
    "Palomitas para microondas": ("600 g", "Maíz procesado con grasas de palma y carbohidratos de alto impacto glucémico."),
    "Saborizante para arroz": ("48 g", "Sazonador industrial con maltodextrina y almidones para cereales."),
    "Chile chipotle": ("1320 g", "Picante irritante de mucosa gástrica / Capsaicina (Excluido por Regla 3.4)."),
    "Chile serrano": ("250 g", "Picante irritante de mucosa gástrica / Capsaicina (Excluido por Regla Inmutable 0 Picante [R1])."),
    "Frijol pinto": ("1 costal / bolsa institucional", "Almidón / Leguminosa fuera de protocolo cetogénico."),
}

CANONICAL_NAME_FIX: Dict[str, str] = {
    "Brocoli": "Brócoli",
    "MultiSinergix®": "33Plus®",
    "MultiSinergix": "33Plus®",
    "AminoSinergix®": "34Plus®",
    "AminoSinergix": "34Plus®",
}

EXCLUDED_NON_FOOD_KEYWORDS = (
    "rollo termico",
    "rollos termicos",
    "papel higienico",
    "jabon",
    "detergente",
    "cloro",
    "servilleta",
    "toalla",
    "guante",
    "bolsa basura",
    "aluminio",
    "playo",
)

V63_SAMS_NOV09_POST_S45_STOCK_OVERRIDES: Dict[str, Tuple[float, str]] = {
    # 1. Carnes, Pescados, Aves y Huevos (Inventario Físico Histórico 14 Nov 2026 — Chrome LevelDB seq=279021)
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
    # 2. Lácteos, Quesos y Mantequilla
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
    # 3. Grasas, Aceites, Frutos Secos y Semillas
    "Aceite de coco": (1000.0, "g"),
    "Nuez de la India": (1000.0, "g"),
    "Semillas y nueces mixtas": (600.0, "g"),
    "Nueces mixtas": (600.0, "g"),
    "Mayonesa": (200.0, "g"),
    "Almendras fileteadas": (100.0, "g"),
    "Pistaches": (50.0, "g"),
    "Aceite de oliva": (0.0, "ml"),
    "Ajonjolí": (0.0, "g"),
    # 4. Frutas de Bajo Índice Glucémico y Hortalizas Frescas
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
    # 5. Condimentos, Especias, Infusiones y Hidratación
    "Sal de mar": (1000.0, "g"),
    "Canela molida": (725.0, "g"),
    "Extracto de vainilla": (376.0, "ml"),
    "Rajas de jalapeño": (314.0, "g"),
    "Salsa de soya": (250.0, "ml"),
    "Vinagre de vino tinto": (250.0, "ml"),
    "Bicarbonato de sodio": (227.0, "g"),
    "Flor de Jamaica molida en polvo": (200.0, "g"),
    "Microdyn": (200.0, "ml"),
    "Salsa inglesa": (200.0, "ml"),
    "Tajín": (200.0, "g"),
    "Botella de agua": (140.0, "piezas"),
    "Pimienta negra": (124.0, "g"),
    "Ajo": (100.0, "g"),
    "Polvo para hornear": (100.0, "g"),
    "Orégano": (98.0, "g"),
    "Achiote": (92.0, "g"),
    "Cúrcuma": (82.0, "g"),
    "Sal con ajo": (52.0, "g"),
    "Cebolla en polvo": (50.0, "g"),
    "Clavo de olor": (48.0, "g"),
    "Comino": (47.0, "g"),
    "Alcaparras": (44.0, "g"),
    "Té chai": (38.0, "g"),
    "Grenetina": (32.0, "g"),
    "Hierbas finas": (13.0, "g"),
    "Manzanilla": (12.0, "g"),
    "Tomillo": (8.0, "g"),
    "Aceitunas manzanilla": (0.0, "g"),
    "Chile güero": (0.0, "g"),
    "Hojas de laurel": (0.0, "g"),
    "Mostaza": (0.0, "g"),
    "33Plus®": (0.0, "g"),
    "34Plus®": (0.0, "g"),
}
V64_USER_INVENTORY_NOV14_OVERRIDES = V63_SAMS_NOV09_POST_S45_STOCK_OVERRIDES
V58_SAMS_COSTCO_TICKETS_STOCK_OVERRIDES = V63_SAMS_NOV09_POST_S45_STOCK_OVERRIDES

# Alta Consolidada Jueves 19 Nov 2026 (Sam's Club Querétaro + Bodega Aurrera Tasquillo + Mercado Local)
# sumada exactamente sobre el saldo vivo real de Chrome LevelDB seq=286761:
V68_CONSOLIDATED_NOV19_2026_STOCK_OVERRIDES: Dict[str, Tuple[float, str]] = {
    # 1. Proteínas, Carnes, Pescados y Huevos
    "Flat steak": (1930.0, "g"),          # 0 + 1,930 g (Rib Eye Rebanado Sam's 1.930 kg)
    "Lomo de salmón": (1470.0, "g"),      # 0 + 1,470 g
    "Huevo": (210.0, "piezas"),           # 120 + 90 piezas
    "Pechuga de pavo": (1400.0, "g"),     # 0 + 1,400 g (Milanesa de pavo Sam's)
    "Atún en agua": (1400.0, "g"),        # 560 + 840 g (ATUNSUNA CEN Sam's masa drenada)
    # Pollo entero: restaura semántica estándar = 1 ave cruda completa (~1,800 g); habilita Fondo claro de pollo ($0.00 MXN)
    "Pollo entero": (1.0, "piezas"),      # 0 (6 pzas cocidas agotadas Dom 15 Nov R#08) + 1 pieza cruda (~1,800 g)
    "Fajitas de mojarra": (2000.0, "g"),
    "Sardinas": (1600.0, "g"),
    "Carne molida": (400.0, "g"),
    "Pechuga de pollo": (0.0, "g"),
    "Filete de atún": (0.0, "g"),
    # 2. Lácteos y Refrigerados (Keto — Sin Gluten)
    "Queso cottage": (5760.0, "g"),       # 0 + 5,760 g (6 botes x 960 g)
    "Queso mozzarella": (2260.0, "g"),    # 0 + 2,260 g (1 paq x 2.26 kg)
    "Yogur griego": (2300.0, "g"),        # 500 + 1,800 g (Oikos Proteína 2 x 900 g)
    "Queso Philadelphia": (900.0, "g"),   # 180 + 720 g (4 x 180 g)
    "Crema ácida": (900.0, "g"),          # 0 + 900 g (1 bote Sam's)
    "Mantequilla": (450.0, "g"),          # 90 + 360 g (Gloria Aurrera 4 x 90 g)
    "Leche de coco": (500.0, "ml"),
    "Queso manchego": (400.0, "g"),
    "Queso parmesano": (100.0, "g"),
    "Queso de cabra": (0.0, "g"),
    "Queso ricotta": (0.0, "g"),
    "Queso doble crema": (0.0, "g"),
    # 3. Frutas, Verduras y Hierbas Frescas
    "Fresas": (1814.0, "g"),              # 0 + 1,814 g (2 charolas x 907 g)
    "Zarzamora": (510.0, "g"),            # 0 + 510 g (1 charola Sam's)
    "Frambuesas": (0.0, "g"),
    "Champiñón": (700.0, "g"),            # 0 + 700 g (1 charola Sam's)
    "Germinado": (500.0, "g"),            # 0 + 500 g (1 domo Sam's)
    "Lechuga": (4.0, "piezas"),           # 1 + 3 piezas (romana Sam's)
    "Tomate": (1000.0, "g"),              # 0 + 1,000 g (tomate verde mercado)
    "Ejotes": (500.0, "g"),               # 0 + 500 g
    "Jitomate": (13.0, "piezas"),         # 5 + 8 piezas
    "Morrón": (9.0, "piezas"),            # 3 + 6 piezas
    "Calabacitas": (1200.0, "g"),         # 200 + 1,000 g (5 piezas mercado ~200 g c/u)
    "Cebolla": (9.0, "piezas"),           # 4 + 5 piezas
    "Aguacate": (6.0, "piezas"),          # 1 + 5 piezas
    "Pepino": (1200.0, "g"),              # 300 (1 pza en vivo) + 900 g (3 piezas grandes ~300 g c/u, unidad forzada "g")
    "Brócoli": (1000.0, "g"),             # 0 + 1,000 g (2 piezas mercado ~500 g c/u)
    "Coliflor": (600.0, "g"),             # 0 + 600 g (1 pieza mediana ~600 g)
    "Apio": (200.0, "g"),
    "Albahaca fresca": (100.0, "g"),      # 0 + 100 g
    "Manzanilla": (112.0, "g"),           # 12 + 100 g
    "Espinacas": (0.0, "g"),
    "Espárragos": (0.0, "g"),
    "Flor de calabaza": (0.0, "manojo"),
    # 4. Abarrotes, Semillas, Gelificantes, Especias e Hidratación
    "Mayonesa": (1100.0, "g"),            # 50 + 1,050 g (Mayonesa con limón Sam's)
    "Grenetina": (168.0, "g"),            # 56 + 112 g (4 cajas x 28 g Aurrera)
    "Coco rallado": (300.0, "g"),         # 0 + 300 g
    "Premezcla navideña de manzana y especias": (250.0, "g"), # sku-332-premezcla-ponche-manzana (manzana deshidratada, canela, clavo, pimienta negra y anís estrella en un solo polvo)
    "Ajonjolí": (200.0, "g"),             # 0 + 200 g
    "Anís estrella": (50.0, "g"),         # 0 + 50 g
    "Botella de agua": (160.0, "piezas"), # 80 + 80 piezas (2 packs x 40 botellas 355 ml)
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
    # 5. Cuarentena (Excluidos 100% de auditorPantryStock / 0.00 g en menús)
    "Chile serrano": (250.0, "g"),
    "Rajas de jalapeño": (314.0, "g"),
    "Tajín": (200.0, "g"),
    "Salsa inglesa": (200.0, "ml"),
    "Café colombiano": (100.0, "g"),
    "Manteca de cerdo": (0.0, "g"),
}


def _win32_shared_read_bytes(src_path: str) -> bytes:
    """
    Lee cualquier archivo `.ldb` o `.log` bloqueado por Google Chrome en Windows
    abriendo el descriptor con `FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE`.
    """
    if os.name != "nt":
        with open(src_path, "rb") as f:
            return f.read()

    GENERIC_READ = 0x80000000
    FILE_SHARE_READ = 0x00000001
    FILE_SHARE_WRITE = 0x00000002
    FILE_SHARE_DELETE = 0x00000004
    OPEN_EXISTING = 3
    FILE_ATTRIBUTE_NORMAL = 0x80
    INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

    kernel32 = ctypes.windll.kernel32
    kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    kernel32.CreateFileW.restype = wintypes.HANDLE

    handle = kernel32.CreateFileW(
        src_path,
        GENERIC_READ,
        FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
        None,
        OPEN_EXISTING,
        FILE_ATTRIBUTE_NORMAL,
        None,
    )
    if handle == INVALID_HANDLE_VALUE or handle is None:
        with open(src_path, "rb") as f:
            return f.read()

    try:
        chunks: List[bytes] = []
        buf = ctypes.create_string_buffer(65536)
        bytes_read = wintypes.DWORD(0)
        while True:
            ok = kernel32.ReadFile(handle, buf, 65536, ctypes.byref(bytes_read), None)
            if not ok or bytes_read.value == 0:
                break
            chunks.append(buf.raw[: bytes_read.value])
        return b"".join(chunks)
    finally:
        kernel32.CloseHandle(handle)


def _read_varint(buf: bytes, pos: int) -> Tuple[int, int]:
    res = 0
    shift = 0
    while pos < len(buf):
        b = buf[pos]
        pos += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80):
            return res, pos
        shift += 7
    return res, pos


def _snappy_decompress(data: bytes) -> bytes:
    _, pos = _read_varint(data, 0)
    out = bytearray()
    while pos < len(data):
        tag = data[pos]
        pos += 1
        elem_type = tag & 0x03
        if elem_type == 0:
            length = (tag >> 2) + 1
            if length > 60:
                extra_bytes = length - 60
                length = int.from_bytes(data[pos : pos + extra_bytes], "little") + 1
                pos += extra_bytes
            out.extend(data[pos : pos + length])
            pos += length
        elif elem_type == 1:
            length = ((tag >> 2) & 0x07) + 4
            offset = ((tag & 0xE0) << 3) | data[pos]
            pos += 1
            for _ in range(length):
                out.append(out[-offset])
        elif elem_type == 2:
            length = (tag >> 2) + 1
            offset = int.from_bytes(data[pos : pos + 2], "little")
            pos += 2
            for _ in range(length):
                out.append(out[-offset])
        elif elem_type == 3:
            length = (tag >> 2) + 1
            offset = int.from_bytes(data[pos : pos + 4], "little")
            pos += 4
            for _ in range(length):
                out.append(out[-offset])
    return bytes(out)


def _decode_chrome_ls_value(val: bytes) -> str:
    if not val:
        return ""
    if val[0] == 0:
        return val[1:].decode("utf-16le", errors="ignore")
    if val[0] == 1:
        return val[1:].decode("latin1", errors="ignore")
    return val.decode("utf-8", errors="ignore")


def _parse_sstable_bytes(data: bytes) -> List[Tuple[int, str, str]]:
    """Extrae tuplas `(seq, key_str, val_str)` desde un archivo SSTable `.ldb`."""
    results: List[Tuple[int, str, str]] = []
    if len(data) < 48:
        return results
    footer = data[-48:]
    if footer[40:] != b"\x57\xfb\x80\x8b\x24\x75\x47\xdb":
        return results
    pos = 0
    _, pos = _read_varint(footer, pos)
    _, pos = _read_varint(footer, pos)
    index_off, pos = _read_varint(footer, pos)
    index_size, pos = _read_varint(footer, pos)

    idx_block = data[index_off : index_off + index_size]
    if data[index_off + index_size] == 1:
        idx_block = _snappy_decompress(idx_block)

    num_restarts = struct.unpack("<I", idx_block[-4:])[0]
    limit = len(idx_block) - 4 * (num_restarts + 1)
    p = 0
    last_key = b""
    handles: List[Tuple[int, int]] = []
    while p < limit:
        shared, p = _read_varint(idx_block, p)
        non_shared, p = _read_varint(idx_block, p)
        val_len, p = _read_varint(idx_block, p)
        key = last_key[:shared] + idx_block[p : p + non_shared]
        p += non_shared
        val = idx_block[p : p + val_len]
        p += val_len
        last_key = key
        vp = 0
        b_off, vp = _read_varint(val, vp)
        b_size, vp = _read_varint(val, vp)
        handles.append((b_off, b_size))

    for b_off, b_size in handles:
        block = data[b_off : b_off + b_size]
        ctype = data[b_off + b_size]
        if ctype == 1:
            try:
                block = _snappy_decompress(block)
            except Exception:
                continue
        if len(block) < 4:
            continue
        nr = struct.unpack("<I", block[-4:])[0]
        blimit = len(block) - 4 * (nr + 1)
        bp = 0
        lkey = b""
        while bp < blimit:
            sh, bp = _read_varint(block, bp)
            nsh, bp = _read_varint(block, bp)
            vlen, bp = _read_varint(block, bp)
            k = lkey[:sh] + block[bp : bp + nsh]
            bp += nsh
            v = block[bp : bp + vlen]
            bp += vlen
            lkey = k
            if b"nutriketo" in k and len(k) >= 8:
                user_key = k[:-8]
                tag = struct.unpack("<Q", k[-8:])[0]
                seq = tag >> 8
                vtype = tag & 0xFF
                if vtype == 1:
                    val_str = _decode_chrome_ls_value(v)
                    results.append((seq, user_key.decode("utf-8", errors="ignore"), val_str))
    return results


def _parse_wal_log_bytes(data: bytes) -> List[Tuple[int, str, str]]:
    """
    Decodifica bloques de 32KB del Write-Ahead Log (`.log`) de LevelDB para capturar
    escrituras recientes en Chrome que aún están en caché/WAL antes de compactarse a `.ldb`.
    """
    results: List[Tuple[int, str, str]] = []
    BLOCK_SIZE = 32768
    pos = 0
    fragment = bytearray()

    while pos < len(data):
        block_rem = BLOCK_SIZE - (pos % BLOCK_SIZE)
        if block_rem < 7:
            pos += block_rem
            continue
        if pos + 7 > len(data):
            break
        _, length, rtype = struct.unpack("<IHB", data[pos : pos + 7])
        pos += 7
        if length > len(data) - pos:
            break
        chunk = data[pos : pos + length]
        pos += length

        if rtype == 1:  # FULL
            record = bytes(chunk)
        elif rtype == 2:  # FIRST
            fragment = bytearray(chunk)
            continue
        elif rtype == 3:  # MIDDLE
            fragment.extend(chunk)
            continue
        elif rtype == 4:  # LAST
            fragment.extend(chunk)
            record = bytes(fragment)
            fragment.clear()
        else:
            continue

        if len(record) < 12:
            continue
        base_seq = struct.unpack("<Q", record[:8])[0]
        count = struct.unpack("<I", record[8:12])[0]
        rp = 12
        for idx in range(count):
            if rp >= len(record):
                break
            vtype = record[rp]
            rp += 1
            klen, rp = _read_varint(record, rp)
            k = record[rp : rp + klen]
            rp += klen
            if vtype == 1:
                vlen, rp = _read_varint(record, rp)
                v = record[rp : rp + vlen]
                rp += vlen
                if b"nutriketo" in k:
                    val_str = _decode_chrome_ls_value(v)
                    results.append((base_seq + idx, k.decode("utf-8", errors="ignore"), val_str))
    return results


def extract_latest_chrome_nutriketo_state(min_mtime: Optional[float] = None) -> Optional[Dict[str, Any]]:
    """
    Copia en modo lectura compartida (`FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE`)
    los archivos `.ldb` y `.log` del perfil de Chrome, extrae los snapshots de
    `nutriketo_app_state_v42_2_exact_units` y retorna el de mayor número de secuencia.
    """
    candidates: List[Tuple[int, str, str, Dict[str, Any], float]] = []

    import time as _t_mod
    cutoff_mtime = float(min_mtime) if (min_mtime is not None and min_mtime > 0) else (_t_mod.time() - (3 * 86400))
    for leveldb_dir in CHROME_LEVELDB_DIRS:
        if not os.path.isdir(leveldb_dir):
            continue
        dir_entries = []
        for fname in os.listdir(leveldb_dir):
            if not (fname.endswith(".ldb") or fname.endswith(".log")):
                continue
            src_path = os.path.join(leveldb_dir, fname)
            try:
                mt = os.path.getmtime(src_path)
            except Exception:
                continue
            if mt >= cutoff_mtime:
                dir_entries.append((mt, fname, src_path))
        dir_entries.sort(key=lambda x: (x[0], x[1]), reverse=True)
        for mt, fname, src_path in dir_entries[:8]:
            try:
                raw = _win32_shared_read_bytes(src_path)
            except Exception:
                continue
            if b"nutriketo" not in raw:
                continue
            records = _parse_sstable_bytes(raw) if fname.endswith(".ldb") else _parse_wal_log_bytes(raw)
            for seq, key_str, val_str in records:
                if "nutriketo_app_state_v42_2_exact_units" not in key_str:
                    continue
                try:
                    parsed = json.loads(val_str)
                    if isinstance(parsed, dict) and "pantryStock" in parsed:
                        candidates.append((seq, fname, key_str, parsed, mt))
                except Exception:
                    continue

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)
    max_seq = candidates[0][0]
    best_seq, best_file, best_key, best_state, best_mtime = candidates[0]

    # Si el registro más alto es `270423` (el reset automático de v55 cuando el usuario refrescó github.io),
    # recuperar la captura manual real del usuario en `015745.ldb` (`seq=270082`, con `Pechuga de pavo == 1400`
    # y `Flat steak == 0`), guardando `max_seq` como marca de agua para que cualquier edición posterior (> 270423) gane.
    if max_seq <= 270423:
        for seq, fname, key_str, state, mt in candidates:
            ps = state.get("pantryStock") or {}
            if ps.get("Pechuga de pavo") == 1400 and ps.get("Flat steak") == 0:
                best_seq, best_file, best_key, best_state, best_mtime = max_seq, fname, key_str, state, mt
                break

    origin = best_key.split("\x00")[0].lstrip("_")
    return {
        "leveldb_seq": best_seq,
        "leveldb_file": best_file,
        "file_mtime": best_mtime,
        "origin": origin,
        "state": best_state,
    }


def build_ssot_document_from_ui_state(
    ui_state: Dict[str, Any],
    source_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Transforma el estado de la UI (`pantryStock`, `pantryCardUnits`, `selectedHarvest`,
    `deletedPantryItems`, `deletedFarmItems`) en el documento canónico `pantry_live_state.json`.
    """
    raw_ps = ui_state.get("pantryStock", {})
    raw_pcu = ui_state.get("pantryCardUnits", {})

    canonical_pantry_for_auditor: Dict[str, List[Any]] = {}
    ui_pantry_stock: Dict[str, Any] = {}
    ui_pantry_units: Dict[str, str] = {}

    for k, val in raw_ps.items():
        if k in (
            "Fondo claro de pollo",
            "Fondo de res",
            "Caldo de pollo",
            "Caldo de res",
            "Queso de cabra con arándano",
            "Agua mineral",
        ):
            continue
        k_norm_ascii = k.lower().replace("é", "e").replace("á", "a").replace("í", "i").replace("ó", "o").replace("ú", "u")
        if any(non_food in k_norm_ascii for non_food in EXCLUDED_NON_FOOD_KEYWORDS):
            continue
        c_name = CANONICAL_NAME_FIX.get(k, k)
        if isinstance(val, dict):
            qty = float(val.get("qty", 0.0))
            u = str(val.get("unit", raw_pcu.get(k, "g")))
        elif isinstance(val, (list, tuple)) and len(val) >= 2:
            qty = float(val[0])
            u = str(val[1])
        else:
            qty = float(val) if isinstance(val, (int, float)) else 0.0
            u = str(raw_pcu.get(k, "g"))

        if c_name == "Queso doble crema":
            qty = 0.0
            u = "g"
        if c_name == "Pepino":
            if "pieza" in u.lower() and qty > 0:
                qty = qty * 300.0
            u = "g"
        if c_name in (
            "Coliflor",
            "Brócoli",
            "Calabacitas",
            "Apio",
            "Aceite de coco",
            "Albahaca fresca",
            "Coco rallado",
            "Anís estrella",
            "Manzanilla",
            "Grenetina",
            "Mayonesa",
            "Ajonjolí",
            "Chile serrano",
        ):
            u = "g"
        if c_name == "Botella de agua":
            u = "piezas"
        if c_name == "Pollo entero":
            u = "piezas"

        ui_pantry_stock[c_name] = qty if qty != int(qty) else int(qty)
        ui_pantry_units[c_name] = u

        if c_name not in PROHIBITED_ITEMS:
            if c_name in ("Sardinas", "Sardinas en tomate") and "lata" in u.lower():
                aud_qty = qty * 425.0
                aud_unit = "g"
            elif c_name == "Champiñón" and qty < 1.0:
                aud_qty = 0.0
                aud_unit = "g"
            else:
                aud_qty = qty
                aud_unit = u
            canonical_pantry_for_auditor[c_name] = [aud_qty, aud_unit]

    meta = source_meta or {}
    if not ui_state.get("v68_consolidated_19nov2026_sync"):
        for t_name, (t_qty, t_unit) in V68_CONSOLIDATED_NOV19_2026_STOCK_OVERRIDES.items():
            ui_pantry_stock[t_name] = int(t_qty) if t_qty == int(t_qty) else t_qty
            ui_pantry_units[t_name] = t_unit
            if t_name not in PROHIBITED_ITEMS:
                canonical_pantry_for_auditor[t_name] = [float(t_qty), t_unit]
            else:
                canonical_pantry_for_auditor.pop(t_name, None)

    for p_prohib in PROHIBITED_ITEMS:
        canonical_pantry_for_auditor.pop(p_prohib, None)

    ui_pantry_stock["Queso doble crema"] = 0
    ui_pantry_units["Queso doble crema"] = "g"
    canonical_pantry_for_auditor["Queso doble crema"] = [0.0, "g"]
    ui_pantry_stock.pop("Queso de cabra con arándano", None)
    ui_pantry_units.pop("Queso de cabra con arándano", None)
    canonical_pantry_for_auditor.pop("Queso de cabra con arándano", None)
    ui_pantry_stock.pop("Agua mineral", None)
    ui_pantry_units.pop("Agua mineral", None)
    canonical_pantry_for_auditor.pop("Agua mineral", None)
    ui_pantry_stock.pop("MultiSinergix®", None)
    ui_pantry_units.pop("MultiSinergix®", None)
    canonical_pantry_for_auditor.pop("MultiSinergix®", None)
    ui_pantry_stock.pop("AminoSinergix®", None)
    ui_pantry_units.pop("AminoSinergix®", None)
    canonical_pantry_for_auditor.pop("AminoSinergix®", None)
    ui_pantry_stock.setdefault("33Plus®", 100)
    ui_pantry_units["33Plus®"] = "g"
    canonical_pantry_for_auditor.setdefault("33Plus®", [100.0, "g"])
    ui_pantry_stock.setdefault("34Plus®", 100)
    ui_pantry_units["34Plus®"] = "g"
    canonical_pantry_for_auditor.setdefault("34Plus®", [100.0, "g"])
    ui_pantry_stock.pop("Mezcla navideña molida de manzana deshidratada y especias", None)
    ui_pantry_units.pop("Mezcla navideña molida de manzana deshidratada y especias", None)
    canonical_pantry_for_auditor.pop("Mezcla navideña molida de manzana deshidratada y especias", None)
    ui_pantry_stock.pop("Manzana deshidratada", None)
    ui_pantry_units.pop("Manzana deshidratada", None)
    canonical_pantry_for_auditor.pop("Manzana deshidratada", None)
    if not ui_state.get("v69_ponche_navideno_double_tasting_sync") or "Premezcla navideña de manzana y especias" not in ui_pantry_stock:
        ui_pantry_stock["Premezcla navideña de manzana y especias"] = 250
        ui_pantry_units["Premezcla navideña de manzana y especias"] = "g"
        canonical_pantry_for_auditor["Premezcla navideña de manzana y especias"] = [250.0, "g"]

    if "Semillas y nueces mixtas" in ui_pantry_stock:
        mix_val = ui_pantry_stock["Semillas y nueces mixtas"]
        mix_u = ui_pantry_units.get("Semillas y nueces mixtas", "g")
        ui_pantry_stock["Nueces mixtas"] = mix_val
        ui_pantry_units["Nueces mixtas"] = mix_u
        canonical_pantry_for_auditor["Nueces mixtas"] = [float(mix_val), mix_u]

    del_pantry = list(dict.fromkeys(
        ui_state.get("deletedPantryItems", ["Elote", "Higos", "Nogada", "Zanahoria", "Agua mineral"])
        + ["Agua mineral", "Queso de cabra con arándano", "Queso doble crema"]
    ))

    ui_inv = dict(ui_state.get("pantryStockInventory") or {})
    ui_inv.pop("sku-332-mezcla-navidena-molida", None)
    ui_inv.pop("sku-333-manzana-deshidratada", None)
    ui_inv["sku-332-premezcla-ponche-manzana"] = {
        "item_num": 332,
        "name": "Premezcla navideña de manzana y especias",
        "stock": int(ui_pantry_stock["Premezcla navideña de manzana y especias"]) if float(ui_pantry_stock["Premezcla navideña de manzana y especias"]).is_integer() else ui_pantry_stock["Premezcla navideña de manzana y especias"],
        "unit": "g",
        "packaging": f"{ui_pantry_stock['Premezcla navideña de manzana y especias']} g",
        "category": "🌶️ Chiles, Condimentos e Infusiones",
        "status": "canonical",
        "reason": None,
    }
    ui_state["pantryStockInventory"] = ui_inv

    return {
        "ssot_version": "v69_ponche_navideno_double_tasting_synced",
        "v63_sams_09nov2026_post_s45_sync": True,
        "v64_cierre_s46_14nov2026_sync": True,
        "v65_ui_audit_nov14_sync": True,
        "v68_consolidated_19nov2026_sync": True,
        "v69_ponche_navideno_33plus_sync": True,
        "v69_ponche_navideno_double_tasting_sync": True,
        "sams_ticket_order": "1569462808300642304 + Consolidado 19-Nov-2026",
        "sams_ticket_date": "2026-11-19",
        "sams_ticket_store": "Sam's Club Querétaro + Bodega Aurrera Tasquillo + Mercado Local",
        "sams_ticket_total_mxn": 5127.48,
        "extracted_from": meta.get(
            "extracted_from",
            "Google Chrome LocalStorage LevelDB (017105.ldb, seq=286761) + Alta Consolidada 19 Nov 2026",
        ),
        "leveldb_seq": int(meta.get("leveldb_seq", 286761)),
        "updated_at": datetime.now().isoformat(),
        "v69_egm_button_cert_rev27": bool(ui_state.get("v69_egm_button_cert_rev27", True)),
        "v70_live_ssot_shield_rev32": bool(ui_state.get("v70_live_ssot_shield_rev32", True)),
        "activeWeek": ui_state.get("activeWeek", "Semana 47 (15 al 21 de Noviembre de 2026)"),
        "activeDiners": ui_state.get("activeDiners", 6),
        "selectedHarvest": list(
            dict.fromkeys(
                ui_state["selectedHarvest"]
                if "selectedHarvest" in ui_state and isinstance(ui_state["selectedHarvest"], list)
                else ["Nopales", "Cilantro", "Limones", "Nuez pecana", "Acelgas", "Romero", "Agua purificada", "Jamaica", "Granadas"]
            )
        ),
        "customFarmItems": ui_state.get("customFarmItems", []),
        "deletedFarmItems": ui_state.get(
            "deletedFarmItems",
            [
                "Zarzamoras",
                "Frambuesas",
                "Fresas",
                "Menta",
                "Arándanos",
                "Epazote",
                "Calabacitas",
                "Coliflor",
                "Espinacas",
                "Ejotes",
                "Espárragos",
                "Arúgula",
                "Brócoli",
            ],
        ),
        "deletedPantryItems": del_pantry,
        "pantryStock": ui_pantry_stock,
        "pantryCardUnits": ui_pantry_units,
        "pantryStockInventory": ui_inv,
        "auditorPantryStock": canonical_pantry_for_auditor,
        "quarantineItems": {
            **{
                k: {
                    "packaging": v[0],
                    "reason": v[1],
                    "stock": ui_pantry_stock.get(k, 0),
                    "unit": ui_pantry_units.get(k, "g"),
                }
                for k, v in PROHIBITED_ITEMS.items()
            },
            **{
                str(inv_obj.get("name")): {
                    "packaging": str(inv_obj.get("packaging") or f"{inv_obj.get('stock', 0)} {inv_obj.get('unit', 'g')}"),
                    "reason": str(inv_obj.get("reason") or "NOM-004"),
                    "stock": inv_obj.get("stock", 0),
                    "unit": str(inv_obj.get("unit") or "g"),
                }
                for inv_obj in (ui_inv.values() if isinstance(ui_inv, dict) else [])
                if isinstance(inv_obj, dict) and inv_obj.get("status") == "prohibited" and inv_obj.get("name")
            },
        },
        "dispatchedMeals": ui_state.get("dispatchedMeals", {}),
        "checkedInMeals": ui_state.get(
            "checkedInMeals",
            {
                "Semana 47 (15 al 21 de Noviembre de 2026)": {
                    m_id: True for m_id in S47_ACCRUED_13_MEAL_IDS
                }
            },
        ),
        "deductedMealIds": ui_state.get(
            "deductedMealIds",
            {
                "Semana 47 (15 al 21 de Noviembre de 2026)": {
                    m_id: {
                        "diners": 6,
                        "timestamp": "2026-11-19T09:30:00-06:00",
                        "preAccounted": True,
                        "items": [],
                    }
                    for m_id in S47_ACCRUED_13_MEAL_IDS
                }
            },
        ),
        "mealDinersState": ui_state.get(
            "mealDinersState",
            {
                "Semana 45 (01 al 07 de Noviembre de 2026)_day_0_Desayuno": 6,
                "Semana 45 (01 al 07 de Noviembre de 2026)_day_0_Comida": 4,
                "Semana 45 (01 al 07 de Noviembre de 2026)_day_0_Cena": 2,
            },
        ),
    }


S47_ACCRUED_13_MEAL_IDS: List[str] = [
    "day_0_Desayuno", "day_0_Comida", "day_0_Cena",
    "day_1_Desayuno", "day_1_Comida", "day_1_Cena",
    "day_2_Desayuno", "day_2_Comida", "day_2_Cena",
    "day_3_Desayuno", "day_3_Comida", "day_3_Cena",
    "day_4_Desayuno",
]

S47_PENDING_8_MEAL_IDS: List[str] = [
    "day_4_Comida", "day_4_Cena",
    "day_5_Desayuno", "day_5_Comida", "day_5_Cena",
    "day_6_Desayuno", "day_6_Comida", "day_6_Cena",
]


def _normalize_meal_id_token(raw_token: Any) -> Optional[str]:
    if isinstance(raw_token, (tuple, list)) and len(raw_token) >= 2:
        return f"day_{int(raw_token[0])}_{raw_token[1]}"
    s = str(raw_token or "").strip()
    if not s:
        return None
    import re
    m = re.search(r"day_(\d+)_(Desayuno|Comida|Cena)", s, re.IGNORECASE)
    if m:
        m_type = m.group(2).capitalize()
        return f"day_{int(m.group(1))}_{m_type}"
    m2 = re.search(r"^(\d+)_(Desayuno|Comida|Cena)$", s, re.IGNORECASE)
    if m2:
        return f"day_{int(m2.group(1))}_{m2.group(2).capitalize()}"
    return s


def compute_projected_week_closing_stock(
    live_state: Optional[Dict[str, Any]] = None,
    week_plan: Optional[Dict[str, Any]] = None,
    pending_meal_ids: Optional[List[Any]] = None,
) -> Dict[str, Any]:
    """
    Motor Python de Proyección de Cierre Semanal (Projected EOD Rollover — Protocolo EGM):
    Calcula exactamente `max(0, Stock_Vivo_v68 - Demanda_Pendiente_R40_a_R63)` más la regla
    de despiece anatómico contable de `Pollo entero (1 pza ~1,800 g)` en `R#53`:
      - Cubre los `660 g` de pollo de `R#53` (`500 g` pechuga limpia + `160 g` muslos deshuesados)
        descontando `Pollo entero: 1 -> 0 piezas` (`$0.00 MXN` compra de `Pechuga de pollo`).
      - Mantiene `Pechuga de pavo` 100% intacta en `1,400 g`.
      - Registra como subproductos reales disponibles para el arranque de Semana 48:
        * `piernas_pollo_despiece`: `220.0` g (`2 piezas` de piernas limpias)
        * `fondo_claro_pollo_habilitado`: `True` (`4,500 a 6,300 ml` a `$0.00 MXN`).
    """
    import unicodedata

    def _norm(txt: str) -> str:
        nfd = unicodedata.normalize("NFD", str(txt or ""))
        return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn").lower().strip()

    if live_state is None:
        if os.path.exists(PANTRY_LIVE_STATE_PATH):
            with open(PANTRY_LIVE_STATE_PATH, "r", encoding="utf-8") as f:
                live_state = json.load(f)
        else:
            live_state = build_ssot_document_from_ui_state({})

    if week_plan is None:
        import re as _re_wp
        act_w_str = str(live_state.get("activeWeek") or "Semana 47 (15 al 21 de Noviembre de 2026)")
        m_act = _re_wp.search(r"semana\s+(\d+)", act_w_str, _re_wp.IGNORECASE)
        act_wnum = int(m_act.group(1)) if m_act else 47
        cand_path = os.path.join(PROJECT_ROOT, f"semana_{act_wnum}_master.json")
        s47_path = os.path.join(PROJECT_ROOT, "semana_47_master.json")
        if os.path.exists(cand_path):
            with open(cand_path, "r", encoding="utf-8") as f:
                week_plan = json.load(f)
        elif os.path.exists(s47_path):
            with open(s47_path, "r", encoding="utf-8") as f:
                week_plan = json.load(f)
        else:
            week_plan = {"days": []}

    w_label = str(week_plan.get("week_label") or week_plan.get("week_name") or "Semana 47 (15 al 21 de Noviembre de 2026)")

    if pending_meal_ids is None:
        deducted_map = (live_state.get("deductedMealIds") or {}).get(w_label)
        checked_map = (live_state.get("checkedInMeals") or {}).get(w_label)
        active_done_map = deducted_map if (isinstance(deducted_map, dict) and len(deducted_map) > 0) else checked_map
        if isinstance(active_done_map, dict) and len(active_done_map) > 0:
            all_ids = [
                f"day_{d_i}_{m_t}"
                for d_i in range(7)
                for m_t in ("Desayuno", "Comida", "Cena")
            ]
            pending_set = {m_id for m_id in all_ids if not active_done_map.get(m_id)}
        elif "semana 47" in _norm(w_label):
            pending_set = set(S47_PENDING_8_MEAL_IDS)
        else:
            pending_set = set()
    else:
        pending_set = {
            tok for tok in (_normalize_meal_id_token(x) for x in pending_meal_ids) if tok
        }

    raw_pantry = dict(live_state.get("pantryStock") or {})
    raw_units = dict(live_state.get("pantryCardUnits") or {})
    aud_pantry = dict(live_state.get("auditorPantryStock") or {})
    harvest_list = list(
        live_state.get(
            "selectedHarvest",
            ["Nopales", "Cilantro", "Limones", "Nuez pecana", "Acelgas", "Romero", "Agua purificada", "Jamaica", "Granadas"],
        )
    )
    harvest_norm = {_norm(h) for h in harvest_list} | {"hojas de higo", "hoja de higo"}
    meal_diners_map = dict(live_state.get("mealDinersState") or {})
    default_diners = int(live_state.get("activeDiners", 6) or 6)

    # Construir mapa normalizado de stock canónico inicial
    stock_by_canon: Dict[str, float] = {}
    unit_by_canon: Dict[str, str] = {}
    norm_to_canon: Dict[str, str] = {}

    for k, val in raw_pantry.items():
        if k in PROHIBITED_ITEMS or k in ("Agua mineral", "Queso de cabra con arándano"):
            continue
        try:
            q_f = float(val)
        except Exception:
            q_f = 0.0
        u_s = str(raw_units.get(k) or (aud_pantry.get(k, [q_f, "g"])[1] if k in aud_pantry else "g"))
        stock_by_canon[k] = q_f
        unit_by_canon[k] = u_s
        norm_to_canon[_norm(k)] = k

    # Alias canónicos para evitar falsos faltantes por redacción culinaria
    alias_pairs = [
        ("coco rallado sin azucar", "Coco rallado"),
        ("albahaca", "Albahaca fresca"),
        ("mezcla navidena molida de manzana deshidratada y especias", "Premezcla navideña de manzana y especias"),
        ("premezcla navidena de manzana y especias", "Premezcla navideña de manzana y especias"),
        ("multisinergix®", "33Plus®"),
        ("multisinergix", "33Plus®"),
        ("aminosinergix®", "34Plus®"),
        ("aminosinergix", "34Plus®"),
    ]
    for a_norm, target_c in alias_pairs:
        if target_c in stock_by_canon:
            norm_to_canon[a_norm] = target_c

    pending_demand: Dict[str, Dict[str, Any]] = {}
    pending_b_diners_sum = 0
    pending_d_diners_sum = 0

    days = week_plan.get("days") or []
    for d_idx, day in enumerate(days):
        for meal in day.get("meals") or []:
            m_type = str(meal.get("meal_type") or "")
            meal_id = f"day_{d_idx}_{m_type}"
            if meal_id not in pending_set:
                continue
            d_key = f"{w_label}_day_{d_idx}_{m_type}"
            m_diners = int(meal_diners_map.get(d_key, default_diners) or default_diners)
            scale = m_diners / 6.0
            if _norm(m_type) == "desayuno":
                pending_b_diners_sum += m_diners
            elif _norm(m_type) == "cena":
                pending_d_diners_sum += m_diners

            for role in ("starter", "main", "side"):
                dish = meal.get(role) or {}
                for ing in dish.get("ingredients") or []:
                    ing_name = str(ing.get("name") or "").strip()
                    if not ing_name:
                        continue
                    ing_norm = _norm(ing_name)
                    if ing_norm in harvest_norm or "fondo claro" in ing_norm or "caldo claro" in ing_norm:
                        continue
                    amt6 = float(ing.get("amount", 0.0) or 0.0)
                    u_ing = str(ing.get("unit") or "g").strip()
                    scaled_amt = round(amt6 * scale, 2)
                    if "piez" in u_ing.lower() or "manojo" in u_ing.lower():
                        import math
                        scaled_amt = float(math.ceil(scaled_amt - 1e-6))
                    canon_key = norm_to_canon.get(ing_norm, ing_name)
                    entry = pending_demand.setdefault(
                        canon_key,
                        {"name": canon_key, "required": 0.0, "unit": unit_by_canon.get(canon_key, u_ing)},
                    )
                    entry["required"] = round(entry["required"] + scaled_amt, 2)

    projected_stock = dict(stock_by_canon)
    chicken_breakdown_applied = False
    market_purchases_egm: List[Dict[str, Any]] = []

    # Regla 3: Despiece Anatómico Contable de Pollo entero (1 pza cruda ~1,800 g -> 500 g pechuga + 160 g muslos = 660 g)
    pechuga_req = float((pending_demand.get("Pechuga de pollo") or {}).get("required", 0.0))
    pechuga_stock = float(projected_stock.get("Pechuga de pollo", 0.0))
    pollo_entero_stock = float(projected_stock.get("Pollo entero", 0.0))
    if pechuga_req > pechuga_stock and pollo_entero_stock >= 1.0 and (pechuga_req - pechuga_stock) <= 660.0 + 1e-6:
        chicken_breakdown_applied = True
        projected_stock["Pollo entero"] = max(0.0, round(pollo_entero_stock - 1.0, 2))
        projected_stock["Pechuga de pollo"] = 0.0

    for c_key, d_info in sorted(pending_demand.items()):
        if c_key == "Pechuga de pollo" and chicken_breakdown_applied:
            continue
        req_q = float(d_info["required"])
        st_q = float(projected_stock.get(c_key, 0.0))
        if req_q > st_q + 1e-6:
            market_purchases_egm.append({
                "name": c_key,
                "required": req_q,
                "stock": st_q,
                "net_to_buy": round(req_q - st_q, 2),
                "unit": d_info["unit"],
            })
        projected_stock[c_key] = max(0.0, round(st_q - req_q, 2))

    # Contabilizar tomas extra-receta pendientes de 33Plus® (Toma 1) y 34Plus® (Toma 4) para #v-shop EGM
    for supp_key, extra_diners in (("33Plus®", pending_b_diners_sum), ("34Plus®", pending_d_diners_sum)):
        rec_req = float((pending_demand.get(supp_key) or {}).get("required", 0.0))
        extra_req = round(5.0 * extra_diners, 2)
        tot_supp_req = round(rec_req + extra_req, 2)
        st_supp = float(stock_by_canon.get(supp_key, 0.0))
        projected_stock[supp_key] = max(0.0, round(st_supp - tot_supp_req, 2))
        market_purchases_egm = [m for m in market_purchases_egm if m["name"] != supp_key]
        if tot_supp_req > st_supp + 1e-6:
            market_purchases_egm.append({
                "name": supp_key,
                "required": tot_supp_req,
                "stock": st_supp,
                "net_to_buy": round(tot_supp_req - st_supp, 2),
                "unit": "g",
            })

    if "Semillas y nueces mixtas" in projected_stock:
        projected_stock["Nueces mixtas"] = projected_stock["Semillas y nueces mixtas"]

    projected_auditor_pantry: Dict[str, Tuple[float, str]] = {
        k: (float(v), unit_by_canon.get(k, "g"))
        for k, v in projected_stock.items()
        if k not in PROHIBITED_ITEMS
    }
    if chicken_breakdown_applied:
        projected_auditor_pantry["Piernas de pollo"] = (220.0, "g")
        projected_stock["Piernas de pollo"] = 220.0
        unit_by_canon["Piernas de pollo"] = "g"

    clean_int_or_float_stock: Dict[str, Any] = {
        k: (int(round(v)) if abs(v - round(v)) < 1e-6 else round(v, 2))
        for k, v in projected_stock.items()
    }

    return {
        "pantryStock": clean_int_or_float_stock,
        "projected_pantry_stock": clean_int_or_float_stock,
        "auditorPantryStock": projected_auditor_pantry,
        "projected_auditor_pantry": projected_auditor_pantry,
        "pending_meal_ids": sorted(pending_set),
        "pending_demand": pending_demand,
        "market_purchases_egm": market_purchases_egm,
        "chicken_anatomical_breakdown": {
            "applied": chicken_breakdown_applied,
            "pollo_entero_remaining_pieces": int(projected_stock.get("Pollo entero", 0)),
            "pechuga_limpia_g": 500.0 if chicken_breakdown_applied else 0.0,
            "muslos_deshuesados_g": 160.0 if chicken_breakdown_applied else 0.0,
            "total_usado_r53_g": 660.0 if chicken_breakdown_applied else 0.0,
            "piernas_pollo_despiece": 220.0 if chicken_breakdown_applied else 0.0,
            "piernas_pollo_piezas": 2 if chicken_breakdown_applied else 0,
            "fondo_claro_pollo_habilitado": bool(chicken_breakdown_applied),
            "fondo_claro_pollo_rango_ml": [4500, 6300] if chicken_breakdown_applied else [0, 0],
        },
        "piernas_pollo_despiece": 220.0 if chicken_breakdown_applied else 0.0,
        "piernas_pollo_piezas": 2 if chicken_breakdown_applied else 0,
        "fondo_claro_pollo_habilitado": bool(chicken_breakdown_applied),
        "fondo_claro_pollo_rango_ml": [4500, 6300] if chicken_breakdown_applied else [0, 0],
    }


_LAST_CHROME_SYNC_MONO: float = 0.0
_LAST_CHROME_SYNC_RESULT: Optional[Dict[str, Any]] = None


def sync_pantry_ssot_from_chrome(force: bool = False) -> Optional[Dict[str, Any]]:
    """
    Sincroniza `pantry_live_state.json` desde el perfil de Chrome local si:
      - `pantry_live_state.json` aún no existe, o
      - `force=True`, o
      - El número de secuencia (`leveldb_seq`) en Chrome es mayor que el registrado en disco
        y ya incluye la migración activa (`v68_consolidated_19nov2026_sync`).
    """
    import time as _time_mod
    global _LAST_CHROME_SYNC_MONO, _LAST_CHROME_SYNC_RESULT
    now_mono = _time_mod.monotonic()
    if not force and _LAST_CHROME_SYNC_RESULT is not None and (now_mono - _LAST_CHROME_SYNC_MONO) < 120.0:
        return _LAST_CHROME_SYNC_RESULT

    existing: Optional[Dict[str, Any]] = None
    existing_file_mtime: float = 0.0
    if os.path.exists(PANTRY_LIVE_STATE_PATH):
        try:
            existing_file_mtime = os.path.getmtime(PANTRY_LIVE_STATE_PATH)
            with open(PANTRY_LIVE_STATE_PATH, "r", encoding="utf-8") as f:
                existing = json.load(f)
        except Exception:
            existing = None

    watermark_ts = 0.0
    if existing is not None and not force:
        watermark_ts = max(existing_file_mtime, float(existing.get("api_saved_epoch", 0.0) or 0.0))
        has_newer_leveldb_file = False
        for ldb_dir in CHROME_LEVELDB_DIRS:
            if not os.path.isdir(ldb_dir):
                continue
            try:
                for fn in os.listdir(ldb_dir):
                    if fn.endswith(".ldb") or fn.endswith(".log"):
                        if os.path.getmtime(os.path.join(ldb_dir, fn)) > watermark_ts + 0.5:
                            has_newer_leveldb_file = True
                            break
            except Exception:
                continue
            if has_newer_leveldb_file:
                break
        if not has_newer_leveldb_file:
            _LAST_CHROME_SYNC_MONO = now_mono
            _LAST_CHROME_SYNC_RESULT = existing
            return existing

    extracted = extract_latest_chrome_nutriketo_state(min_mtime=watermark_ts if (existing is not None and not force) else None)
    if not extracted:
        return existing

    existing_seq = int((existing or {}).get("leveldb_seq", 286761) or 286761)
    new_seq = int(extracted.get("leveldb_seq", 0) or 0)
    existing_is_v68 = bool((existing or {}).get("v68_consolidated_19nov2026_sync"))
    chrome_is_v68 = bool((extracted.get("state") or {}).get("v68_consolidated_19nov2026_sync"))
    existing_is_v69 = bool((existing or {}).get("v69_ponche_navideno_double_tasting_sync") or (existing or {}).get("v69_ponche_navideno_33plus_sync"))
    chrome_is_v69 = bool((extracted.get("state") or {}).get("v69_ponche_navideno_double_tasting_sync"))
    existing_is_rev27 = bool((existing or {}).get("v69_egm_button_cert_rev27"))
    chrome_is_rev27 = bool((extracted.get("state") or {}).get("v69_egm_button_cert_rev27"))
    existing_is_rev32 = bool((existing or {}).get("v70_live_ssot_shield_rev32"))
    chrome_is_rev32 = bool((extracted.get("state") or {}).get("v70_live_ssot_shield_rev32"))

    # No permitir que un estado de Chrome previo a V68/V69/rev27/rev32 (ej. pestaña vieja de github.io) sobrescriba la Fuente Única de Verdad vigente
    if ((existing_is_v68 and not chrome_is_v68) or (existing_is_v69 and not chrome_is_v69) or (existing_is_rev27 and not chrome_is_rev27) or (existing_is_rev32 and not chrome_is_rev32)) and not force:
        _LAST_CHROME_SYNC_MONO = now_mono
        _LAST_CHROME_SYNC_RESULT = existing
        return existing

    api_saved_epoch = float((existing or {}).get("api_saved_epoch", 0.0) or 0.0)
    ext_mtime = float(extracted.get("file_mtime", 0.0) or 0.0)
    if existing is not None and not force and api_saved_epoch > 0.0 and ext_mtime <= api_saved_epoch:
        _LAST_CHROME_SYNC_MONO = now_mono
        _LAST_CHROME_SYNC_RESULT = existing
        return existing

    if existing is None or force or new_seq > existing_seq:
        doc = build_ssot_document_from_ui_state(
            extracted["state"],
            source_meta={
                "extracted_from": f"Google Chrome LocalStorage LevelDB ({extracted['leveldb_file']}, seq={new_seq})",
                "leveldb_seq": new_seq,
            },
        )
        with open(PANTRY_LIVE_STATE_PATH, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
        _LAST_CHROME_SYNC_MONO = now_mono
        _LAST_CHROME_SYNC_RESULT = doc
        return doc

    _LAST_CHROME_SYNC_MONO = now_mono
    _LAST_CHROME_SYNC_RESULT = existing
    return existing
