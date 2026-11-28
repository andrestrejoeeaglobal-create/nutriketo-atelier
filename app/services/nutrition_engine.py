"""
Módulo Canónico de Nutrición, Factor Atwater y Fibra Botánica (SSOT V36.6)
NutriKeto Atelier T.I.L.O.® — Arquitectura Bioquímica

Garantiza:
1. Cálculo Atwater exacto y determinista: Kcal = (G * 9) + (P * 4) + (NetCarbs * 4).
2. Definición estricta: Carbohidratos Netos = Carbohidratos Totales - Fibra Dietética.
   La fibra prebiótica nunca se computa como energía calórica disponible en cetosis.
3. Catálogo de densidad botánica de fibra por cada 100g para erradicar fallbacks sintéticos.
4. Motor clínico circadiano y ontología biológica inmune a colisiones léxicas (ej. 'res' in 'fresco').
"""

import re
import math
import unicodedata
import logging
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger("nutriketo.nutrition_engine")

def strip_accents(text: str) -> str:
    """Preprocesamiento canónico que elimina tildes y caracteres diacríticos."""
    if not text:
        return ""
    return unicodedata.normalize('NFD', text).encode('ascii', 'ignore').decode('utf-8').lower()


# =============================================================================
# 1. CÁLCULO ATWATER ESTANDARIZADO Y BROMATOLOGÍA CANÓNICA REAL (POR 100g / PZA)
# =============================================================================

def compute_atwater_kcal(fat_g: float, protein_g: float, net_carbs_g: float) -> int:
    """Calcula las calorías según el sistema de factores específicos de Atwater.
    Multiplica estrictamente carbohidratos netos (excluyendo la fibra insoluble).
    """
    return round((float(fat_g) * 9.0) + (float(protein_g) * 4.0) + (float(net_carbs_g) * 4.0))


# Tuplas (fat_g, protein_g, net_carbs_g, fiber_g) por cada 100 g / 100 ml de porción comestible (USDA / SMAE)
BROMATOLOGICAL_MACROS_PER_100G: List[Tuple[str, Tuple[float, float, float, float]]] = [
    # Suplementación Biotecnológica Celular (micronutrientes + fibra prebiótica de inulina) y Vehículos
    ("33plus", (0.0, 8.0, 2.0, 45.0)),
    ("34plus", (0.0, 8.0, 1.5, 45.0)),
    ("multisinergix", (0.0, 8.0, 2.0, 45.0)),
    ("aminosinergix", (0.0, 8.0, 1.5, 45.0)),
    ("agua purificada", (0.0, 0.0, 0.0, 0.0)),
    ("sal de mar", (0.0, 0.0, 0.0, 0.0)),
    ("sal con ajo", (0.0, 2.0, 4.0, 0.5)),
    ("bicarbonato", (0.0, 0.0, 0.0, 0.0)),
    ("fondo claro de pollo", (0.5, 1.4, 0.0, 0.0)),
    ("fondo de res", (0.6, 1.6, 0.0, 0.0)),
    ("grenetina", (0.0, 85.6, 0.0, 0.0)),
    # Grasas Puras, Aceites y Emulsiones
    ("aceite de coco", (100.0, 0.0, 0.0, 0.0)),
    ("aceite de oliva", (100.0, 0.0, 0.0, 0.0)),
    ("mantequilla", (81.1, 0.9, 0.1, 0.0)),
    ("mayonesa", (75.0, 1.0, 0.6, 0.0)),
    ("leche de coco", (21.3, 2.0, 2.5, 0.0)),
    ("leche de almendra", (1.2, 0.5, 0.3, 0.2)),
    ("aguacate", (19.5, 2.0, 1.8, 6.8)),
    # Semillas y Oleaginosas Cetogénicas
    ("nuez pecana", (72.0, 9.2, 4.3, 9.6)),
    ("semillas y nueces mixtas", (61.5, 16.5, 4.8, 8.8)),
    ("nueces mixtas", (61.5, 16.5, 4.8, 8.8)),
    ("coco rallado", (64.5, 6.9, 6.8, 16.3)),
    ("almendras fileteadas", (50.6, 21.2, 8.5, 12.5)),
    ("nuez de la india", (47.8, 18.2, 9.5, 3.3)),
    ("ajonjoli", (49.7, 17.7, 9.8, 11.8)),
    ("pistaches", (45.3, 20.2, 13.5, 10.6)),
    ("chia", (30.7, 16.5, 7.7, 34.4)),
    ("semilla de calabaza", (49.0, 30.2, 4.7, 6.0)),
    ("corazones de canamo", (48.8, 31.6, 4.7, 4.0)),
    ("linaza", (42.2, 18.3, 1.6, 27.3)),
    # Proteínas Animales y Ovoproductos
    ("huevo", (9.8, 12.6, 0.7, 0.0)),
    ("flat steak", (16.5, 21.5, 0.0, 0.0)),
    ("carne molida", (17.0, 20.0, 0.0, 0.0)),
    ("lomo de salmon", (13.4, 20.4, 0.0, 0.0)),
    ("sardinas", (11.5, 24.6, 0.0, 0.0)),
    ("pechuga de pavo", (2.1, 24.0, 0.0, 0.0)),
    ("pechuga de pollo", (2.6, 23.5, 0.0, 0.0)),
    ("piernas de pollo", (8.5, 19.5, 0.0, 0.0)),
    ("pollo entero", (9.2, 20.5, 0.0, 0.0)),
    ("fajitas de mojarra", (2.3, 20.5, 0.0, 0.0)),
    ("atun en agua", (1.2, 23.6, 0.0, 0.0)),
    ("filete de atun", (4.9, 23.3, 0.0, 0.0)),
    # Lácteos y Quesos Cetogénicos
    ("queso philadelphia", (34.2, 5.9, 3.5, 0.0)),
    ("crema acida", (20.0, 2.4, 3.2, 0.0)),
    ("queso manchego", (32.0, 25.0, 1.0, 0.0)),
    ("queso parmesano", (28.6, 35.8, 1.2, 0.0)),
    ("queso mozzarella", (22.4, 22.2, 2.2, 0.0)),
    ("queso cottage", (4.3, 11.1, 2.7, 0.0)),
    ("yogur griego", (5.0, 9.0, 3.2, 0.0)),
    ("queso de cabra", (21.1, 18.5, 1.2, 0.0)),
    ("queso ricotta", (13.0, 11.3, 3.0, 0.0)),
    # Frutas de Bajo Índice Glucémico
    ("zarzamora", (0.5, 1.4, 4.3, 5.3)),
    ("frambuesas", (0.7, 1.2, 5.4, 6.5)),
    ("fresas", (0.3, 0.7, 5.2, 2.0)),
    ("granadas", (1.2, 1.7, 7.2, 4.0)),
    # Hortalizas, Hongos y Encurtidos
    ("aceitunas manzanilla", (15.3, 1.0, 0.5, 3.3)),
    ("alcaparras", (0.9, 2.4, 1.7, 3.2)),
    ("brocoli", (0.4, 2.8, 2.2, 2.6)),
    ("coliflor", (0.3, 1.9, 2.0, 2.0)),
    ("ejotes", (0.2, 1.8, 3.0, 2.7)),
    ("calabacitas", (0.3, 1.2, 2.0, 1.0)),
    ("espinacas", (0.4, 2.9, 1.4, 2.2)),
    ("acelgas", (0.2, 1.8, 2.0, 1.6)),
    ("nopales", (0.1, 1.3, 1.1, 2.2)),
    ("pepino", (0.1, 0.7, 1.5, 0.5)),
    ("lechuga", (0.2, 1.2, 1.2, 1.3)),
    ("champinon", (0.3, 3.1, 1.8, 1.5)),
    ("germinado", (0.2, 3.0, 1.8, 1.8)),
    ("morron", (0.3, 1.0, 2.8, 1.7)),
    ("jitomate", (0.2, 0.9, 2.5, 1.2)),
    ("tomate", (0.7, 1.0, 2.4, 1.9)),
    ("cebolla", (0.1, 1.1, 5.5, 1.7)),
    ("apio", (0.2, 0.7, 1.4, 1.6)),
    ("limones", (0.2, 0.4, 2.2, 0.5)),
    # Especias, Condimentos e Infusiones
    ("premezcla navidena", (0.2, 0.8, 9.5, 4.2)),
    ("mostaza", (3.3, 3.7, 1.8, 4.0)),
    ("salsa de soya", (0.1, 8.1, 3.5, 0.8)),
    ("vinagre de vino tinto", (0.0, 0.0, 0.3, 0.0)),
    ("extracto de vainilla", (0.0, 0.1, 2.0, 0.0)),
    ("ajo", (0.5, 6.4, 16.0, 2.1)),
    ("cilantro", (0.5, 2.1, 0.9, 2.8)),
    ("albahaca", (0.6, 3.2, 1.1, 1.6)),
    ("romero", (1.5, 1.0, 2.0, 3.5)),
    ("oregano", (1.0, 1.5, 3.0, 4.0)),
    ("tomillo", (1.0, 1.5, 3.0, 3.5)),
    ("hierbas finas", (1.0, 1.5, 3.0, 3.5)),
    ("achiote", (3.0, 4.0, 8.0, 5.0)),
    ("curcuma", (3.2, 7.8, 12.0, 21.1)),
    ("canela molida", (1.2, 4.0, 12.0, 53.1)),
    ("comino", (8.0, 9.0, 10.0, 10.5)),
    ("pimienta negra", (3.3, 10.4, 15.0, 25.3)),
    ("anis estrella", (2.0, 3.0, 5.0, 6.0)),
    ("clavo de olor", (2.0, 3.0, 5.0, 6.0)),
    ("jamaica", (0.1, 0.4, 1.5, 0.5)),
    ("manzanilla", (0.0, 0.1, 0.4, 0.0)),
    ("te chai", (0.0, 0.2, 0.5, 0.0)),
]

_STRAINED_BOTANICAL_TOKENS = (
    "ajonjoli", "coco rallado", "premezcla", "jamaica", "manzanilla", "te chai",
    "anis estrella", "clavo de olor", "romero", "tomillo", "albahaca", "hierbas finas",
)


def _resolve_ingredient_edible_grams(
    name_norm: str,
    amount: float,
    unit_norm: str,
    is_strained_infusion: bool = False,
) -> float:
    """Convierte cualquier unidad canónica ('g', 'ml', 'piezas') a masa comestible real en gramos."""
    if amount <= 0:
        return 0.0
    if "kg" in unit_norm:
        grams = amount * 1000.0
    elif "piez" in unit_norm or "pza" in unit_norm:
        if "huevo" in name_norm:
            grams = amount * 50.0  # huevo mediano limpio sin cascarón
        elif "pollo entero" in name_norm:
            grams = amount * 720.0  # carne magra deshebrada limpia (huacal/huesos destinados a fondo claro)
        elif "aguacate" in name_norm:
            grams = amount * 135.0  # pulpa neta de aguacate Hass sin hueso ni cáscara
        elif "lechuga" in name_norm:
            grams = amount * 180.0
        elif "morron" in name_norm:
            grams = amount * 100.0
        elif "jitomate" in name_norm:
            grams = amount * 90.0
        elif "cebolla" in name_norm:
            grams = amount * 75.0
        else:
            grams = amount * 60.0
    elif "ml" in unit_norm and "aceite" in name_norm:
        grams = amount * 0.92  # densidad lipídica real 0.92 g/ml
    elif "limon" in name_norm:
        grams = amount * 0.38  # rendimiento real en jugo exprimido sobre peso entero de limón
    else:
        grams = amount

    if is_strained_infusion and any(tok in name_norm for tok in _STRAINED_BOTANICAL_TOKENS):
        return grams * 0.10  # fracción acuosa soluble tras colado en malla fina
    return grams


def compute_meal_bromatological_macros(meal_obj: Dict[str, Any], diners: int = 6) -> Dict[str, float]:
    """
    Suma los gramos reales de grasa, proteína AVB, carbohidratos netos y fibra dietética
    de todos los ingredientes declarados en `starter`, `main` y `side` de un servicio,
    divididos entre `diners` comensales.
    """
    tot_fat = 0.0
    tot_prot = 0.0
    tot_carbs = 0.0
    tot_fib = 0.0

    for role in ("starter", "main", "side"):
        dish = meal_obj.get(role) or {}
        steps_norm = strip_accents(" ".join(dish.get("steps", [])))
        is_strained = bool(re.search(r"\b(colar|cuele|cuela|filtrar|filtre|retire\s+las\s+hojas)\b", steps_norm))
        for ing in dish.get("ingredients", []):
            raw_nm = str(ing.get("name") or ing.get("item_name") or "")
            nm_norm = strip_accents(raw_nm)
            amt = float(ing.get("amount") or ing.get("quantity") or 0.0)
            u_norm = strip_accents(str(ing.get("unit") or "g"))
            grams = _resolve_ingredient_edible_grams(nm_norm, amt, u_norm, is_strained_infusion=is_strained)
            if grams <= 0:
                continue
            matched = None
            for key_pat, tup in BROMATOLOGICAL_MACROS_PER_100G:
                if key_pat in nm_norm:
                    matched = tup
                    break
            if matched is not None:
                f100, p100, c100, fib100 = matched
                tot_fat += (grams * f100) / 100.0
                tot_prot += (grams * p100) / 100.0
                tot_carbs += (grams * c100) / 100.0
                tot_fib += (grams * fib100) / 100.0

    d = float(max(1, int(diners)))
    fat_p = round(tot_fat / d, 1)
    prot_p = round(tot_prot / d, 1)
    carbs_p = round(max(0.5, tot_carbs / d), 1)
    fib_p = round(tot_fib / d, 1)
    kcal_p = compute_atwater_kcal(fat_p, prot_p, carbs_p)
    return {
        "fat_g": fat_p,
        "protein_g": prot_p,
        "net_carbs_g": carbs_p,
        "fiber_g": fib_p,
        "kcal": kcal_p,
    }


# =============================================================================
# 2. CATÁLOGO DE DENSIDAD DE FIBRA BOTÁNICA POR 100g
# =============================================================================

BOTANICAL_FIBER_DENSITY_PER_100G = {
    # Semillas y Frutos Secos
    "chía": 34.4,
    "chia": 34.4,
    "linaza": 27.3,
    "coco": 16.3,
    "almendra": 12.5,
    "sésamo": 11.8,
    "sesamo": 11.8,
    "ajonjolí": 11.8,
    "ajonjoli": 11.8,
    "pecana": 9.6,
    "girasol": 8.6,
    "castilla": 6.7,
    "nuez": 6.7,
    "macadamia": 8.6,

    # Frutas Cetogénicas (Bajo Índice Glucémico)
    "frambuesa": 6.5,
    "mora": 5.3,
    "zarzamora": 5.3,
    "granada": 4.0,
    "arilos": 4.0,
    "pitaya": 2.9,
    "pitahaya": 2.9,
    "arándano": 2.4,
    "arandano": 2.4,
    "fresa": 2.0,

    # Hortalizas y Verduras Frescas
    "aguacate": 6.7,
    "hinojo": 3.1,
    "ejote": 2.7,
    "arúgula": 2.6,
    "arugula": 2.6,
    "arándano": 2.4,
    "espinaca": 2.2,
    "nopal": 2.2,
    "nopales": 2.2,
    "espárrago": 2.1,
    "esparrago": 2.1,
    "coliflor": 2.0,
    "chayote": 1.7,
    "apio": 1.6,
    "flor de calabaza": 1.5,
    "portobello": 1.5,
    "champiñón": 1.5,
    "champinon": 1.5,
    "lechuga": 1.3,
    "tomate": 1.2,
    "jitomate": 1.2,
    "calabacita": 1.0,
    "zucchini": 1.0,
    "pepino": 0.5
}


ZERO_FIBER_ANIMAL_OR_FAT_PATTERN = re.compile(
    r'\b(aceite|mantequilla|ghee|grasa|manteca|vevo|salmon|atun|robalo|huachinango|pescado|'
    r'pollo|pavo|pechuga|muslo|sirloin|arrachera|machaca|res|carne|tuetano|hueso|huesos|'
    r'retazo|huevo|huevos|clara|claras|yema|yemas|tocino|jamon|panceta|queso|parmesano|'
    r'gouda|manchego|panela|cabra|crema|yogur|agua|sal de mar|sal marina|sal mineral|colageno|grenetina|gelatina)\b',
    re.IGNORECASE
)


def calculate_ingredient_fiber_g(item_name: str, qty_g: float) -> float:
    """Calcula la fibra dietética real de un insumo botánico en gramos según su masa.
    Cualquier ingrediente animal o graso puro se resuelve explícitamente como 0.0 g/100g.
    """
    if not item_name or qty_g <= 0:
        return 0.0
    clean_name = strip_accents(item_name)

    # Salvaguarda Cero-Fibra: Insumos animales o grasas puras son estrictamente 0.0 g/100g
    if ZERO_FIBER_ANIMAL_OR_FAT_PATTERN.search(clean_name):
        return 0.0

    # Salvaguarda 2: Catálogo de densidad botánica
    for key, density in BOTANICAL_FIBER_DENSITY_PER_100G.items():
        clean_key = strip_accents(key)
        if clean_key in clean_name:
            return round((qty_g * density) / 100.0, 2)

    # Advertencia de log solo si el insumo botánico no está registrado
    logger.warning("Insumo botánico no registrado en BOTANICAL_FIBER_DENSITY: '%s'", item_name)
    return 0.0


def calculate_dish_fiber_g(ingredients: List[Dict[str, Any]], diners: int = 6) -> float:
    """Calcula la fibra dietética total por comensal de un platillo a partir de sus ingredientes."""
    if not ingredients:
        return 0.0
    total_fiber_batch = 0.0
    for ing in ingredients:
        name = ing.get("name") or ing.get("item_name", "")
        # Gramaje por persona o total
        if "base_qty_per_person" in ing:
            qty_g = float(ing["base_qty_per_person"])
            total_fiber_batch += calculate_ingredient_fiber_g(name, qty_g) * diners
        else:
            qty = float(ing.get("amount") or ing.get("quantity") or ing.get("base_qty", 0.0))
            unit = str(ing.get("unit", "g")).lower()
            if "kg" in unit:
                qty *= 1000.0
            elif "piezas" in unit or "pz" in unit:
                if "aguacate" in name.lower():
                    qty *= 150.0  # ~150g pulpa comestible por pieza
                elif "portobello" in name.lower():
                    qty *= 80.0
                elif "limon" in name.lower():
                    qty *= 20.0
                elif "chayote" in name.lower():
                    qty *= 200.0  # ~200g pulpa por pieza (3 piezas = 600g)
                else:
                    qty *= 50.0
            total_fiber_batch += calculate_ingredient_fiber_g(name, qty)
    return round(total_fiber_batch / float(diners), 1)


# =============================================================================
# 3. ONTO-TAXONOMÍA BIOLÓGICA & LÍMITES LÉXICOS ESTRICTOS (SALVAGUARDAS A, B, C)
# =============================================================================

SPECIES_PATTERNS = [
    # 1. Especies Marinas Pelágicas (Omega-3 / EPA-DHA)
    ("marine_pelagic", re.compile(r'\b(salmon|atun)\b', re.IGNORECASE)),
    # 2. Especies Marinas Blancas (Digestión rápida, minerales traza)
    ("marine_white", re.compile(r'\b(robalo|huachinango|pescado|pescado blanco)\b', re.IGNORECASE)),
    # 3. Aves (Proteína magra de alta digestibilidad - Salvaguarda C con límites léxicos estrictos)
    ("poultry", re.compile(r'\b(pollo|pollos|pavo|pavos|ave|aves|pechuga|pechugas)\b', re.IGNORECASE)),
    # 4. Bovinos de Pastoreo (Hierro hemo, zinc, creatina - Límite estricto \bres\b para evitar 'fresco' / 'fresca')
    ("bovine_red_meat", re.compile(r'\b(arrachera|sirloin|machaca|res|vacuno|tuetano)\b', re.IGNORECASE)),
    # 5. Ovoproductos (Leucina, colina, albumina)
    ("ovoproduct", re.compile(r'\b(huevo|huevos|clara|claras|yema|yemas|omelette|tamagoyaki|cazuela|benedictino|revuelt[oa]s?|estrellad[oa]s?)\b', re.IGNORECASE)),
    # 6. Fúngicos (Betaglucanos, umami)
    ("fungal", re.compile(r'\b(portobello|champinon|champinones|setas?)\b', re.IGNORECASE)),
]


def resolve_main_dish_species(dish_name: str) -> str:
    """Identifica la especie biológica primaria de un platillo con precedencia estricta.
    Fuerza preprocesamiento canónico con strip_accents() antes de evaluar los tokens.
    """
    if not dish_name:
        return "generic_protein"
    clean_dish = strip_accents(dish_name)
    for species_id, pattern in SPECIES_PATTERNS:
        if pattern.search(clean_dish):
            return species_id
    return "generic_protein"


# =============================================================================
# 4. MOTOR CLÍNICO CIRCADIANO (JUSTIFICACIONES SIN INVERSIÓN TEMPORAL)
# =============================================================================

def get_clinical_starter_justification(starter_name: str, meal_type: str) -> str:
    """Genera la justificación neuroendocrina de la entrada respetando el ciclo circadiano."""
    nl = (starter_name or "").lower()
    mtype = (meal_type or "").lower()

    if any(k in nl for k in ['mora', 'granada', 'fresa', 'arándano', 'arandano', 'frambuesa', 'pitaya', 'pitahaya', 'zarzamora']):
        return "Aporte de polifenoles vivos, antocianinas, fibra soluble prebiótica y micronutrientes que modulan la absorción de glucosa y acondicionan la mucosa gastrointestinal matutina."

    if any(k in nl for k in ['crema', 'consomé', 'caldo', 'fondo']):
        return "Emulsión velouté tibia rica en lípidos saludables y electrolitos que estimula la motilidad gástrica y optimiza la secreción de enzimas pancreáticas para el almuerzo."

    if "cena" in mtype:
        return "Aporte de lípidos monoinsaturados (ácido oleico) y agua biológica con electrolitos para una digestión liviana y máxima estabilidad glucémica previa al reposo nocturno."
    else:
        return "Carga botánica fresca rica en clorofila, agua estructurada y fibra prebiótica que estimula la digestión diurna sin sobrecarga metabólica."


def get_clinical_main_justification(main_name: str, meal_type: str) -> str:
    """Genera la justificación fisiológica del platillo fuerte basada en la especie biológica real
    y la fase circadiana del comensal.
    """
    species = resolve_main_dish_species(main_name)
    mtype = (meal_type or "").lower()

    if species == "ovoproduct":
        return "Activación obligatoria del umbral de leucina (≥ 2.5 g vía 3 huevos enteros de libre pastoreo) para encender la vía de síntesis proteica muscular (mTOR) y generar saciedad bifásica."

    if species == "bovine_red_meat":
        return "Densidad de hierro hemo de alta absorción, zinc elemental, creatina natural y proteína densa de pastoreo para anabolismo tisular diurno y preservación de masa magra."

    if species == "marine_pelagic":
        if "cena" in mtype:
            return "Proteína marina noble rica en ácidos grasos poliinsaturados Omega-3 (EPA/DHA) y selenio, de digestibilidad acelerada para un reposo fisiológico nocturno sin inflamación."
        else:
            return "Aporte de ácidos grasos Omega-3 de cadena larga (EPA/DHA), fósforo y proteína marina noble para enfoque cognitivo diurno y modulación cardiovascular."

    if species == "marine_white":
        if "cena" in mtype:
            return "Proteína blanca de captura salvaje con alta digestibilidad, bajo residuo gástrico y mínimo costo termogénico nocturno, facilitando la fase previa al sueño."
        else:
            return "Proteína marina magra de captura salvaje, rica en yodo y minerales traza oceánicos, ideal para una comida ligera que previene la somnolencia posprandial."

    if species == "poultry":
        if "cena" in mtype:
            return "Proteína magra de alta digestibilidad rica en L-triptófano y aminoácidos esenciales, favoreciendo la biosíntesis de serotonina y melatonina nocturna."
        else:
            return "Proteína magra de ave de libre pastoreo rica en aminoácidos de cadena ramificada, que sostiene el anabolismo muscular diurno sin enlentecer el vaciamiento gástrico."

    if species == "fungal":
        return "Aporte de betaglucanos fúngicos, glutamato natural de umami y matriz vegetal densa en fibra prebiótica con saciedad prolongada y soporte inmunológico."

    return "Suministro balanceado de aminoácidos esenciales para balance nitrogenado positivo y saciedad fisiológica dentro del protocolo cetogénico."


def get_clinical_side_justification(side_name: str, meal_type: str) -> str:
    """Genera la justificación del acompañamiento respetando adaptógenos y biorritmos circadianos."""
    nl = (side_name or "").lower()
    mtype = (meal_type or "").lower()

    if "33plus" in nl or "desayuno" in mtype:
        return "Soporte osteoarticular y de matriz conectiva vía 7g de colágeno hidrolizado puro, con activación mitocondrial y enfoque neurocognitivo mediante la Fórmula Nootrópica 33Plus®."

    if "34plus" in nl or "cena" in mtype or "tisana" in nl:
        return "Inducción circadiana del descanso fisiológico mediante fitonutrientes ansiolíticos naturales (modulación GABAérgica) y sustratos bioactivos reparadores de la Fórmula 34Plus®."

    if any(k in nl for k in ['espárragos', 'esparragos', 'ejotes', 'nopales', 'calabacitas', 'chayotes', 'zoodles']):
        return "Aporte de potasio intracelular y fibra prebiótica insoluble que optimiza la microbiota y el tránsito gastrointestinal sin impacto en la glucemia ni interrupción de la cetosis."

    return "Aporte de electrolitos esenciales y sustratos funcionales compatibles con el estado de cetosis nutricional profunda."
