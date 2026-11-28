"""
Córtex Generativo T.I.L.O.® (N-Week Rolling Engine — Semanas 44 a 60+)
======================================================================
Arquitectura Neuro-Simbólica de 3 Capas:
  - Capa 1: Banco Canónico de 4 Ciclos (4 x 21 = 84 Arquetipos Maestros: Ciclos A, B, C, D).
  - Capa 2: Córtex Creativo Restringido a Sustantivos Puros del Inventario (126 huevos exactos
            en los 7 desayunos, 0 huevos en comidas/cenas, 0% lácteos en entradas de fruta,
            0 insumos fantasma y 0 adjetivos 'fresco/fresca').
  - Capa 3: Solver Determinista de BOM sobre el Stock Consolidado Total (Stock Previo + Ticket Sam's Club)
            y Compuerta Hard-Gate [R1]-[R12].
"""

import copy
import datetime
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.services.menu_hard_gate_auditor import (
    CYCLE_ARCHETYPE_BANK,
    DEFAULT_FARM_HARVEST,
    DEFAULT_PANTRY_STOCK,
    SEVEN_CULINARY_SCHOOLS,
    assert_zero_violations,
)

SPANISH_MONTHS = {
    1: ("Ene", "Enero"),
    2: ("Feb", "Febrero"),
    3: ("Mar", "Marzo"),
    4: ("Abr", "Abril"),
    5: ("May", "Mayo"),
    6: ("Jun", "Junio"),
    7: ("Jul", "Julio"),
    8: ("Ago", "Agosto"),
    9: ("Sep", "Septiembre"),
    10: ("Oct", "Octubre"),
    11: ("Nov", "Noviembre"),
    12: ("Dic", "Diciembre"),
}

DAY_NAMES_ES = [
    "Domingo",
    "Lunes",
    "Martes",
    "Miércoles",
    "Jueves",
    "Viernes",
    "Sábado",
]


def get_cycle_id_for_week(week_num: int) -> str:
    """
    Asigna la familia de rotación cíclica para cualquier Semana N:
      - Ciclo A: Semanas 41, 45, 49, 53, 57...
      - Ciclo B: Semanas 42, 46, 50, 54, 58...
      - Ciclo C: Semanas 43, 47, 51, 55, 59...
      - Ciclo D: Semanas 44, 48, 52, 56, 60...
    """
    cycles = ["A", "B", "C", "D"]
    return cycles[(int(week_num) - 41) % 4]


def compute_week_dates(target_week: int) -> Dict[str, Any]:
    base_start = datetime.date(2026, 10, 18)  # Semana 43 = 18 Oct 2026
    delta_weeks = int(target_week) - 43
    start_date = base_start + datetime.timedelta(days=delta_weeks * 7)
    end_date = start_date + datetime.timedelta(days=6)

    _, m_start_full = SPANISH_MONTHS[start_date.month]
    _, m_end_full = SPANISH_MONTHS[end_date.month]
    if start_date.month == end_date.month:
        date_range = f"{start_date.day:02d} al {end_date.day:02d} de {m_end_full} de {end_date.year}"
    else:
        date_range = f"{start_date.day:02d} de {m_start_full} al {end_date.day:02d} de {m_end_full} de {end_date.year}"

    day_entries = []
    for i in range(7):
        d = start_date + datetime.timedelta(days=i)
        m_short, m_full = SPANISH_MONTHS[d.month]
        day_name = DAY_NAMES_ES[i]
        day_num = f"{d.day:02d}"
        date_str = f"{day_num} {m_short}"
        day_entries.append({
            "day": day_name,
            "day_num": day_num,
            "date_str": date_str,
            "iso_date": d.isoformat(),
            "full_date_title": f"Menú Completo para el {day_name} {date_str}",
            "date_full": f"{day_name} {day_num} de {m_full} de {d.year}",
        })

    return {
        "week_name": f"Semana {target_week}",
        "week_label": f"Semana {target_week} ({date_range})",
        "week_start": start_date.isoformat(),
        "date_range": date_range,
        "day_entries": day_entries,
    }


def _ing(name: str, amount: float, unit: str, category: str) -> Dict[str, Any]:
    per_guest = round(float(amount) / 6.0, 4)
    if abs(per_guest - round(per_guest)) < 1e-6:
        per_guest = int(round(per_guest))
    amt_clean = int(round(amount)) if abs(amount - round(amount)) < 1e-6 else round(float(amount), 2)
    return {
        "category": category,
        "name": name,
        "per_guest": per_guest,
        "amount": amt_clean,
        "unit": unit,
    }


def _course(
    title: str,
    technique: str,
    note: str,
    thermo: str,
    flavor: str,
    texture: str,
    ccp: str,
    ingredients: List[Dict[str, Any]],
    steps: List[str],
    archetype: Optional[str] = None,
    serving_temp_c: Optional[str] = None,
) -> Dict[str, Any]:
    obj: Dict[str, Any] = {
        "title": title,
        "technique": technique,
        "note": note,
        "coct_reasoning": {
            "thermodynamics": thermo,
            "flavor_and_aromatics": flavor,
            "textural_architecture": texture,
            "critical_control_points": ccp,
        },
        "ingredients": ingredients,
        "steps": steps,
    }
    if archetype:
        obj["archetype"] = archetype
    if serving_temp_c:
        obj["serving_temp_c"] = serving_temp_c
    return obj


def _meal(
    meal_type: str,
    time_str: str,
    fat_g: float,
    protein_g: float,
    net_carbs_g: float,
    fiber_g: float,
    starter: Dict[str, Any],
    main: Dict[str, Any],
    side: Dict[str, Any],
) -> Dict[str, Any]:
    return {
        "meal_type": meal_type,
        "time": time_str,
        "fat_g": fat_g,
        "protein_g": protein_g,
        "net_carbs_g": net_carbs_g,
        "fiber_g": fiber_g,
        "starter_name": starter["title"],
        "main_dish_name": main["title"],
        "dish_name": main["title"],
        "side_dish_name": side["title"],
        "starter": starter,
        "main": main,
        "side": side,
    }


CAT_PROT = "🥩 Carnes, Pescados y Proteínas"
CAT_VEG = "🥦 Hortalizas, Vegetales y Hongos"
CAT_FAT = "🥑 Grasas, Aceites y Semillas"
CAT_DAIRY = "🧀 Lácteos y Quesos (Sin Gluten — Keto)"
CAT_FRUIT = "🍓 Frutas de Bajo Índice Glucémico"
CAT_SPICE = "🧂 Condimentos, Especias e Infusiones"
CAT_SUPP = "💊 SUPLEMENTACIÓN CELULAR — BIOTECNOLOGÍA"


def _build_cycle_d_canonical_days(day_entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Construye los 7 días (21 servicios / 63 recetas inéditas) del Ciclo D (Semana 44, 48, 52, 56, 60+).
    Cumple [R1]-[R12]:
      - 126 huevos exactos en los 7 desayunos (0 en comidas y cenas).
      - Entradas matutinas 100% fruta + chía + nuez pecana (+ nuez de la India), 0% lácteos.
      - 0 insumos fantasma y 0 ocurrencias del vocablo prohibido 'fresco/fresca'.
      - 7 cenas 100% circadianas (Pavo, Mojarra x2, Portobello Ricotta/Manchego, Atún, Pollo entero, Timbal Cottage/Ricotta/Yogur).
      - 0g de sobregiro contra el Stock Consolidado Total (Stock Previo + Ticket Sam's Club).
    """
    days_out = []

    # =========================================================================
    # DÍA 0: DOMINGO
    # Veg families: Desayuno (espinacas) | Comida (champinon, esparragos, calabacitas) | Cena (coliflor)
    # =========================================================================
    d0_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.5,
        starter=_course(
            title="Copa de Zarzamoras de Alacena con Semillas de Chía, Nuez de la India, Nuez Pecana de la Granja y Canela",
            technique="raw_berry_assembly",
            note="Apertura antioxidante de zarzamoras de alacena sin lácteos con semillas de chía orgánicas, nuez de la India, nuez pecana de la granja y canela molida.",
            thermo="Servicio en frío a 4°C que preserva las antocianinas de la zarzamora y los ácidos grasos esenciales.",
            flavor="Acidez profunda de la zarzamora armonizada con canela cálida, nuez de la India y nuez pecana tostada.",
            texture="Drupeolas jugosas de zarzamora en contraste con el crujido de las nueces y las semillas de chía.",
            ccp="Integrar las nueces y la chía justo al momento del servicio.",
            ingredients=[
                _ing("Zarzamora", 180, "g", CAT_FRUIT),
                _ing("Semillas de chía orgánicas", 48, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las zarzamoras de alacena en copas individuales enfriadas a 4°C.",
                "Espolvorear las semillas de chía orgánicas y la canela molida.",
                "Coronar con la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Shakshuka Verde de Huevos Pochados en Salsa de Espinacas, Tomate de Alacena y Queso Ricotta",
            technique="green_shakshuka_poach",
            note="3 huevos enteros por comensal pochados suavemente en reducción verde de espinacas, tomate de alacena y copos de queso ricotta.",
            thermo="Reducción vegetal a 92°C y pochado en nido a 85°C por 4 minutos para cuajar la clara manteniendo la yema untuosa.",
            flavor="Acidez herbal del tomate verde y las espinacas equilibrada por la suavidad láctea del queso ricotta y la mantequilla.",
            texture="Yema aterciopelada sobre salsa espesa de espinacas y medallones cremosos de ricotta.",
            ccp="Retirar del fuego cuando las claras estén firmes y las yemas conserven fluidez.",
            archetype="huevo_shakshuka_verde",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Espinacas", 360, "g", CAT_VEG),
                _ing("Tomate", 120, "g", CAT_VEG),
                _ing("Queso ricotta", 240, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear el tomate de alacena troceado y las espinacas en mantequilla durante 4 minutos hasta formar una base verde aromática.",
                "Formar cavidades en la salsa, cascar 3 huevos por comensal y distribuir el queso ricotta alrededor.",
                "Tapar la sartén a fuego bajo durante 4 minutos hasta cuajar las claras y sazonar con sal de mar y pimienta negra.",
            ],
        ),
        side=_course(
            title="Gelatina Rubí de Fresas en Colágeno (4°C) con Fórmula Nootrópica 33Plus®",
            technique="collagen_gel_molding",
            note="Gelatina matutina de fresas (fruta distinta a la zarzamora de la entrada) enriquecida con grenetina biodisponible y la Toma 2 de MultiSinergix®.",
            thermo="Disolución colagénica a 60°C, templado a ≤42°C para incorporación nootrópica y gelificación a 4°C.",
            flavor="Perfume natural de fresa con notas adaptogénicas limpias.",
            texture="Gel firme de corte cristalino y láminas de fresa.",
            ccp="Incorporar MultiSinergix® estrictamente a ≤42°C.",
            ingredients=[
                _ing("Fresas", 120, "g", CAT_FRUIT),
                _ing("Grenetina", 42, "g", CAT_SUPP),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
            ],
            steps=[
                "Hidratar la grenetina en agua purificada fría por 8 minutos y fundir a 60°C.",
                "Templar a 40°C, disolver la dosis de MultiSinergix® (33Plus®) e incorporar las fresas laminadas.",
                "Verter en moldes individuales y refrigerar a 4°C durante 3 horas.",
            ],
        ),
    )

    d0_l = _meal(
        "Comida", "14:30", 64.0, 42.0, 4.4, 6.8,
        starter=_course(
            title="Consomé Dorado de Floretes de Coliflor y Cilantro de la Granja al Fondo Claro de Pollo",
            technique="clear_broth_infusion",
            note="Primer litro del fondo claro de pollo de alacena (1,000 ml) infundido con floretes pequeños de coliflor, cilantro y jugo de limón real de la granja.",
            thermo="Infusión suave a 90°C por 6 minutos que extrae los minerales de la coliflor en el fondo claro de pollo sin lácteos.",
            flavor="Caldo limpio de ave con notas herbales de cilantro, coliflor al dente y destello cítrico de la granja.",
            texture="Caldo ligero y reconfortante con floretes tiernos de coliflor.",
            ccp="Añadir el cilantro y el limón real justo antes de servir.",
            ingredients=[
                _ing("Fondo claro de pollo", 1000, "ml", CAT_SPICE),
                _ing("Agua purificada", 500, "ml", CAT_SPICE),
                _ing("Coliflor", 420, "g", CAT_VEG),
                _ing("Cilantro", 36, "g", CAT_VEG),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Calentar los 1,000 ml de fondo claro de pollo de alacena con 500 ml de agua purificada de la granja.",
                "Incorporar los floretes pequeños de coliflor y cocer a fuego suave durante 6 minutos con sal de mar.",
                "Servir caliente con cilantro picado de la granja, jugo de limón real y un hilo de aceite de oliva.",
            ],
        ),
        main=_course(
            title="Lomo de Salmón Glaseado a la Mostaza de Dijon y Aceite de Coco al Sartén con Espárragos Tiernos y Limón Real",
            technique="dijon_pan_glaze",
            note="Lomo de salmón del ticket Sam's Club glaseado en sartén con emulsión brillante de mostaza de Dijon, aceite de coco orgánico y limón real (0% costra de nueces) sobre espárragos de alacena.",
            thermo="Sellado en sartén a 175°C en aceite de coco y glaseado a fuego suave con reducción de mostaza y limón hasta 62°C internos.",
            flavor="Riqueza marina en ácidos grasos omega-3 realzada por el glaseado ácido-especiado de mostaza de Dijon y limón de la granja.",
            texture="Lomo jugoso de salmón napado en emulsión brillante de mostaza sobre tallos tiernos de espárrago.",
            ccp="No sobrepasar 63°C en el centro del salmón al glasear en sartén.",
            archetype="salmon_glaseado_mostaza_sarten",
            ingredients=[
                _ing("Lomo de salmón", 600, "g", CAT_PROT),
                _ing("Espárragos", 300, "g", CAT_VEG),
                _ing("Aceite de coco", 60, "g", CAT_FAT),
                _ing("Mostaza", 30, "g", CAT_SPICE),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar los lomos de salmón sazonados con sal de mar en sartén con aceite de coco junto con los espárragos verdes de alacena durante 4 minutos.",
                "Emulsionar la mostaza con el jugo de limón real y los jugos de la sartén para glasear el salmón a fuego bajo por 2 minutos.",
                "Servir los lomos glaseados sobre la cama de espárragos tiernos.",
            ],
        ),
        side=_course(
            title="Láminas de Calabacita al Vapor con Orégano, Limón Real y Aceite de Oliva VEVO",
            technique="steam_olive_toss",
            note="Guarnición vegetal ligera libre de lácteos con calabacitas al vapor, orégano de alacena, limón de la granja y aceite de oliva.",
            thermo="Cocción al vapor a 98°C durante 4 minutos para conservar textura al dente.",
            flavor="Notas herbales de orégano y acidez limpia de limón real sobre calabacita.",
            texture="Láminas firmes y brillantes.",
            ccp="Emulsionar en tibio inmediatamente al salir de la vaporera.",
            ingredients=[
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar las calabacitas en láminas longitudinales y cocer al vapor por 4 minutos.",
                "Aderezar con aceite de oliva extra virgen, jugo de limón real, orégano y sal de mar.",
            ],
        ),
    )

    d0_d = _meal(
        "Cena", "20:00", 51.0, 36.0, 3.8, 5.8,
        starter=_course(
            title="Velouté Nocturno de Champiñones Silvestres y Queso Ricotta al Fondo Claro de Pollo",
            technique="veloute_emulsion",
            note="Segundo litro del fondo claro de pollo de alacena (1,000 ml) emulsionado con champiñones salteados y queso ricotta artesanal.",
            thermo="Hervor suave a 92°C por 10 minutos y licuado de alta velocidad a 75°C para lograr emulsión sedosa.",
            flavor="Umami profundo del champiñón fundido con la riqueza del fondo claro de pollo y el queso ricotta.",
            texture="Crema tersa y aterciopelada.",
            ccp="Completar exactamente los 2,000 ml de fondo claro de pollo disponibles en alacena.",
            ingredients=[
                _ing("Fondo claro de pollo", 1000, "ml", CAT_SPICE),
                _ing("Champiñón", 360, "g", CAT_VEG),
                _ing("Queso ricotta", 180, "g", CAT_DAIRY),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los champiñones laminados en los 1,000 ml restantes de fondo claro de pollo con sal con ajo durante 10 minutos.",
                "Licuar con el queso ricotta y el aceite de oliva hasta obtener un velouté homogéneo y servir con pimienta negra.",
            ],
        ),
        main=_course(
            title="Medallones de Pechuga de Pavo Dorados en Mantequilla con Sal con Ajo, Limón Real y Germinado de Alfalfa",
            technique="butter_pan_sear",
            note="Porción clínica completa de fajitas de pechuga de pavo del ticket Sam's Club (990 g = 165 g/comensal) dorada en mantequilla con limón real y germinado de alacena.",
            thermo="Sellado en sartén a 175°C por 4 minutos por lado hasta alcanzar 74°C en el centro térmico.",
            flavor="Ave magra perfumada con mantequilla dorada, sal con ajo y limón de la granja.",
            texture="Medallones jugosos coronados con brotes crujientes de germinado.",
            ccp="Asegurar 74°C internos sin sobrecocer la fibra magra del pavo.",
            archetype="pavo_medallones_mantequilla_ajo",
            ingredients=[
                _ing("Pechuga de pavo", 990, "g", CAT_PROT),
                _ing("Germinado", 60, "g", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sazonar la pechuga de pavo con sal con ajo, pimienta negra y jugo de limón de la granja.",
                "Dorar en sartén con mantequilla durante 4 minutos por lado hasta alcanzar 74°C internos.",
                "Servir coronando con el germinado de alacena.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla y Limón de la Granja (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="herbal_infusion",
            note="Infusión sedante nocturna de manzanilla de alacena con limón de la granja y la Toma 3 de AminoSinergix®.",
            thermo="Infusión a 85°C templada a ≤60°C antes de integrar los péptidos y aminoácidos.",
            flavor="Notas florales de manzanilla con matiz cítrico suave.",
            texture="Bebida cálida y cristalina.",
            ccp="Disolver AminoSinergix® estrictamente a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C, añadir jugo de limón de la granja y disolver AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 1: LUNES
    # Veg families: Desayuno (nopales 1/2) | Comida (morron, brocoli) | Cena (pepino)
    # =========================================================================
    d1_b = _meal(
        "Desayuno", "08:30", 49.0, 34.0, 4.1, 6.6,
        starter=_course(
            title="Tazón Matutino de Frambuesas de Alacena con Semillas de Chía, Nuez Pecana de la Granja y Vainilla",
            technique="raw_berry_assembly",
            note="Frambuesas de alacena servidas en frío sin lácteos con semillas de chía orgánicas, nuez pecana de la granja y extracto de vainilla.",
            thermo="Ensamble a 4°C que conserva intactos el ácido elágico y los polifenoles.",
            flavor="Perfume floral de frambuesa y vainilla con el tostado de la nuez pecana.",
            texture="Contraste crujiente de nuez pecana y chía sobre frambuesas enteras.",
            ccp="Añadir la nuez pecana al momento del pase.",
            ingredients=[
                _ing("Frambuesas", 180, "g", CAT_FRUIT),
                _ing("Semillas de chía orgánicas", 48, "g", CAT_FAT),
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Colocar las frambuesas de alacena en tazones fríos y perfumar con extracto de vainilla.",
                "Espolvorear las semillas de chía orgánicas y coronar con la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Huevos Pochados Estilo Benedictino sobre Nopal Asado de la Granja con Emulsión de Mantequilla y Germinado",
            technique="benedict_poach_emulsion",
            note="3 huevos enteros por comensal pochados sobre pencas tiernas de nopal de la granja asadas, bañados en emulsión tibia de mantequilla al limón y germinado.",
            thermo="Asado de nopal en seco a 190°C, pochado de huevo a 86°C por 3.5 minutos y emulsión de mantequilla a 58°C.",
            flavor="Notas herbales del nopal asado integradas con la untuosidad de la yema y la mantequilla cítrica.",
            texture="Penca firme de nopal, huevo pochado de yema fluida y brotes crujientes de germinado.",
            ccp="Emulsionar la mantequilla con gotas de limón fuera del fuego directo.",
            archetype="huevo_benedictino_holandesa",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Nopales", 480, "g", CAT_VEG),
                _ing("Germinado", 120, "g", CAT_VEG),
                _ing("Mantequilla", 90, "g", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar los nopales de la granja en plancha caliente hasta sellar sus jugos y disponer como base.",
                "Pochar 3 huevos enteros por comensal en agua a 86°C durante 3.5 minutos y colocar sobre el nopal.",
                "Bañar con la mantequilla fundida emulsionada con jugo de limón real y sal de mar, y coronar con germinado.",
            ],
        ),
        side=_course(
            title="Gelatina Botánica de Fresas y Canela (4°C) con Fórmula Nootrópica 33Plus®",
            technique="collagen_gel_molding",
            note="Vehículo colagénico matutino de fresas y canela (distinta a la frambuesa de la entrada) con la Toma 2 de MultiSinergix®.",
            thermo="Hidratación en frío, disolución a 60°C, adición de 33Plus® a ≤42°C y cuajado a 4°C.",
            flavor="Dulzor natural de fresa con matiz especiado de canela.",
            texture="Gel brillante y firme.",
            ccp="Controlar temperatura ≤42°C antes de añadir MultiSinergix®.",
            ingredients=[
                _ing("Fresas", 120, "g", CAT_FRUIT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Grenetina", 42, "g", CAT_SUPP),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
            ],
            steps=[
                "Hidratar la grenetina en agua purificada y disolver a 60°C con la canela molida.",
                "Templar a 40°C, incorporar MultiSinergix® (33Plus®) y las fresas en cubos, y refrigerar a 4°C.",
            ],
        ),
    )

    d1_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Provenzal de Espinacas, Jitomate de Alacena y Romero de la Granja al Limón Real y Aceite de Oliva",
            technique="crisp_leaf_toss",
            note="Ensalada verde obligatoria [R2] libre de lácteos, mantequilla y aguacate para acompañar el corte denso de Flat Steak: hojas de espinaca, jitomate de alacena y romero de la granja.",
            thermo="Montaje en frío a 8°C que preserva las enzimas digestivas y antioxidantes del jitomate y las espinacas.",
            flavor="Acidez limpia del limón real y el jitomate de alacena perfumada con romero de la granja y aceite de oliva.",
            texture="Hojas tiernas de espinaca y gajos jugosos de jitomate.",
            ccp="Servir con 0 g de lácteos, mantequilla o aguacate para equilibrar la densidad de la tagliata de res ([R2]).",
            ingredients=[
                _ing("Espinacas", 360, "g", CAT_VEG),
                _ing("Jitomate", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 2, "piezas", CAT_VEG),
                _ing("Romero", 12, "g", CAT_VEG),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las hojas de espinaca con el jitomate de alacena en gajos y la cebolla finamente fileteada.",
                "Aliñar con aceite de oliva extra virgen, jugo de limón real, romero de la granja picado y sal con ajo.",
            ],
        ),
        main=_course(
            title="Tagliata de Flat Steak Sellada al Romero de la Granja con Láminas de Queso Manchego y Pimiento Morrón",
            technique="cast_iron_tagliata",
            note="Corte de Flat Steak del ticket Sam's Club (1,080 g = 180 g/comensal) sellado al hierro con romero de la granja, tiras de pimiento morrón y láminas de queso manchego.",
            thermo="Sellado a 200°C durante 3.5 minutos por lado hasta 62°C internos, reposo de 4 minutos y trinchado en fajitas gruesas tipo tagliata.",
            flavor="Costra Maillard de res al romero con el fundido suave del queso manchego de alacena y el dulzor del morrón.",
            texture="Exterior caramelizado, centro jugoso y láminas fundentes de queso manchego.",
            ccp="Reposar la carne antes de trinchar para retener los jugos miofibrilares.",
            archetype="res_tagliata_romero",
            ingredients=[
                _ing("Flat steak", 1080, "g", CAT_PROT),
                _ing("Queso manchego", 180, "g", CAT_DAIRY),
                _ing("Morrón", 3, "piezas", CAT_VEG),
                _ing("Romero", 12, "g", CAT_VEG),
                _ing("Aceite de oliva", 36, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar el flat steak sazonado con sal de mar, pimienta negra y romero en sartén de hierro con aceite de oliva.",
                "Saltear las tiras de pimiento morrón en los jugos de la sartén durante 3 minutos.",
                "Trinchar la carne en láminas diagonales tipo tagliata, disponer sobre el morrón y coronar con las láminas de queso manchego.",
            ],
        ),
        side=_course(
            title="Floretes de Brócoli al Vapor con Limón de la Granja y Hierbas Finas",
            technique="aromatic_steam",
            note="Guarnición crucífera ligera sin lácteos: floretes de brócoli al vapor con limón real de la granja, hierbas finas y aceite de oliva.",
            thermo="Vapor a 98°C por 5 minutos para preservar sulforafano y clorofila.",
            flavor="Notas verdes limpias con limón real y hierbas finas.",
            texture="Floretes firmes al dente.",
            ccp="Aliñar al momento de emplatar.",
            ingredients=[
                _ing("Brócoli", 360, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Hierbas finas", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los floretes de brócoli al vapor durante 5 minutos.",
                "Aderezar con aceite de oliva, jugo de limón de la granja, hierbas finas y sal de mar.",
            ],
        ),
    )

    d1_d = _meal(
        "Cena", "20:00", 51.0, 35.5, 3.8, 6.0,
        starter=_course(
            title="Tartar Vegetal Nocturno de Pepino en Brunoise, Germinado de Alfalfa y Dados de Aguacate Hass al Limón Real",
            technique="cold_brunoise_tartar",
            note="Dados finos en brunoise de pepino y aguacate Hass moldeados en aro con brotes de germinado de alacena, jugo de limón real y aceite de oliva.",
            thermo="Ensamble en frío a 8°C en corte brunoise que preserva el agua biológica e hidratación celular.",
            flavor="Cremosidad del aguacate Hass en dados con la acidez cítrica del limón real y el crujido del germinado y pepino.",
            texture="Brunoise crujiente de pepino, brotes de germinado y dados untuosos de aguacate moldeados en tartar.",
            ccp="Única aparición de aguacate del día (cumpliendo [R5]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Germinado", 120, "g", CAT_VEG),
                _ing("Aguacate", 2, "piezas", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Picar el pepino en brunoise fina y cortar el aguacate Hass en dados pequeños uniformes.",
                "Mezclar suavemente con el germinado de alfalfa, jugo de limón real, aceite de oliva extra virgen y sal de mar, y moldear en aro tipo tartar vegetal.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra Salteadas a la Veracruzana con Jitomate de Alacena, Aceitunas Manzanilla, Alcaparras, Laurel y Orégano",
            technique="veracruzana_saute",
            note="Fajitas de mojarra del ticket Sam's Club (990 g = 165 g/comensal) estofadas al estilo veracruzano en sartén con jitomate de alacena, aceitunas manzanilla, alcaparras, laurel y orégano.",
            thermo="Sellado en sartén a 175°C y cocción breve en recaudo veracruzano a 95°C por 6 minutos hasta alcanzar 63°C en el núcleo.",
            flavor="Tradición costera veracruzana con jitomate, aceitunas manzanilla, alcaparras, hojas de laurel, orégano y sal con ajo.",
            texture="Fajitas blancas jugosas bañadas en salsa rústica de jitomate, aceitunas y alcaparras.",
            ccp="Incorporar las aceitunas manzanilla y alcaparras en los últimos 3 minutos de cocción.",
            archetype="mojarra_veracruzana_sarten",
            ingredients=[
                _ing("Fajitas de mojarra", 990, "g", CAT_PROT),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Aceitunas manzanilla", 90, "g", CAT_FAT),
                _ing("Alcaparras", 60, "g", CAT_SPICE),
                _ing("Hojas de laurel", 2, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 36, "ml", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Sofreír el jitomate de alacena picado en aceite de oliva con las hojas de laurel, orégano y sal con ajo por 3 minutos.",
                "Incorporar las fajitas de mojarra, las aceitunas manzanilla y las alcaparras.",
                "Tapar y cocer a fuego medio por 6 minutos hasta que el pescado esté tierno y jugoso.",
            ],
        ),
        side=_course(
            title="Elixir Nocturno de Manzanilla y Canela (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="herbal_infusion",
            note="Infusión cálida nocturna de manzanilla y canela molida de alacena enriquecida con la Toma 3 de AminoSinergix®.",
            thermo="Infusión a 85°C templada a ≤60°C para proteger la fórmula 34Plus®.",
            flavor="Aroma floral de manzanilla y canela suave.",
            texture="Tisana sedosa libre de cafeína.",
            ccp="Verificar temperatura ≤60°C antes de disolver AminoSinergix®.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla con la canela en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C y disolver la dosis de AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 2: MARTES (HOY — Salmón en Comida ya descongelado)
    # Veg families: Desayuno (ninguno de _HG_VEG_FAMILIES) | Comida (calabacitas, brocoli, pepino) | Cena (acelgas 2/2, champinon)
    # =========================================================================
    d2_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.5,
        starter=_course(
            title="Compota Tibia de Fresas Asadas al Horno con Semillas de Chía, Nuez de la India y Nuez Pecana de la Granja",
            technique="oven_berry_compote",
            note="Fresas asadas brevemente al horno sin lácteos con semillas de chía orgánicas, nuez de la India del ticket Sam's Club y nuez pecana de la granja.",
            thermo="Horneado corto a 170°C por 6 minutos para concentrar los jugos antioxidantes de la fresa sin lácteos.",
            flavor="Fresa tibia caramelizada en sus propios jugos con el doble perfil oleaginoso de nuez de la India y nuez pecana.",
            texture="Compota rústica tibia contrastada con la crocancia de las nueces y las semillas de chía.",
            ccp="Añadir las semillas de chía y las nueces al salir del horno.",
            ingredients=[
                _ing("Fresas", 240, "g", CAT_FRUIT),
                _ing("Semillas de chía orgánicas", 48, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Cortar las fresas en cuartos y asar en refractario a 170°C durante 6 minutos hasta formar una compota tibia.",
                "Espolvorear las semillas de chía orgánicas y coronar con la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Clafoutis Salado de Huevos Batidos, Queso Ricotta y Hierbas Finas con Germinado de Alfalfa",
            technique="savory_egg_clafoutis",
            note="Matriz cremosa tipo clafoutis salado de 3 huevos por comensal batidos con queso ricotta de alacena y hierbas finas, cuajada suavemente en mantequilla y coronada con germinado.",
            thermo="Cuajado lento a 155°C con mantequilla y queso ricotta integrado en la emulsión del huevo.",
            flavor="Huevo a las finas hierbas en mantequilla fundido con queso ricotta y brotes de germinado.",
            texture="Textura flan-clafoutis sedosa y elástica con corazón cremoso de ricotta y brotes de germinado.",
            ccp="Retirar del calor cuando el centro aún conserve temblor cremoso y coronar con el germinado.",
            archetype="huevo_clafoutis_ricotta",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Queso ricotta", 240, "g", CAT_DAIRY),
                _ing("Germinado", 60, "g", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Hierbas finas", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Batir los huevos con el queso ricotta, una pizca de sal de mar y las hierbas finas hasta obtener un aparato homogéneo de clafoutis salado.",
                "Verter sobre cazuela engrasada con la mantequilla y cuajar a fuego suave hasta que tome estructura sedosa.",
                "Servir caliente coronando con el germinado de alacena.",
            ],
        ),
        side=_course(
            title="Tisana Matutina de Té Chai Especiado y Canela (≤60°C) con Fórmula Nootrópica 33Plus®",
            technique="spiced_tea_infusion",
            note="Tisana termogénica matutina de té chai de alacena y canela molida enriquecida con la Toma 2 de MultiSinergix®.",
            thermo="Infusión a 90°C templada a ≤60°C antes de incorporar el complejo nootrópico.",
            flavor="Notas cálidas de cardamomo, clavo y canela del té chai.",
            texture="Tisana aromática ligera.",
            ccp="Integrar MultiSinergix® a ≤60°C.",
            ingredients=[
                _ing("Té chai", 18, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar el té chai de alacena y la canela en agua purificada a 90°C por 5 minutos y colar.",
                "Templar a 58°C y disolver la dosis de MultiSinergix® (33Plus®).",
            ],
        ),
    )

    d2_l = _meal(
        "Comida", "14:30", 64.0, 42.0, 4.3, 6.7,
        starter=_course(
            title="Potaje Rústico de Calabacitas Asadas al Romero de la Granja y Orégano en Caldo Aromático",
            technique="roasted_zucchini_potage",
            note="Potaje de mediodía libre de lácteos ([R2]) elaborado asando previamente las calabacitas en cubos con aceite de oliva, romero de la granja y orégano en agua purificada.",
            thermo="Asado previo de calabacita a 185°C por 4 minutos e infusión en caldo aromático de romero y orégano a 92°C.",
            flavor="Notas caramelizadas de calabacita asada con romero de la granja y orégano.",
            texture="Cubos tiernos de calabacita asada en caldo reconfortante (0% crema licuada).",
            ccp="Dorar las calabacitas en aceite de oliva antes de verter el agua purificada.",
            ingredients=[
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
                _ing("Calabacitas", 480, "g", CAT_VEG),
                _ing("Romero", 12, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar las calabacitas en cubos con el aceite de oliva, el romero de la granja y el orégano durante 4 minutos.",
                "Verter el agua purificada de la granja con sal de mar y hervir suavemente por 5 minutos para integrar el potaje.",
            ],
        ),
        main=_course(
            title="Lomo de Salmón al Horno en Salsa Cremosa de Queso Ricotta, Limón Real y Romero de la Granja sobre Brócoli",
            technique="oven_veloute_bake",
            note="Segunda porción de lomo de salmón del ticket Sam's Club ya descongelada (600 g, completando 1,200 g de 1,250 g en stock) horneada en salsa cremosa de queso ricotta, limón real y romero de la granja sobre brócoli.",
            thermo="Horneado suave a 180°C durante 11 minutos bañado en emulsión de queso ricotta y mantequilla.",
            flavor="Salmón rico en omega-3 con salsa cremosa de ricotta al limón real y romero de la granja (0% costra de nueces).",
            texture="Lomo jugoso cubierto por velouté de ricotta sobre floretes de brócoli.",
            ccp="Sincronización circadiana [R6]: el salmón descongelado (pescado azul denso) se sirve hoy en la comida de mediodía.",
            archetype="salmon_veloute_ricotta_romero",
            ingredients=[
                _ing("Lomo de salmón", 600, "g", CAT_PROT),
                _ing("Queso ricotta", 300, "g", CAT_DAIRY),
                _ing("Brócoli", 360, "g", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Romero", 12, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Colocar los lomos de salmón y los floretes de brócoli en refractario engrasado con mantequilla.",
                "Batir el queso ricotta con el jugo de limón real, el romero de la granja finamente picado y sal de mar, y cubrir el salmón.",
                "Hornear a 180°C durante 11 minutos hasta que el salmón alcance 62°C internos.",
            ],
        ),
        side=_course(
            title="Carpaccio de Pepino Encurtido al Limón de la Granja, Orégano y Aceite de Oliva VEVO",
            technique="cold_citrus_carpaccio",
            note="Guarnición refrescante en láminas finas tipo carpaccio sin lácteos ([R2]): pepino macerado en limón de la granja, orégano y aceite de oliva.",
            thermo="Servicio en frío a 8°C con corte laminar.",
            flavor="Acidez cítrica de limón real y orégano sobre láminas de pepino.",
            texture="Láminas traslúcidas y crujientes.",
            ccp="Aliñar al momento de pasar a mesa.",
            ingredients=[
                _ing("Pepino", 480, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Laminar el pepino en rodajas sumamente delgadas y disponer en abanico tipo carpaccio.",
                "Encurtir brevemente con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
    )

    d2_d = _meal(
        "Cena", "20:00", 51.0, 34.0, 3.9, 6.1,
        starter=_course(
            title="Caldo Clarificado de Acelgas de la Granja, Tomate y Hojas de Laurel",
            technique="clear_botanical_broth",
            note="Caldo vegetal nocturno sin lácteos elaborado en agua purificada con acelgas de la granja (segunda y última aparición semanal [R4]), tomate de alacena y laurel.",
            thermo="Cocción suave a 90°C por 6 minutos que preserva los minerales de la acelga.",
            flavor="Acidez limpia del tomate verde con perfume de laurel y acelgas de la granja.",
            texture="Caldo cristalino con cintas tiernas de acelga.",
            ccp="Tope semanal de Acelgas = 2 apariciones exactas (810 g totales).",
            ingredients=[
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
                _ing("Acelgas", 390, "g", CAT_VEG),
                _ing("Tomate", 120, "g", CAT_VEG),
                _ing("Hojas de laurel", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Hervir el tomate de alacena picado y las hojas de laurel en el agua purificada de la granja por 4 minutos.",
                "Incorporar las acelgas de la granja en cintas, cocer 2 minutos más y servir con aceite de oliva y sal de mar.",
            ],
        ),
        main=_course(
            title="Cazuela de Champiñones Salteados al Ajillo y Hierbas Finas en Fondue Cremoso de Queso Manchego y Queso Ricotta al Sartén",
            technique="skillet_cheese_fondue_saute",
            note="Cena proteica vegetariana de alto valor biológico: champiñones salteados al ajillo en mantequilla e integrados en un fondue cremoso al sartén de queso manchego (240 g), queso ricotta (360 g) y nuez de la India (120 g).",
            thermo="Salteado en sartén de hierro a 175°C por 5 minutos y emulsión fundente a fuego bajo a 82°C con queso ricotta y queso manchego.",
            flavor="Umami de champiñón salteado al ajillo con fondue fundente de queso manchego y ricotta, hierbas finas y nuez de la India tostada.",
            texture="Láminas carnosas de champiñón envueltas en salsa elástica de fondue de quesos con crocancia de nuez de la India.",
            ccp="Emulsionar los quesos a fuego suave en sartén sin usar horno.",
            archetype="champinon_fondue_manchego_ricotta",
            ingredients=[
                _ing("Champiñón", 720, "g", CAT_VEG),
                _ing("Queso ricotta", 360, "g", CAT_DAIRY),
                _ing("Queso manchego", 240, "g", CAT_DAIRY),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Hierbas finas", 6, "g", CAT_SPICE),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear los champiñones en cuartos en sartén caliente con la mantequilla, sal con ajo y hierbas finas durante 5 minutos.",
                "Reducir el fuego e incorporar el queso ricotta y el queso manchego rallado moviendo en sartén hasta formar un fondue cremoso que envuelva los hongos.",
                "Servir en cazuela caliente coronando con la nuez de la India tostada.",
            ],
        ),
        side=_course(
            title="Infusión Sedante de Manzanilla y Romero de la Granja (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="herbal_infusion",
            note="Tisana nocturna de manzanilla y romero de la granja con la Toma 3 de AminoSinergix®.",
            thermo="Infusión a 85°C templada a ≤60°C.",
            flavor="Aroma herbal de romero y manzanilla.",
            texture="Bebida cálida y ligera.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Romero", 12, "g", CAT_VEG),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y el romero de la granja en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C e integrar AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 3: MIÉRCOLES (MAÑANA — Carne de Res ya descongelada en Comida)
    # Veg families: Desayuno (ejotes) | Comida (lechuga, pepino, esparragos) | Cena (calabacitas, morron)
    # =========================================================================
    d3_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.5,
        starter=_course(
            title="Reducción Templada de Zarzamoras de Alacena al Sartén con Semillas de Chía, Nuez Pecana de la Granja y Extracto de Vainilla",
            technique="warm_berry_reduction",
            note="Segunda porción de zarzamoras del ticket Sam's Club (completando los 340 g de alacena) reducida suavemente al sartén sin lácteos con semillas de chía orgánicas, nuez pecana de la granja y vainilla.",
            thermo="Reducción suave en sartén a 85°C por 3 minutos para liberar los jugos de la zarzamora sin lácteos.",
            flavor="Zarzamora templada perfumada a la vainilla con nuez pecana tostada de la granja.",
            texture="Salsa espesa de zarzamora con semillas de chía y nuez pecana crujiente.",
            ccp="Completar exactamente los 340 g de zarzamora en alacena (0 g sobregiro).",
            ingredients=[
                _ing("Zarzamora", 160, "g", CAT_FRUIT),
                _ing("Semillas de chía orgánicas", 48, "g", CAT_FAT),
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Templar las zarzamoras de alacena en sartén a fuego bajo con el extracto de vainilla durante 3 minutos hasta formar una reducción jugosa.",
                "Servir coronando con las semillas de chía orgánicas y la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Huevos al Plato (Oeufs sur le Plat) Cuajados a Fuego Lento en Crema de Queso Philadelphia, Queso Ricotta, Ejotes Tiernos y Hierbas Finas",
            technique="oeufs_sur_le_plat_skillet",
            note="3 huevos enteros por comensal cascados íntegros (sin batir ni revolver) y cuajados a fuego lento al plato sobre espejo cremoso de queso Philadelphia, queso ricotta, ejotes de alacena y hierbas finas.",
            thermo="Fusión láctea en sartén a 80°C y cuajado lento de los huevos enteros tapados por 4.5 minutos manteniendo las yemas enteras y brillantes.",
            flavor="Espejo fundente de queso Philadelphia y queso ricotta con ejotes tiernos, mantequilla y hierbas finas.",
            texture="Claras sedosas y yemas enteras espejo sobre crema tibia de quesos y ejotes al dente.",
            ccp="Cascar los huevos íntegros sobre la crema de quesos sin revolverlos.",
            archetype="huevo_al_plato_philadelphia_ricotta",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Queso ricotta", 180, "g", CAT_DAIRY),
                _ing("Queso Philadelphia", 180, "g", CAT_DAIRY),
                _ing("Ejotes", 240, "g", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Hierbas finas", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear los ejotes de alacena en mantequilla durante 3 minutos e integrar el queso Philadelphia y el queso ricotta con hierbas finas hasta formar un espejo cremoso en la sartén.",
                "Cascar 3 huevos enteros por comensal directamente sobre el espejo de quesos sin batirlos y sazonar con sal de mar.",
                "Tapar a fuego lento durante 4.5 minutos hasta que las claras cuajen y las yemas permanezcan enteras y brillantes.",
            ],
        ),
        side=_course(
            title="Gelatina Artesanal de Fresas a la Vainilla (4°C) con Fórmula Nootrópica 33Plus®",
            technique="collagen_gel_molding",
            note="Gelatina de colágeno con fresas y extracto de vainilla (distinta a la zarzamora de la entrada) con la Toma 2 de MultiSinergix®.",
            thermo="Disolución a 60°C, templado a ≤42°C y refrigeración a 4°C.",
            flavor="Fresa aromática a la vainilla.",
            texture="Gel firme a 4°C.",
            ccp="Integrar MultiSinergix® a ≤42°C.",
            ingredients=[
                _ing("Fresas", 120, "g", CAT_FRUIT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Grenetina", 42, "g", CAT_SUPP),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
            ],
            steps=[
                "Hidratar la grenetina en agua purificada y fundir a 60°C.",
                "Templar a 40°C, agregar extracto de vainilla, MultiSinergix® (33Plus®) y las fresas, y refrigerar a 4°C.",
            ],
        ),
    )

    d3_l = _meal(
        "Comida", "14:30", 64.0, 41.5, 4.4, 6.7,
        starter=_course(
            title="Ensalada Griega de Lechuga Romana de Alacena, Germinado de Alfalfa y Cilantro de la Granja al Limón Real",
            technique="greek_ribbon_salad",
            note="Ensalada verde obligatoria [R2] libre de lácteos y mantequilla para acompañar la carne de res descongelada: cintas de lechuga romana de alacena (`1 pza`), germinado y cilantro al limón real.",
            thermo="Montaje en frío a 8°C libre de lácteos y mantequilla.",
            flavor="Clorofila viva de lechuga y cilantro con vinagreta cítrica de limón real y aceite de oliva.",
            texture="Cintas crujientes de lechuga y brotes de germinado.",
            ccp="Aliñar al momento de pasar a mesa.",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Germinado", 60, "g", CAT_VEG),
                _ing("Cilantro", 36, "g", CAT_VEG),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar la lechuga romana de alacena en cintas finas y mezclar con el germinado y el cilantro de la granja.",
                "Aderezar con jugo de limón real, aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Kefta Árabe de Carne Molida de Res Estofada al Sartén con Tzatziki de Yogur Griego, Pepino y Cilantro de la Granja",
            technique="griddle_kofta_sear",
            note="Kefta especiada de carne de res del ticket Sam's Club ya descongelada (660 g, ligada por amasado miofibrilar con 0 huevos) servida con salsa tzatziki de yogur griego de alacena, pepino y cilantro de la granja.",
            thermo="Sellado en sartén con aceite de coco a 185°C por 4 minutos por lado hasta 70°C internos, servida con tzatziki de yogur griego.",
            flavor="Carne de res especiada con comino y cebolla en contraste con el tzatziki de yogur griego, pepino y cilantro.",
            texture="Keftas jugosas por dentro con emulsión cremosa de yogur griego.",
            ccp="Amasar en frío la carne de res con sal de mar para ligar sin usar huevo (manteniendo la invariante [R12] de 126 huevos).",
            archetype="res_kofta_tzatziki",
            ingredients=[
                _ing("Carne molida", 660, "g", CAT_PROT),
                _ing("Yogur griego", 360, "g", CAT_DAIRY),
                _ing("Pepino", 300, "g", CAT_VEG),
                _ing("Cebolla", 2, "piezas", CAT_VEG),
                _ing("Cilantro", 48, "g", CAT_VEG),
                _ing("Aceite de coco", 60, "g", CAT_FAT),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Amasar la carne molida de res con la cebolla finamente picada, comino y sal de mar hasta activar la miosina y formar las keftas.",
                "Cocinar las keftas en sartén caliente con aceite de coco durante 4 minutos por lado.",
                "Mezclar el yogur griego con el pepino en brunoise y el cilantro de la granja para formar el tzatziki y servir con las keftas.",
            ],
        ),
        side=_course(
            title="Puntas de Espárragos Verdes de Alacena Braseadas al Limón de la Granja y Aceite de Oliva",
            technique="braised_asparagus_tips",
            note="Puntas y tallos de espárragos verdes del ticket Sam's Club braseados en sartén con aceite de oliva y limón real, libres de lácteos y mantequilla ([R2]).",
            thermo="Braseado corto en sartén a 165°C durante 5 minutos para conservar firmeza.",
            flavor="Notas verdes de espárrago braseado con jugo de limón de la granja.",
            texture="Tallos tiernos y jugosos.",
            ccp="No añadir lácteos ni mantequilla en la guarnición.",
            ingredients=[
                _ing("Espárragos", 300, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Brasear los espárragos de alacena en sartén con aceite de oliva y unas gotas de jugo de limón durante 5 minutos.",
                "Servir sazonando con sal de mar.",
            ],
        ),
    )

    d3_d = _meal(
        "Cena", "20:00", 51.0, 35.5, 3.8, 5.9,
        starter=_course(
            title="Cazuelita Tibia de Espinacas Salteadas con Dados de Aguacate Hass, Queso Ricotta y Nuez Pecana de la Granja",
            technique="warm_spinach_skillet",
            note="Hojas de espinaca brevemente salteadas en aceite de oliva servidas en cazuelita tibia con dados de aguacate Hass, queso ricotta de alacena y nuez pecana tostada (permitido en [R2] porque el plato fuerte es mojarra ligera).",
            thermo="Salteado corto de 90 segundos a 140°C y montaje tibio con aguacate y nuez pecana.",
            flavor="Espinaca tibia con cremosidad de aguacate, ricotta y nuez pecana al limón real.",
            texture="Hojas sedosas, dados cremosos y crocancia de nuez.",
            ccp="Única aparición de aguacate del día ([R5]).",
            ingredients=[
                _ing("Espinacas", 360, "g", CAT_VEG),
                _ing("Aguacate", 2, "piezas", CAT_FAT),
                _ing("Queso ricotta", 180, "g", CAT_DAIRY),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear brevemente las hojas de espinaca en aceite de oliva con sal de mar y jugo de limón real.",
                "Servir en cazuelitas tibias coronando con dados de aguacate Hass, copos de queso ricotta y nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Blanquette Francesa de Fajitas de Mojarra Pochadas en Mantequilla, Cilantro de la Granja, Pimiento Morrón, Finas Hierbas y Limón Real",
            technique="blanquette_butter_poach",
            note="Segunda porción clínica de fajitas de mojarra del ticket Sam's Club (990 g = 165 g/comensal) pochada al estilo blanquette en emulsión de mantequilla, cilantro de la granja, pimiento morrón y limón real.",
            thermo="Pochado suave en emulsión de mantequilla y limón a 88°C durante 6 minutos hasta 63°C internos.",
            flavor="Emulsión sedosa de mantequilla y limón real con cilantro de la granja, pimiento morrón y hierbas finas.",
            texture="Fajitas blancas sumamente tiernas con julianas de pimiento morrón.",
            ccp="Pochar suavemente en la emulsión sin freír a fuego alto.",
            archetype="mojarra_blanquette_limon",
            ingredients=[
                _ing("Fajitas de mojarra", 990, "g", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Cilantro", 48, "g", CAT_VEG),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Hierbas finas", 6, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Fundir la mantequilla a fuego bajo con el jugo de limón real, las hierbas finas y las tiras de pimiento morrón para formar el baño de blanquette.",
                "Incorporar las fajitas de mojarra sazonadas con sal de mar y pochar tapadas durante 6 minutos, terminando con cilantro de la granja.",
            ],
        ),
        side=_course(
            title="Tisana Relajante de Manzanilla, Clavo de Olor y Limón (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="herbal_infusion",
            note="Infusión nocturna de manzanilla, clavo de olor de alacena y limón de la granja con la Toma 3 de AminoSinergix®.",
            thermo="Infusión a 85°C templada a ≤60°C.",
            flavor="Perfume cálido de clavo y manzanilla.",
            texture="Infusión limpia.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Clavo de olor", 2, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y el clavo de olor en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C, añadir limón de la granja y disolver AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 4: JUEVES
    # Veg families: Desayuno (esparragos) | Comida (brocoli, calabacitas, nopales 2/2) | Cena (espinacas, pepino)
    # =========================================================================
    d4_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.4,
        starter=_course(
            title="Coulis Tibio de Frambuesas de Alacena a la Canela con Semillas de Chía, Nuez de la India y Nuez Pecana",
            technique="warm_berry_coulis",
            note="Segunda porción de frambuesas del ticket Sam's Club (completando los 340 g de alacena) reducida en coulis tibio sin lácteos con semillas de chía orgánicas, nuez de la India, nuez pecana y canela.",
            thermo="Reducción breve en cazo a 80°C por 3 minutos para formar un coulis aromático de frambuesa.",
            flavor="Frambuesa tibia y canela con nuez de la India y nuez pecana de la granja.",
            texture="Coulis sedoso con crocancia de semillas y nueces.",
            ccp="Completar exactamente los 340 g de frambuesas en alacena (0 g sobregiro).",
            ingredients=[
                _ing("Frambuesas", 160, "g", CAT_FRUIT),
                _ing("Semillas de chía orgánicas", 48, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Templar las frambuesas de alacena con la canela molida en cazo a fuego suave por 3 minutos hasta formar un coulis.",
                "Servir coronando con las semillas de chía orgánicas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Huevos Nube al Horno con Claras Montadas, Yema Líquida, Queso Manchego y Espárragos",
            technique="cloud_egg_bake",
            note="3 huevos por comensal preparados montando las claras a punto de nieve con queso manchego rallado, horneados con la yema en el centro sobre espárragos de alacena.",
            thermo="Horneado de nubes de clara a 185°C por 5 minutos y adición de la yema por 2.5 minutos finales para mantenerla líquida.",
            flavor="Nube aireada gratinada con queso manchego, yema cremosa y espárragos en mantequilla.",
            texture="Exterior esponjoso y dorado de clara montada con centro líquido de yema.",
            ccp="Completar exactamente los 900 g de espárragos del ticket Sam's Club.",
            archetype="huevo_nube_montado",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Queso manchego", 180, "g", CAT_DAIRY),
                _ing("Espárragos", 300, "g", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Separar claras y yemas de los 18 huevos; batir las claras a punto de nieve con sal de mar e incorporar envolventemente el queso manchego.",
                "Formar nidos sobre charola engrasada con mantequilla junto a los espárragos y hornear 5 minutos a 185°C.",
                "Colocar las yemas en el centro de cada nube y hornear 2.5 minutos más.",
            ],
        ),
        side=_course(
            title="Gelatina Imperial de Flor de Jamaica de la Granja (4°C) con Fórmula Nootrópica 33Plus®",
            technique="collagen_gel_molding",
            note="Gelatina antioxidante de flor de jamaica cosechada en la granja con colágeno y la Toma 2 de MultiSinergix®.",
            thermo="Infusión de jamaica, disolución de grenetina a 60°C, templado a ≤42°C y cuajado a 4°C.",
            flavor="Acidez floral de la jamaica de la granja.",
            texture="Gel rubí firme.",
            ccp="Integrar MultiSinergix® a ≤42°C.",
            ingredients=[
                _ing("Jamaica", 30, "g", CAT_SPICE),
                _ing("Grenetina", 42, "g", CAT_SUPP),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la jamaica de la granja en agua purificada, colar y disolver la grenetina hidratada a 60°C.",
                "Templar a 40°C, integrar MultiSinergix® (33Plus®) y refrigerar a 4°C.",
            ],
        ),
    )

    d4_l = _meal(
        "Comida", "14:30", 63.0, 41.0, 4.4, 6.8,
        starter=_course(
            title="Tiradito Templado de Floretes de Brócoli al Vapor con Emulsión de Aceite de Oliva, Hojas de Laurel y Cilantro de la Granja",
            technique="steamed_broccoli_tiradito",
            note="Entrada vegetal templada sin lácteos elaborada con floretes de brócoli cocidos al vapor en infusión de agua purificada y hojas de laurel, bañados con aceite de oliva y cilantro.",
            thermo="Cocción al vapor aromático de laurel a 95°C durante 5 minutos.",
            flavor="Brócoli tierno perfumado al laurel con cilantro de la granja y aceite de oliva extra virgen.",
            texture="Floretes firmes al dente dispuestos en tiradito.",
            ccp="Libre de lácteos para equilibrar el plato fuerte de sardinas ([R2]).",
            ingredients=[
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
                _ing("Brócoli", 360, "g", CAT_VEG),
                _ing("Cilantro", 36, "g", CAT_VEG),
                _ing("Hojas de laurel", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Aromatizar el agua purificada de la vaporera con las hojas de laurel y cocer los floretes de brócoli por 5 minutos.",
                "Disponer los floretes templados en plato extendido y emulsionar con aceite de oliva, cilantro de la granja y sal de mar.",
            ],
        ),
        main=_course(
            title="Terrina Caliente de Lomos de Sardina en Salsa Espesa de Nuez de la India, Tomate Asado, Comino y Cilantro de la Granja",
            technique="cashew_terrine_braise",
            note="Porción clínica de sardinas de alacena (840 g = 140 g/comensal de los 1,700 g en stock) dispuestas en terrina caliente con salsa espesa de nuez de la India tostada, tomate de alacena asado, comino y cilantro con calabacitas.",
            thermo="Tostado de nuez de la India a 160°C, molienda con tomate asado y cocción suave en terrina a 90°C por 5 minutos con los lomos de sardina.",
            flavor="Riqueza marina en omega-3 y calcio envuelta en salsa espesa de nuez de la India, tomate verde, comino y cilantro de la granja.",
            texture="Lomos íntegros de sardina napados en pasta aterciopelada de nuez de la India con calabacitas tiernas.",
            ccp="Integrar los lomos de sardina en la salsa de nuez de la India durante los últimos 4 minutos.",
            archetype="sardina_pipian_nuez_india",
            ingredients=[
                _ing("Sardinas", 840, "g", CAT_PROT),
                _ing("Nuez de la India", 270, "g", CAT_FAT),
                _ing("Tomate", 120, "g", CAT_VEG),
                _ing("Calabacitas", 420, "g", CAT_VEG),
                _ing("Cilantro", 36, "g", CAT_VEG),
                _ing("Aceite de oliva", 36, "ml", CAT_FAT),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar el tomate de alacena y moler con la nuez de la India tostada, el cilantro de la granja, comino y sal de mar hasta obtener una salsa espesa.",
                "Brasear las calabacitas en medias lunas con aceite de oliva durante 3 minutos y disponer en terrina con la salsa de nuez de la India.",
                "Acomodar los lomos de sardina y calentar a fuego bajo por 4 minutos bañándolos con la emulsión de nuez.",
            ],
        ),
        side=_course(
            title="Milhojas de Nopales de la Granja Curados en Sal de Mar con Cilantro, Limón Real y Aceite de Oliva VEVO",
            technique="salt_cured_cactus_millefeuille",
            note="Segunda y última aparición semanal de nopales de la granja ([R4]: 960 g totales), curados tradicionalmente en sal de mar y montados en capas tipo milhojas con cilantro, limón real y aceite de oliva.",
            thermo="Curado osmótico en sal de mar y templado ligero a 45°C con aceite de oliva y limón.",
            flavor="Nopal curado con cilantro de la granja, jugo de limón real y aceite de oliva extra virgen.",
            texture="Láminas tiernas y limpias de mucílago en capas.",
            ccp="Respetar el tope máximo de 2 apariciones de nopales en la semana.",
            ingredients=[
                _ing("Nopales", 480, "g", CAT_VEG),
                _ing("Cilantro", 36, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Curar las láminas de nopal de la granja con sal de mar durante 10 minutos, enjuagar brevemente y escurrir.",
                "Montar en capas con cilantro de la granja picado, jugo de limón real y aceite de oliva extra virgen.",
            ],
        ),
    )

    d4_d = _meal(
        "Cena", "20:00", 51.0, 36.0, 3.8, 6.0,
        starter=_course(
            title="Mosaico Templado de Ejotes Tiernos de Alacena al Vapor con Dados de Aguacate Hass y Nuez de la India al Limón Real",
            technique="warm_bean_mosaic",
            note="Segunda porción de ejotes de alacena (completando 480 g de 500 g) al vapor con dados de aguacate Hass y nuez de la India (permitido en [R2] porque el plato fuerte es ave blanca sin lácteos).",
            thermo="Ejotes al vapor templados a 18°C con dados de aguacate y nuez de la India.",
            flavor="Ejotes verdes con la untuosidad del aguacate y el tostado de la nuez de la India.",
            texture="Ejotes al dente, aguacate cremoso y nuez crujiente.",
            ccp="Única aparición de aguacate del día ([R5]).",
            ingredients=[
                _ing("Ejotes", 240, "g", CAT_VEG),
                _ing("Aguacate", 2, "piezas", CAT_FAT),
                _ing("Nuez de la India", 90, "g", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los ejotes de alacena al vapor por 4 minutos y disponer en mosaico templado.",
                "Coronar con el aguacate en cubos, la nuez de la India, aceite de oliva, limón real y sal de mar.",
            ],
        ),
        main=_course(
            title="Piezas de Pollo Entero de Alacena Braseadas a la Cazadora (Pechuga, Muslo y Pierna) con Jitomate, Champiñones, Pimiento Morrón, Hojas de Laurel y Tomillo",
            technique="cacciatora_braise",
            note="El pollo entero de alacena (1 pieza completa para 6 comensales: pechuga, muslo y pierna) braseado lentamente a la cazadora con jitomate, cebolla, champiñones, pimiento morrón, laurel y tomillo.",
            thermo="Sellado inicial en aceite de oliva a 180°C y braseado húmedo tapado a 160°C durante 28 minutos hasta 75°C internos.",
            flavor="Salsa rústica italiana a la cazadora con jitomate, cebolla, champiñones, pimiento morrón, laurel y tomillo.",
            texture="Carne de ave sumamente tierna y desprendible del hueso en su propio jugo aromático.",
            ccp="Sincronización circadiana [R6]: proteína avícola (circadian_dinner_ok = True) ideal para la cena nocturna.",
            archetype="pollo_cacciatora_cazadora",
            ingredients=[
                _ing("Pollo entero", 1, "piezas", CAT_PROT),
                _ing("Jitomate", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 2, "piezas", CAT_VEG),
                _ing("Champiñón", 360, "g", CAT_VEG),
                _ing("Morrón", 3, "piezas", CAT_VEG),
                _ing("Hojas de laurel", 3, "g", CAT_SPICE),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 36, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Porcionar el pollo entero de alacena en sus piezas anatómicas (pechuga, muslos y piernas) y dorar en aceite de oliva con sal de mar.",
                "Agregar la cebolla, el jitomate, los champiñones laminados y el pimiento morrón troceados junto con las hojas de laurel y el tomillo.",
                "Tapar y brasear a fuego suave durante 25 minutos en sus propios jugos hasta alcanzar 75°C internos.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla y Tomillo de Alacena (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="herbal_infusion",
            note="Tisana nocturna de manzanilla y tomillo de alacena enriquecida con la Toma 3 de AminoSinergix®.",
            thermo="Infusión a 85°C templada a ≤60°C.",
            flavor="Notas herbales de tomillo y manzanilla.",
            texture="Bebida cálida.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y el tomillo en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C e integrar AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 5: VIERNES
    # Veg families: Desayuno (acelgas) | Comida (lechuga, espinacas, coliflor) | Cena (calabacitas, pepino)
    # =========================================================================
    d5_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.3, 6.4,
        starter=_course(
            title="Fresas Glaseadas al Sartén a la Canela con Semillas de Chía y Nuez Pecana de la Granja",
            technique="skillet_berry_glaze",
            note="Fresas laminadas brevemente glaseadas en sartén sin lácteos con semillas de chía orgánicas, canela molida y nuez pecana de la granja.",
            thermo="Salteado rápido a 140°C por 2 minutos para glasear la fresa en su propio jugo con canela.",
            flavor="Fresa tibia glaseada a la canela con nuez pecana tostada.",
            texture="Láminas jugosas y crocancia de nuez.",
            ccp="Integrar semillas y nueces al retirar del fuego.",
            ingredients=[
                _ing("Fresas", 240, "g", CAT_FRUIT),
                _ing("Semillas de chía orgánicas", 48, "g", CAT_FAT),
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Laminar las fresas y glasear brevemente en sartén con la canela molida durante 2 minutos.",
                "Servir espolvoreando las semillas de chía orgánicas y la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Crepas Sin Harina de Huevo al Sartén Rellenas de Acelgas de la Granja Salteadas en Crema Ácida y Queso Ricotta",
            technique="flourless_egg_crepe_skillet",
            note="Láminas delgadas tipo crepa elaboradas exclusivamente con 3 huevos por comensal al sartén en mantequilla (0% harinas, 0% horno) rellenas de acelgas de la granja salteadas en crema ácida y queso ricotta.",
            thermo="Salteado de acelgas a 160°C y cocción de crepas delgadas de huevo en sartén a 155°C por 1.5 minutos por lado.",
            flavor="Crepa dorada de huevo en mantequilla rellena de acelgas de la granja fundidas con crema ácida y queso ricotta.",
            texture="Envoltura sedosa y flexible de crepa de huevo con interior cremoso de acelgas y ricotta.",
            ccp="Primera de las 2 únicas apariciones semanales de acelgas ([R4]: 420 + 390 = 810 g).",
            archetype="huevo_crepa_rellena_acelgas",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Acelgas", 420, "g", CAT_VEG),
                _ing("Crema ácida", 180, "g", CAT_DAIRY),
                _ing("Queso ricotta", 180, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear las acelgas de la granja en tiras con mantequilla por 3 minutos e integrar la crema ácida y el queso ricotta para formar el relleno.",
                "Batir los huevos con sal de mar y formar crepas delgadas en sartén antiadherente caliente.",
                "Rellenar cada crepa de huevo con las acelgas cremosas, doblar en pañuelo y servir caliente.",
            ],
        ),
        side=_course(
            title="Infusión Templada de Flor de Jamaica y Romero de la Granja (≤60°C) con Fórmula Nootrópica 33Plus®",
            technique="botanical_infusion",
            note="Elixir antioxidante de jamaica y romero cosechados en la granja con la Toma 2 de MultiSinergix®.",
            thermo="Infusión a 88°C templada a ≤60°C.",
            flavor="Acidez botánica de jamaica con notas de romero.",
            texture="Infusión rubí cristalina.",
            ccp="Incorporar MultiSinergix® a ≤60°C.",
            ingredients=[
                _ing("Jamaica", 30, "g", CAT_SPICE),
                _ing("Romero", 12, "g", CAT_VEG),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la flor de jamaica y el romero de la granja en agua purificada a 88°C por 5 minutos y colar.",
                "Templar a 58°C y disolver MultiSinergix® (33Plus®).",
            ],
        ),
    )

    d5_l = _meal(
        "Comida", "14:30", 64.0, 42.0, 4.4, 6.7,
        starter=_course(
            title="Ensalada Mediterránea de Cogollos de Lechuga Romana de Alacena, Jitomate y Cilantro de la Granja al Limón Real",
            technique="mediterranean_heart_salad",
            note="Ensalada verde obligatoria [R2] libre de lácteos y mantequilla para acompañar el pastel de carne de sirloin (`1 pza` de lechuga).",
            thermo="Ensamble en frío a 8°C.",
            flavor="Cogollos de lechuga romana y jitomate de alacena con cilantro y limón de la granja.",
            texture="Cogollos crujientes y gajos jugosos de jitomate.",
            ccp="Aliñar al momento de servir.",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Jitomate", 2, "piezas", CAT_VEG),
                _ing("Cilantro", 36, "g", CAT_VEG),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar los cogollos de lechuga romana y el jitomate de alacena y mezclar con el cilantro de la granja.",
                "Aderezar con aceite de oliva, jugo de limón real y sal de mar.",
            ],
        ),
        main=_course(
            title="Pastel de Carne Molida de Res al Horno Gratinado con Queso Manchego, Queso Ricotta y Corazón de Espinacas",
            technique="baked_meatloaf_gratin",
            note="Segunda porción de carne molida de sirloin del ticket Sam's Club (660 g, completando 1,320 g de 1,360 g, ligada sin huevo) rellena de espinacas y queso ricotta, gratinada con queso manchego.",
            thermo="Horneado a 185°C durante 22 minutos hasta alcanzar 72°C internos y gratinar la cubierta de queso manchego.",
            flavor="Jugosidad del sirloin molido con corazón cremoso de ricotta y espinacas y costra de queso manchego.",
            texture="Corte firme de carne con centro tierno de espinacas y ricotta.",
            ccp="Ligar mediante amasado proteico en frío con queso ricotta sin usar huevo ([R12]).",
            archetype="res_pastel_horno_manchego",
            ingredients=[
                _ing("Carne molida", 660, "g", CAT_PROT),
                _ing("Queso manchego", 160, "g", CAT_DAIRY),
                _ing("Queso ricotta", 180, "g", CAT_DAIRY),
                _ing("Espinacas", 390, "g", CAT_VEG),
                _ing("Cebolla", 2, "piezas", CAT_VEG),
                _ing("Aceite de coco", 60, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sazonar la carne molida de res con la cebolla picada, sal con ajo y pimienta negra, y extender sobre molde engrasado con aceite de coco.",
                "Rellenar el centro con las espinacas salteadas mezcladas con el queso ricotta, cerrar el pastel de carne y cubrir con el queso manchego.",
                "Hornear a 185°C por 22 minutos hasta gratinar.",
            ],
        ),
        side=_course(
            title="Cuscús Rústico de Coliflor Salteado al Tomillo y Aceite de Oliva VEVO",
            technique="skillet_cauliflower_couscous",
            note="Guarnición ligera sin lácteos ni mantequilla ([R2]): coliflor finamente picada tipo cuscús salteada al sartén con tomillo de alacena y aceite de oliva.",
            thermo="Salteado rápido en seco con aceite de oliva a 175°C por 5 minutos manteniendo textura al dente.",
            flavor="Notas aromáticas de coliflor al tomillo y aceite de oliva extra virgen.",
            texture="Grano vegetal suelto y dorado tipo cuscús.",
            ccp="Cero lácteos ni mantequilla en la guarnición.",
            ingredients=[
                _ing("Coliflor", 480, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Picar finamente los floretes de coliflor hasta obtener textura de cuscús rústico.",
                "Saltear en sartén con aceite de oliva, tomillo y sal de mar durante 5 minutos.",
            ],
        ),
    )

    d5_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.8, 5.9,
        starter=_course(
            title="Medallones de Calabacita Tierna Braseados en Caldo de Leche de Coco y Romero de la Granja",
            technique="braised_zucchini_medallions",
            note="Medallones enteros de calabacita braseados (0% crema licuada) en caldo de agua purificada, leche de coco de alacena y romero de la granja.",
            thermo="Braseado a 92°C por 6 minutos conservando los medallones enteros al dente.",
            flavor="Suavidad vegetal de la calabacita braseada con leche de coco y perfume de romero de la granja.",
            texture="Medallones firmes de calabacita en caldo aromático de coco.",
            ccp="Servir los medallones enteros sin licuar.",
            ingredients=[
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("Calabacitas", 480, "g", CAT_VEG),
                _ing("Leche de coco", 240, "ml", CAT_FAT),
                _ing("Romero", 12, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar ligeramente los medallones gruesos de calabacita con aceite de oliva y romero de la granja.",
                "Incorporar el agua purificada, la leche de coco de alacena y sal de mar, y brasear 6 minutos manteniendo los medallones enteros.",
            ],
        ),
        main=_course(
            title="Croquetas Doradas de Lomo de Atún de Alacena y Queso Ricotta al Sartén en Aceite de Coco con Nuez Pecana sobre Pepino al Limón Real",
            technique="ricotta_croquette_pan_sear",
            note="Porción clínica completa de atún en agua de alacena (690 g = 115 g/comensal en 1 solo servicio) ligada con queso ricotta (180 g, 0 huevos) en croquetas doradas al sartén en aceite de coco con nuez pecana sobre pepino.",
            thermo="Moldeado en frío de la masa de atún y ricotta y dorado en sartén con aceite de coco a 175°C por 3.5 minutos por lado.",
            flavor="Atún dorado y cremoso por el queso ricotta con nuez pecana de la granja y pepino al limón real.",
            texture="Croquetas doradas por fuera y suaves por dentro acompañadas de láminas hidratantes de pepino.",
            ccp="Ligar las croquetas con queso ricotta drenado sin usar huevo (preservando la invariante [R12] de 126 huevos).",
            archetype="atun_croquetas_ricotta_sarten",
            ingredients=[
                _ing("Atún en agua", 690, "g", CAT_PROT),
                _ing("Queso ricotta", 180, "g", CAT_DAIRY),
                _ing("Nuez pecana", 120, "g", CAT_FAT),
                _ing("Pepino", 420, "g", CAT_VEG),
                _ing("Aceite de coco", 60, "g", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Drenar el atún de alacena e integrar con el queso ricotta, la nuez pecana finamente picada, sal de mar y pimienta negra hasta formar croquetas firmes.",
                "Dorar las croquetas en sartén con aceite de coco durante 3.5 minutos por lado hasta formar una corteza dorada.",
                "Servir las croquetas calientes sobre láminas de pepino aliñadas con jugo de limón real.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla, Canela y Limón de la Granja (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="herbal_infusion",
            note="Tisana nocturna de manzanilla, canela y limón real con la Toma 3 de AminoSinergix®.",
            thermo="Infusión a 85°C templada a ≤60°C.",
            flavor="Manzanilla floral con canela y limón.",
            texture="Bebida cálida.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y la canela en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C, añadir limón de la granja y disolver AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 6: SÁBADO
    # Veg families: Desayuno (calabacitas) | Comida (lechuga, espinacas, champinon) | Cena (coliflor)
    # =========================================================================
    d6_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.5,
        starter=_course(
            title="Macerado de Fresas en Brunoise a la Vainilla con Semillas de Chía, Nuez de la India y Nuez Pecana",
            technique="brunoise_berry_maceration",
            note="Fresas picadas en brunoise maceradas sin lácteos con extracto de vainilla, semillas de chía orgánicas, nuez de la India y nuez pecana de la granja.",
            thermo="Maceración en frío a 6°C en corte brunoise fino.",
            flavor="Fresa macerada a la vainilla con nuez de la India y nuez pecana.",
            texture="Brunoise jugoso de fresa y crocancia de nueces.",
            ccp="Servir inmediatamente tras el macerado.",
            ingredients=[
                _ing("Fresas", 240, "g", CAT_FRUIT),
                _ing("Semillas de chía orgánicas", 48, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Picar las fresas en brunoise y macerar brevemente con el extracto de vainilla.",
                "Espolvorear las semillas de chía orgánicas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Flan Salado de Huevos al Baño María Gratinado con Queso Manchego y Calabacitas Tiernas",
            technique="bain_marie_savory_flan",
            note="Matriz sedosa tipo flan salado de 3 huevos por comensal cuajada al baño María con medias lunas de calabacita y gratinado de queso manchego de alacena.",
            thermo="Cocción suave al baño María a 165°C durante 14 minutos hasta cuajar el flan salado y fundir el queso manchego.",
            flavor="Suavidad láctea del queso manchego fundido con calabacitas en mantequilla.",
            texture="Estructura tersa de flan salado con cubierta dorada de queso manchego.",
            ccp="Cocinar en baño María para lograr una textura sedosa sin alveolos secos.",
            archetype="huevo_souffle_gratinado",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Queso manchego", 240, "g", CAT_DAIRY),
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear las calabacitas en medias lunas con la mantequilla y distribuir en moldes individuales.",
                "Batir los huevos con sal de mar y pimienta negra, verter sobre las calabacitas y cubrir con el queso manchego rallado.",
                "Cuajar al baño María durante 14 minutos hasta que el flan salado esté firme y gratinado.",
            ],
        ),
        side=_course(
            title="Gelatina Cítrica de Limón Real de la Granja y Canela (4°C) con Fórmula Nootrópica 33Plus®",
            technique="collagen_gel_molding",
            note="Quinta gelatina semanal ([R8]) elaborada con jugo de limón real de la granja, canela y la Toma 2 de MultiSinergix® (0 colisión de fruta con la entrada).",
            thermo="Disolución a 60°C, templado a ≤42°C y gelificación a 4°C.",
            flavor="Cítrico vibrante de limón de la granja con toque de canela.",
            texture="Gel cristalino y firme.",
            ccp="Integrar MultiSinergix® a ≤42°C.",
            ingredients=[
                _ing("Limones", 90, "g", CAT_VEG),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Grenetina", 42, "g", CAT_SUPP),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
            ],
            steps=[
                "Hidratar la grenetina en agua purificada y fundir a 60°C con la canela.",
                "Templar a 40°C, agregar el jugo de limón de la granja y MultiSinergix® (33Plus®), y refrigerar a 4°C.",
            ],
        ),
    )

    d6_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada de Corazones de Lechuga Romana de Alacena a la Plancha con Alcaparras y Limón Real al Aceite de Oliva",
            technique="grilled_romaine_hearts",
            note="Tercera pieza de lechuga romana de alacena (completando las 3 piezas en stock) sellada brevemente en mitades a la plancha con alcaparras, limón de la granja y aceite de oliva sin lácteos ([R2]).",
            thermo="Sellado rápido de los corazones de lechuga a 180°C por 45 segundos conservando el centro crujiente.",
            flavor="Contraste mediterráneo de alcaparras y limón real sobre corazones de lechuga romana.",
            texture="Bordes ligeramente asados y centro crujiente.",
            ccp="Completar exactamente las 3 piezas de lechuga en alacena.",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Alcaparras", 60, "g", CAT_SPICE),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar la lechuga romana de alacena en cuartos longitudinales y sellar brevemente en plancha caliente.",
                "Aliñar con las alcaparras, jugo de limón de la granja, aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Rollos Involtini de Flat Steak Rellenos de Espinacas Tiernas, Romero de la Granja y Sal con Ajo Braseados en Mantequilla al Sartén",
            technique="braised_beef_involtini",
            note="Segunda porción de Flat Steak del ticket Sam's Club (1,080 g = 180 g/comensal, completando 2,160 g de 2,200 g) escalopada y enrollada tipo involtini con relleno de espinacas y romero de la granja, braseada en mantequilla al sartén.",
            thermo="Sellado periférico de los rollos involtini a 180°C y braseado corto tapado en sartén a 140°C durante 6 minutos con mantequilla y sal con ajo.",
            flavor="Jugos concentrados del flat steak braseado con corazón herbal de espinacas, romero de la granja y mantequilla al ajo.",
            texture="Rollos tiernos de res rellenos de hojas de espinaca bañados en su jugo de braseado.",
            ccp="Sellar el cierre de cada involtini primero en la sartén antes de brasear.",
            archetype="res_involtini_braseado",
            ingredients=[
                _ing("Flat steak", 1080, "g", CAT_PROT),
                _ing("Espinacas", 360, "g", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Romero", 12, "g", CAT_VEG),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Filetear el flat steak en láminas anchas, sazonar con sal con ajo y pimienta negra, rellenar con las espinacas y el romero de la granja y enrollar en forma de involtini.",
                "Sellar los rollos involtini en sartén con la mantequilla por todos sus lados y brasear tapados a fuego medio-bajo durante 6 minutos.",
            ],
        ),
        side=_course(
            title="Duxelles Rústica de Champiñones Silvestres Salteados al Tomillo con Limón Real y Aceite de Oliva VEVO",
            technique="skillet_mushroom_duxelles",
            note="Séptima guarnición de Comida 100% distinta ([R4-SIDE] 7/7 vegetales): duxelles rústica de champiñones finamente picados salteados en aceite de oliva extra virgen con tomillo y limón real sin lácteos ni mantequilla ([R2]).",
            thermo="Salteado en sartén a 175°C durante 5 minutos para concentrar el umami del champiñón picado.",
            flavor="Umami terroso de la duxelles de champiñón al tomillo con el toque cítrico del limón real.",
            texture="Duxelles rústica jugosa y dorada.",
            ccp="Cero lácteos ni mantequilla en la guarnición ([R2]) y 7ª hortaliza distinta en guarnición de comida ([R4-SIDE]).",
            ingredients=[
                _ing("Champiñón", 780, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Picar finamente los champiñones para formar una duxelles rústica.",
                "Saltear a fuego vivo en aceite de oliva durante 5 minutos y sazonar con tomillo, jugo de limón real y sal de mar.",
            ],
        ),
    )

    d6_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.0,
        starter=_course(
            title="Potaje Templado de Floretes de Coliflor Enteros y Cebolla en Caldo de Leche de Coco al Orégano",
            technique="chunky_coconut_cauliflower_potage",
            note="Potaje rústico en trozos (no licuado en crema) elaborado con floretes pequeños de coliflor al dente, cebolla de alacena, leche de coco y orégano.",
            thermo="Cocción suave en caldo a 92°C por 6 minutos manteniendo los floretes enteros al dente.",
            flavor="Caldo aromático de leche de coco, cebolla acitronada y orégano con floretes de coliflor.",
            texture="Caldo sedoso con floretes enteros firmes de coliflor (0% crema/puré).",
            ccp="Completar exactamente las 8 piezas de cebolla disponibles en alacena.",
            ingredients=[
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("Coliflor", 660, "g", CAT_VEG),
                _ing("Cebolla", 2, "piezas", CAT_VEG),
                _ing("Leche de coco", 240, "ml", CAT_FAT),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Acitronar la cebolla de alacena finamente picada en aceite de oliva con orégano y sal de mar.",
                "Incorporar el agua purificada, la leche de coco y los floretes pequeños de coliflor enteros, y cocer 6 minutos al dente sin licuar.",
            ],
        ),
        main=_course(
            title="Quenelles Templadas de Queso Ricotta y Queso Cottage al Orégano sobre Espejo de Yogur Griego de Alacena con Nuez Pecana, Germinado y Aceite de Oliva",
            technique="warm_herb_quenelles",
            note="Cena proteica láctea de alta biodisponibilidad: quenelles moldeadas con dos cucharas de queso ricotta (360 g) y queso cottage (480 g) al orégano, servidas sobre espejo extendido de yogur griego de alacena (480 g) con nuez pecana y germinado.",
            thermo="Templado suave de la mezcla de ricotta y cottage a 38°C y moldeado en quenelles sobre espejo frío de yogur griego a 8°C.",
            flavor="Espejo ácido-lácteo de yogur griego de alacena con quenelles herbales de ricotta y cottage al orégano, aceite de oliva y nuez pecana.",
            texture="Quenelles sedosas sobre espejo cremoso con crocancia de nuez pecana de la granja y brotes de germinado.",
            ccp="Completar los 480 g de germinado del ticket Sam's Club y los 480 g de queso cottage de alacena.",
            archetype="quenelles_ricotta_cottage_espejo_yogur",
            ingredients=[
                _ing("Queso cottage", 480, "g", CAT_DAIRY),
                _ing("Queso ricotta", 360, "g", CAT_DAIRY),
                _ing("Yogur griego", 480, "g", CAT_DAIRY),
                _ing("Nuez pecana", 120, "g", CAT_FAT),
                _ing("Germinado", 60, "g", CAT_VEG),
                _ing("Aceite de oliva", 36, "ml", CAT_FAT),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Extender el yogur griego de alacena sazonado con una pizca de sal de mar formando un espejo circular en el fondo del plato.",
                "Integrar el queso ricotta y el queso cottage drenado con orégano y moldear quenelles ovaladas con dos cucharas tibias.",
                "Disponer las quenelles sobre el espejo de yogur griego y coronar con el germinado de alacena, la nuez pecana de la granja y aceite de oliva extra virgen.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla, Hierbas Finas y Limón de la Granja (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="herbal_infusion",
            note="Séptima tisana nocturna de manzanilla de alacena (42 g totales de 50 g en stock) con hierbas finas, limón real y la Toma 3 de AminoSinergix®.",
            thermo="Infusión a 85°C templada a ≤60°C.",
            flavor="Manzanilla floral y hierbas finas con limón de la granja.",
            texture="Infusión cálida.",
            ccp="Completar los 210 g de AminoSinergix® en recetas (420 g con las 4 tomas de protocolo).",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Hierbas finas", 3, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y las hierbas finas en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C, añadir jugo de limón de la granja y disolver AminoSinergix® (34Plus®).",
            ],
        ),
    )

    meals_by_day = [
        [d0_b, d0_l, d0_d],
        [d1_b, d1_l, d1_d],
        [d2_b, d2_l, d2_d],
        [d3_b, d3_l, d3_d],
        [d4_b, d4_l, d4_d],
        [d5_b, d5_l, d5_d],
        [d6_b, d6_l, d6_d],
    ]

    for idx, d_meta in enumerate(day_entries):
        d_obj = copy.deepcopy(d_meta)
        d_obj["meals"] = meals_by_day[idx]
        days_out.append(d_obj)

    return days_out


# =============================================================================
# V17.0 — CÓRTEX DEL HEPTÁGONO CULINARIO T.I.L.O.® (7 ESCUELAS DE RESTAURANTE)
# =============================================================================
def _build_heptagon_cycle_a_days(day_entries: List[Dict[str, Any]], target_week: int = 45) -> List[Dict[str, Any]]:
    """
    Construye los 7 días del Heptágono Culinario T.I.L.O.® (Rotación A: Semanas 45, 49, 53, 57...),
    asignando 1 Escuela Culinaria por día de la semana (Escuelas 1 a 7), con:
      - 126 huevos exactos (18 por desayuno, 0 en comidas y cenas).
      - 7 vegetales distintos en las 7 guarniciones de Comida ([R4-SIDE] 7/7).
      - Cero repetición de títulos, arquetipos, ADN estructural 4D ni Jaccard >= 0.60 contra S41-S44.
      - Frontera Sábado(W-1) -> Domingo(W) validada ([R9]).
    """
    days_out: List[Dict[str, Any]] = []

    # =========================================================================
    # DÍA 0: DOMINGO — 🇲🇽 ESCUELA 1: ANTOJO Y DESAYUNO MEXICANO DE AUTOR (Inspiración Nizú)
    # Veg families: Desayuno (morron) | Comida (calabacitas, ejotes) | Cena (pepino, champinon, espinacas)
    # =========================================================================
    d0_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Espejo de Zarzamora Macerada al Limón Real con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="citrus_blackberry_maceration",
            note="Entrada matutina 0% lácteos ([R4.6]) con zarzamora macerada al limón de la granja, semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Maceración en frío a 6°C para preservar antocianinas.",
            flavor="Contraste ácido de zarzamora y limón real con semillas y nueces mixtas, nuez pecana y nuez de la India.",
            texture="Fruta firme con crocancia de semillas y nueces.",
            ccp="Cero lácteos en la entrada frutal ([R4.6]).",
            ingredients=[
                _ing("Zarzamora", 170, "g", CAT_FRUIT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Semillas y nueces mixtas", 100, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Disponer la zarzamora desinfectada en copas frías y rociar con jugo de limón de la granja.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Huevos Peyis Estrellados Bañados en Salsa Fundente de 4 Quesos (Queso Manchego, Queso Cottage, Queso Doble Crema y Queso Philadelphia) con Juliana de Pimiento Morrón Asado",
            technique="peyis_three_cheese_skillet",
            note="Escuela 1 (Inspiración Nizú): 3 huevos estrellados por comensal (18 piezas) bañados en salsa fundente de queso manchego, queso cottage procesado en pasta tersa, queso doble crema y queso Philadelphia con juliana de pimiento morrón asado.",
            thermo="Fusión lenta de los 4 quesos a 78°C y fritura limpia de los huevos en mantequilla a 145°C con yema cremosa.",
            flavor="Riqueza láctea cuádruple (manchego, cottage procesado, doble crema y Philadelphia) con el dulzor ahumado del pimiento morrón asado y pimienta negra.",
            texture="Yemas líquidas y claras tiernas cubiertas por emulsión aterciopelada de 4 quesos.",
            ccp="No hervir la salsa de quesos para evitar separación lipídica.",
            archetype="huevo_peyis_tres_quesos",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Queso manchego", 90, "g", CAT_DAIRY),
                _ing("Queso cottage", 180, "g", CAT_DAIRY),
                _ing("Queso doble crema", 160, "g", CAT_DAIRY),
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Morrón", 1, "piezas", CAT_VEG),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Coloca el Queso cottage en un colador fino durante 2 minutos para escurrir el exceso de suero líquido y después licúalo o procésalo durante 10 a 15 segundos. Obtendrás una pasta tersa, sin grumos e idéntica a la ricota, con mayor estructura y proteína limpia para tu platillo.",
                "Asar y cortar el pimiento morrón en juliana fina y saltear en mantequilla.",
                "Fundir a fuego suave el queso manchego, la pasta tersa de queso cottage, el queso doble crema y el queso Philadelphia hasta obtener una salsa tersa.",
                "Estrellar los 18 huevos en sartén con mantequilla, sazonar con sal de mar y pimienta negra recién molida, y bañar con la salsa caliente de 4 quesos y la juliana de morrón.",
            ],
        ),
        side=_course(
            title="Gelatina Artesanal de Flor de Jamaica y Canela (4°C) con Fórmula Nootrópica 33Plus®",
            technique="collagen_hibiscus_gel",
            note="Primera gelatina matutina semanal ([R8]) de Jamaica de Granja El Herami y canela con colágeno hidrolizado y la Toma 2 de MultiSinergix®.",
            thermo="Hidratación y fusión a 60°C, templado a ≤42°C y gelificación a 4°C.",
            flavor="Notas florales de Jamaica y canela.",
            texture="Gel firme y cristalino a 4°C.",
            ccp="Incorporar MultiSinergix® a ≤42°C.",
            ingredients=[
                _ing("Jamaica", 24, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Grenetina", 16, "g", CAT_SUPP),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la Jamaica de la granja y la canela en agua purificada e hidratar la grenetina.",
                "Templar a 40°C, disolver MultiSinergix® (33Plus®) y refrigerar en moldes a 4°C.",
            ],
        ),
    )

    d0_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.8,
        starter=_course(
            title="Consomé Tatemado de Jitomate, Cebolla, Ajo y Cilantro de la Granja en Fondo Claro de Pollo al Aceite de Oliva",
            technique="charred_tomato_clear_consomme",
            note="Entrada ligera y desinflamatoria sin lácteos ([R2]) con jitomate, cebolla y ajo tatemados que prepara el paladar para las Enchiladas Espuma de la Escuela 1.",
            thermo="Asado de jitomate, cebolla y dientes de ajo e infusión suave en fondo claro de pollo a 90°C.",
            flavor="Caldo limpio con notas tatemadas de jitomate, ajo asado y cilantro de la granja.",
            texture="Consomé diáfano y reconfortante.",
            ccp="Servir a 72°C libre de cremas y quesos ([R2]).",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Cilantro", 18, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Tatemar el jitomate, la cebolla y los dientes de ajo e infusionar en el fondo claro de pollo caliente por 8 minutos.",
                "Perfumar con cilantro de la granja picado, aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Rollos Estilo Enchiladas Espuma de Pechuga de Pavo y Calabacitas Tiernas Bañados en Salsa Cremosa de Aguacate Hass, Tomate y Cilantro Gratinados con Queso Manchego y Queso Doble Crema",
            technique="avocado_foam_keto_enchiladas",
            note="Escuela 1 (Inspiración Nizú): sustitución cetogénica de tortilla de maíz por láminas tiernas de calabacita y pechuga de pavo enrolladas, bañadas en salsa emulsionada de aguacate Hass, tomate verde y cilantro con gratinado de queso manchego y queso doble crema (0 huevos en comida [R12]).",
            thermo="Horneado y gratinado corto a 185°C por 6 minutos sobre la salsa aterciopelada de aguacate y tomate.",
            flavor="Cremosidad herbácea de aguacate Hass, tomate y cilantro de la granja con costra fundida de queso manchego y queso doble crema.",
            texture="Rollos jugosos de pavo y calabacita bajo cubierta gratinada.",
            ccp="Única presencia diaria de aguacate ([R5]) y centro térmico de 74°C.",
            archetype="pavo_enchiladas_espuma_aguacate",
            ingredients=[
                _ing("Pechuga de pavo", 700, "g", CAT_PROT),
                _ing("Calabacitas", 280, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Tomate", 180, "g", CAT_VEG),
                _ing("Queso doble crema", 140, "g", CAT_DAIRY),
                _ing("Queso manchego", 90, "g", CAT_DAIRY),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar las láminas de pechuga de pavo y calabacita en aceite de coco neutro y formar rollos tipo enchilada.",
                "Emulsionar el tomate cocido con la pulpa de aguacate Hass, cilantro de la granja y sal de mar hasta obtener una salsa espuma.",
                "Bañar los rollos con la salsa, cubrir con queso manchego y queso doble crema desmoronado, y gratinar 6 minutos.",
            ],
        ),
        side=_course(
            title="Ejotes Tiernos al Vapor Salteados al Limón Real, Orégano y Aceite de Oliva VEVO",
            technique="steamed_citrus_green_beans",
            note="Primera guarnición de Comida ([R4-SIDE] 1/7: ejotes) libre de lácteos ([R2]).",
            thermo="Vapor a 96°C por 5 minutos y salteado rápido en aceite de oliva.",
            flavor="Frescura herbal de ejotes con limón real y orégano.",
            texture="Ejotes crujientes al dente.",
            ccp="Cero lácteos en la guarnición ([R2]).",
            ingredients=[
                _ing("Ejotes", 240, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los ejotes al vapor durante 5 minutos manteniendo su firmeza.",
                "Aliñar con aceite de oliva extra virgen, jugo de limón de la granja, orégano y sal de mar.",
            ],
        ),
    )

    d0_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.2,
        starter=_course(
            title="Ensalada Nocturna de Lechuga Romana y Pepino en Rodajas Finas con Limón Real, Orégano y Aceite de Oliva",
            technique="crisp_cucumber_oregano_salad",
            note="Ensalada crujiente y alcalina sin lácteos ([R2]) con hojas de lechuga romana, pepino en rodajas, limón real y orégano.",
            thermo="Emplatado en frío a 8°C.",
            flavor="Acidez limpia de limón real con notas herbales de orégano sobre lechuga y pepino.",
            texture="Hojas de lechuga y rodajas crujientes e hidratantes de pepino.",
            ccp="Laminar y aderezar al momento de servir.",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear las hojas de lechuga romana y cortar el pepino en rodajas delgadas.",
                "Aderezar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Dobladitas Keto en Costra Dorada de Queso Manchego al Comal Rellenas de Pechuga de Pollo Deshebrada, Champiñones Salteados al Ajo, Queso Cottage, Queso Doble Crema, Queso Philadelphia, Yogur Griego, Espinacas, Nuez Pecana y Cilantro",
            technique="cheese_crust_keto_dobladitas",
            note="Escuela 1 (Inspiración Nizú): dobladitas cetogénicas formando la tortilla con costra dorada de queso manchego (150 g) al comal, rellenas de pechuga de pollo deshebrada (470 g), champiñones salteados al ajo, queso cottage procesado en pasta tersa (240 g), queso doble crema (140 g), queso Philadelphia (120 g), emulsión de yogur griego (240 g), espinacas, nuez pecana de la granja y cilantro (cumpliendo [R9]: pavo en Comida -> pollo en Cena).",
            thermo="Fundido y dorado de la costra de queso manchego en comal a 170°C hasta lograr pliegue flexible y crujiente sobre el relleno de pechuga de pollo, cottage procesado, doble crema, Philadelphia y yogur griego.",
            flavor="Umami de pechuga de pollo dorada y champiñón salteado al ajo con quesos (manchego, cottage procesado, doble crema y Philadelphia), yogur griego, espinacas, nuez pecana y cilantro.",
            texture="Exterior crujiente de queso dorado al comal con interior jugoso de pollo deshebrado, hongos y nuez pecana.",
            ccp="Doblar la costra de queso manchego en caliente sobre el relleno de pollo (74°C) y champiñones.",
            archetype="dobladitas_ines_champinon",
            ingredients=[
                _ing("Pechuga de pollo", 470, "g", CAT_PROT),
                _ing("Champiñón", 250, "g", CAT_VEG),
                _ing("Espinacas", 300, "g", CAT_VEG),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Yogur griego", 240, "g", CAT_DAIRY),
                _ing("Queso manchego", 150, "g", CAT_DAIRY),
                _ing("Queso doble crema", 140, "g", CAT_DAIRY),
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Coloca el Queso cottage en un colador fino durante 2 minutos para escurrir el exceso de suero líquido y después licúalo o procésalo durante 10 a 15 segundos. Obtendrás una pasta tersa, sin grumos e idéntica a la ricota, con mayor estructura y proteína limpia para tu platillo.",
                "Saltear la pechuga de pollo deshebrada junto con el ajo picado, los champiñones fileteados y las espinacas en aceite de coco neutro con cilantro de la granja, orégano, sal de mar y pimienta negra, e integrar la pasta tersa de queso cottage, el queso doble crema, el queso Philadelphia, el yogur griego y la nuez pecana picada.",
                "Formar discos de queso manchego rallado sobre el comal caliente hasta dorar ligeramente, rellenar con el guiso de pollo, champiñones y quesos, y doblar en media luna.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla y Canela (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="chamomile_cinnamon_infusion",
            note="Primera tisana nocturna libre de teína con la Toma 3 de AminoSinergix®.",
            thermo="Infusión a 85°C templada a ≤60°C.",
            flavor="Notas suaves de manzanilla y canela.",
            texture="Infusión cálida y sedante.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y la canela en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C e incorporar AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 1: LUNES — 🇺🇸 ESCUELA 2: BRUNCH & GRILL AMERICANO CLÁSICO (Inspiración IHOP)
    # Veg families: Desayuno (champinon, espinacas) | Comida (lechuga, morron, brocoli) | Cena (calabacitas)
    # =========================================================================
    d1_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.3,
        starter=_course(
            title="Copa de Granadas de la Granja Maceradas a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="vanilla_pomegranate_maceration",
            note="Arilos de granada de la granja con extracto de vainilla, semillas y nueces mixtas, nuez de la India y nuez pecana sin lácteos ([R4.6]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Aroma de vainilla y granada rubí de la granja con semillas y nueces mixtas tostadas.",
            texture="Arilos jugosos de granada con semillas y nuez pecana.",
            ccp="Cero lácteos en la entrada frutal.",
            ingredients=[
                _ing("Granadas", 150, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 100, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Desgranar las granadas de la granja y perfumar los arilos con extracto de vainilla en tazones individuales.",
                "Añadir las semillas y nueces mixtas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Crepas Florentinas (100% Huevo sin Harina) Rellenas de Champiñones Salteados, Espinacas y Cebolla, Cubiertas en Emulsión Holandesa de Mantequilla y Limón Real",
            technique="florentine_egg_crepe_hollandaise",
            note="Escuela 2 (Inspiración IHOP): crepas elaboradas 100% con huevo batido sin harinas, rellenas de champiñones salteados, espinacas y cebolla, bañadas en emulsión holandesa de mantequilla y limón real.",
            thermo="Cocción de láminas finas de huevo a 140°C y emulsión holandesa tibia a 58°C.",
            flavor="Clásico brunch americano florentino con acidez cítrica de holandesa en mantequilla.",
            texture="Crepa elástica y sedosa rellena de champiñones y espinacas.",
            ccp="Emulsionar la mantequilla con el limón real a baja temperatura.",
            archetype="huevo_crepa_florentina_holandesa",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Champiñón", 220, "g", CAT_VEG),
                _ing("Espinacas", 300, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Mantequilla", 72, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Extender porciones de huevo batido en sartén antiadherente para formar crepas finas sin harina.",
                "Saltear los champiñones, las espinacas y la cebolla picada en la mitad de la mantequilla con pimienta negra recién molida y rellenar las crepas.",
                "Emulsionar el resto de la mantequilla tibia con jugo de limón de la granja y sal de mar, y napar las crepas florentinas.",
            ],
        ),
        side=_course(
            title="Gelatina Cítrica de Limón Real y Romero de la Granja (4°C) con Fórmula Nootrópica 33Plus®",
            technique="citrus_rosemary_collagen_gel",
            note="Segunda gelatina matutina ([R8]) con limón de la granja, romero y la Toma 2 de MultiSinergix®.",
            thermo="Gelificación a 4°C tras integrar MultiSinergix® a ≤42°C.",
            flavor="Cítrico herbal de limón real y romero.",
            texture="Gel firme a 4°C.",
            ccp="Proteger termolabilidad a ≤42°C.",
            ingredients=[
                _ing("Limones", 90, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Grenetina", 16, "g", CAT_SUPP),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar el romero en agua purificada, hidratar la grenetina y templar a 40°C.",
                "Añadir el jugo de limón real y MultiSinergix® (33Plus®), y refrigerar a 4°C.",
            ],
        ),
    )

    d1_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.2, 6.5,
        starter=_course(
            title="Ensalada House Grill de Lechuga Romana con Jitomate, Alcaparras, Limón Real y Aceite de Oliva",
            technique="american_house_green_salad",
            note="Ensalada crujiente sin lácteos ([R2]) con hojas de lechuga romana, jitomate, alcaparras y vinagreta cítrica.",
            thermo="Ensamble en frío a 8°C.",
            flavor="Acidez vibrante de alcaparras y limón real sobre lechuga crujiente.",
            texture="Hojas enteras crujientes.",
            ccp="Aderezar al momento de emplatar.",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Alcaparras", 36, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga romana y el jitomate en gajos.",
                "Aliñar con las alcaparras, jugo de limón de la granja, aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Philly Cheese Steak Keto al Skillet de Hierro con Tiras de Flat Steak Marinadas a la Mostaza y Ajo, Juliana de Pimiento Morrón, Cebolla Asada y Costra Fundida de Queso Manchego",
            technique="philly_cheese_steak_skillet",
            note="Escuela 2 (Inspiración IHOP): clásico Philly Cheese Steak servido en sartén de hierro sin pan, con tiras jugosas de flat steak marinadas a la mostaza y ajo, pimiento morrón, cebolla caramelizada y queso manchego fundido.",
            thermo="Sellado a 195°C en hierro fundido y gratinado del queso manchego a 180°C.",
            flavor="Jugos tostados de res con marinada de mostaza y ajo, pimiento morrón, cebolla asada y queso manchego fundido.",
            texture="Tiras tiernas de flat steak cubiertas por manto fundente de queso.",
            ccp="Sellar a fuego vivo para conservar los jugos internos de la res (68°C).",
            archetype="res_philly_cheese_steak_skillet",
            ingredients=[
                _ing("Flat steak", 645, "g", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Queso manchego", 90, "g", CAT_DAIRY),
                _ing("Mostaza", 60, "g", CAT_SPICE),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear en el skillet con mantequilla la cebolla fileteada, el ajo picado y la juliana de pimiento morrón hasta dorar.",
                "Incorporar las tiras de flat steak marinadas con mostaza, sal con ajo y pimienta negra, sellar a fuego alto y cubrir con el queso manchego hasta fundir.",
            ],
        ),
        side=_course(
            title="Floretes de Brócoli al Vapor con Limón Real, Orégano y Aceite de Oliva VEVO",
            technique="steamed_oregano_broccoli",
            note="Segunda guarnición de Comida ([R4-SIDE] 2/7: brócoli) libre de lácteos ([R2]).",
            thermo="Vapor corto a 96°C por 4 minutos.",
            flavor="Brócoli al dente con notas herbales de orégano y limón real.",
            texture="Floretes firmes y crujientes.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Brócoli", 600, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los floretes de brócoli al vapor durante 4 minutos.",
                "Aderezar con aceite de oliva extra virgen, jugo de limón de la granja, orégano y sal de mar.",
            ],
        ),
    )

    d1_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.8, 6.0,
        starter=_course(
            title="Caldo Claro Americano de Fondo de Pollo al Orégano y Limón Real",
            technique="clear_american_poultry_broth",
            note="Caldo reconfortante sin lácteos ([R2]) que antecede a los Zoodles Alfredo.",
            thermo="Infusión suave a 90°C.",
            flavor="Fondo claro de pollo con orégano y limón de la granja.",
            texture="Caldo limpio y ligero.",
            ccp="Servir caliente a 72°C sin grasas pesadas.",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Calentar el fondo claro de pollo con orégano y sal de mar.",
                "Servir con unas gotas de limón de la granja y aceite de oliva.",
            ],
        ),
        main=_course(
            title="Zoodles Alfredo de Calabacita con Fajitas de Pechuga de Pavo en Salsa Cremosa de Queso Cottage, Crema Ácida y Mantequilla al Ajo",
            technique="alfredo_turkey_zoodles_skillet",
            note="Escuela 2 (Inspiración IHOP): sustitución cetogénica de fettuccine por espirales (zoodles) de calabacita al dente con fajitas de pechuga de pavo en salsa Alfredo de queso cottage procesado en pasta tersa, crema ácida, ajo y mantequilla.",
            thermo="Salteado de pechuga de pavo a 74°C y ligado de la salsa Alfredo a 75°C sobre zoodles tiernos.",
            flavor="Salsa Alfredo cremosa de queso cottage procesado y mantequilla al ajo envolviendo los zoodles de calabacita.",
            texture="Fajitas jugosas de pavo sobre espirales firmes de calabacita.",
            ccp="Saltear los zoodles solo 90 segundos para evitar que suelten agua.",
            archetype="pavo_alfredo_mushroom_zoodles",
            ingredients=[
                _ing("Pechuga de pavo", 700, "g", CAT_PROT),
                _ing("Calabacitas", 280, "g", CAT_VEG),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Crema ácida", 180, "g", CAT_DAIRY),
                _ing("Mantequilla", 36, "g", CAT_FAT),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Coloca el Queso cottage en un colador fino durante 2 minutos para escurrir el exceso de suero líquido y después licúalo o procésalo durante 10 a 15 segundos. Obtendrás una pasta tersa, sin grumos e idéntica a la ricota, con mayor estructura y proteína limpia para tu platillo.",
                "Cortar las calabacitas en espirales tipo zoodles y dorar las fajitas de pechuga de pavo en mantequilla con ajo finamente picado, sal con ajo y pimienta negra.",
                "Integrar la pasta tersa de queso cottage y la crema ácida a fuego bajo para formar la salsa Alfredo al ajo y envolver los zoodles por 90 segundos.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla, Limón Real y Clavo de Olor (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="chamomile_clove_infusion",
            note="Segunda tisana nocturna con la Toma 3 de AminoSinergix®.",
            thermo="Infusión templada a ≤60°C.",
            flavor="Manzanilla aromática con toque especiado de clavo y limón real.",
            texture="Infusión cálida.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Clavo de olor", 2, "g", CAT_SPICE),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y el clavo de olor en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C, añadir jugo de limón real y disolver AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 2: MARTES — 🌴 ESCUELA 3: ALTA COCINA DEL SURESTE YUCATECO-TABASQUEÑO (Inspiración El Teapaneco)
    # Veg families: Desayuno (ninguno) | Comida (pepino, morron, nopales) | Cena (espinacas)
    # =========================================================================
    d2_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Carpaccio de Fresas a la Canela con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="cinnamon_strawberry_carpaccio",
            note="Láminas de fresa sin lácteos ([R4.6]) con canela molida, semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Emplatado en frío a 6°C.",
            flavor="Fresas aromáticas a la canela con semillas y nueces mixtas y nuez pecana de la granja.",
            texture="Láminas finas de fresa con crocancia de semillas y nueces.",
            ccp="Cero lácteos en la entrada frutal.",
            ingredients=[
                _ing("Fresas", 300, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 100, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Filetear las fresas en láminas tipo carpaccio y espolvorear con canela molida.",
                "Distribuir las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Huevos Motuleños Keto sobre Costra Crujiente de Queso Manchego y Queso Doble Crema al Comal con Salsa Yucateca de Jitomate Asado, Cebolla y Cilantro",
            technique="yucatecan_motulenos_cheese_crust",
            note="Escuela 3 (Inspiración El Teapaneco): versión cetogénica de los Huevos Motuleños sustituyendo la tortilla frita por una costra crujiente de queso manchego y queso doble crema al comal, coronada con 3 huevos por comensal y salsa tatemada de jitomate, cebolla y cilantro.",
            thermo="Costra de queso manchego dorada a 175°C y huevos estrellados en mantequilla a 145°C.",
            flavor="Sazón yucateca de jitomate asado y cilantro sobre costra dorada de queso manchego y queso doble crema.",
            texture="Base crujiente de queso con yema cremosa y salsa roja tatemada.",
            ccp="Dorar la costra de queso manchego hasta que sea autosoportante.",
            archetype="huevo_motulenos_costra_queso",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Queso doble crema", 140, "g", CAT_DAIRY),
                _ing("Queso manchego", 110, "g", CAT_DAIRY),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Fundir y dorar el queso manchego en el comal formando 6 costras circulares crujientes.",
                "Asar el jitomate y la cebolla y moler con cilantro de la granja y sal de mar para la salsa motuleña.",
                "Estrellar los 18 huevos en mantequilla, montar sobre las costras de queso manchego, bañar con la salsa caliente y coronar con queso doble crema desmoronado.",
            ],
        ),
        side=_course(
            title="Gelatina Cristalina de Limón Real y Vainilla (4°C) con Fórmula Nootrópica 33Plus®",
            technique="lemon_vanilla_collagen_gel",
            note="Tercera gelatina matutina ([R8]) con limón de la granja, vainilla y MultiSinergix®.",
            thermo="Gelificación a 4°C tras incorporación a ≤42°C.",
            flavor="Cítrico suave a la vainilla.",
            texture="Gel terso a 4°C.",
            ccp="Integrar MultiSinergix® a ≤42°C.",
            ingredients=[
                _ing("Limones", 90, "g", CAT_VEG),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Grenetina", 16, "g", CAT_SUPP),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
            ],
            steps=[
                "Hidratar y fundir la grenetina en agua purificada y templar a 40°C.",
                "Agregar el jugo de limón real, el extracto de vainilla y MultiSinergix® (33Plus®), y refrigerar a 4°C.",
            ],
        ),
    )

    d2_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.1, 6.3,
        starter=_course(
            title="Ensalada Sureste de Lechuga Romana, Pepino, Cilantro de la Granja y Limón Real al Aceite de Oliva",
            technique="southeast_cucumber_herb_salad",
            note="Ensalada verde alcalina sin lácteos ([R2]), con hojas de lechuga romana, pepino y cilantro de la granja para acompañar el Lomo de Salmón Estilo Alda.",
            thermo="Servicio en frío a 8°C.",
            flavor="Frescura cítrica de lechuga romana, pepino, cilantro de la granja y aceite de oliva.",
            texture="Hojas de lechuga y medias lunas crujientes de pepino.",
            ccp="Cero mantequilla ni lácteos ([R2] Regla 2.3).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga romana, cortar el pepino en medias lunas y mezclar con el cilantro de la granja finamente picado.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Lomo de Salmón Estilo Alda al Sartén sobre Espejo de Queso Philadelphia, Láminas de Aguacate Hass, Alcaparras, Limón Real y Hierbas Finas en Mantequilla",
            technique="alda_bistro_salmon_philadelphia_mirror",
            note="Lomo de salmón descongelado en punto óptimo sellado en mantequilla con pimienta negra, servido sobre espejo cremoso de queso Philadelphia, láminas de aguacate Hass ([R5]), alcaparras, limón real y hierbas finas.",
            thermo="Sellado del salmón por el lado de la piel a 175°C hasta 63°C internos sobre espejo templado de Philadelphia.",
            flavor="Armonía bistró entre el salmón en mantequilla, el aguacate Hass, la acidez de las alcaparras y el queso Philadelphia.",
            texture="Piel crujiente y lomo jugoso sobre espejo untuoso con láminas de aguacate.",
            ccp="No sobrecocinar el salmón (63°C internos) para preservar sus ácidos grasos Omega-3; única presencia diaria de aguacate ([R5]).",
            archetype="salmon_estilo_alda_philadelphia_alcaparras",
            ingredients=[
                _ing("Lomo de salmón", 600, "g", CAT_PROT),
                _ing("Queso Philadelphia", 180, "g", CAT_DAIRY),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Alcaparras", 42, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Hierbas finas", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Acremar el queso Philadelphia tibio con jugo de limón real y hierbas finas para formar el espejo en el plato.",
                "Sellar el lomo de salmón en sartén con la mantequilla, sal de mar y pimienta negra, montar sobre el espejo y coronar con las alcaparras y láminas de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Pencas de Nopal de la Granja Asadas al Comal con Orégano, Cilantro y Aceite de Oliva VEVO",
            technique="griddled_farm_cactus_paddles",
            note="Tercera guarnición de Comida ([R4-SIDE] 3/7: nopales) libre de mantequilla y lácteos ([R2]).",
            thermo="Asado en seco al comal a 185°C por 4 minutos por lado.",
            flavor="Notas herbales de nopal de la granja al orégano y aceite de oliva.",
            texture="Pencas tiernas y asadas sin mucílago.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Nopales", 480, "g", CAT_VEG),
                _ing("Cilantro", 18, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar las pencas de nopal de la granja en el comal caliente con sal de mar y orégano.",
                "Terminar con cilantro picado y aceite de oliva extra virgen.",
            ],
        ),
    )

    d2_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Sopa de Lima Yucateca en Fondo Claro de Pollo con Jitomate, Ajo Asado, Hojas de Laurel, Cilantro de la Granja y Limón Real",
            technique="yucatecan_lime_clear_soup",
            note="Escuela 3 (Inspiración El Teapaneco): aromática Sopa de Lima elaborada en fondo claro de pollo con jitomate y ajo asados, hojas de laurel, orégano, cilantro y limón de la granja.",
            thermo="Infusión aromática a 90°C sin frituras ni harinas.",
            flavor="Perfume cítrico del sureste con ajo asado, hojas de laurel, fondo claro de ave y cilantro.",
            texture="Caldo cristalino y sedoso.",
            ccp="Añadir el jugo cítrico al final para evitar amargor.",
            archetype="entrada_sopa_lima_yucateca",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Hojas de laurel", 3, "g", CAT_SPICE),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Infusionar el fondo claro de pollo con jitomate y dientes de ajo asados, hojas de laurel, orégano y aceite de oliva durante 8 minutos.",
                "Perfumar fuera del fuego con jugo de limón de la granja y hojas de cilantro.",
            ],
        ),
        main=_course(
            title="Milanesa de Pechuga de Pollo en Costra Crujiente de Nuez Pecana, Nuez de la India y Semillas y Nueces Mixtas al Horno sobre Cama de Espinacas y Floretes de Brócoli al Aceite de Coco",
            technique="pecan_cashew_crusted_chicken_cutlet",
            note="Escuela 3 (Inspiración El Teapaneco): milanesa cetogénica sin pan molido ni huevo ([R12]), empanizada en polvo tostado de nuez pecana, nuez de la India y semillas y nueces mixtas al horno sobre espinacas y floretes de brócoli.",
            thermo="Horneado por convección a 190°C hasta alcanzar 74°C en centro térmico.",
            flavor="Dorado de nuez pecana de la granja, nuez de la India y semillas y nueces mixtas con espinacas y floretes de brócoli.",
            texture="Costra crujiente de frutos secos con pechuga jugosa y brócoli al dente.",
            ccp="Verificar 74°C internos sin usar huevo en el rebozado ([R12]).",
            archetype="pollo_milanesa_costra_nuez",
            ingredients=[
                _ing("Pechuga de pollo", 600, "g", CAT_PROT),
                _ing("Semillas y nueces mixtas", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 90, "g", CAT_FAT),
                _ing("Brócoli", 450, "g", CAT_VEG),
                _ing("Espinacas", 360, "g", CAT_VEG),
                _ing("Aceite de coco", 48, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Triturar las semillas y nueces mixtas, la nuez pecana y la nuez de la India con sal con ajo, orégano y pimienta negra, y adherir a las milanesas de pechuga de pollo barnizadas con aceite de coco.",
                "Hornear a 190°C durante 14 minutos y servir sobre cama de espinacas y floretes de brócoli salteados.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla y Hierbas Finas (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="chamomile_herbs_infusion",
            note="Tercera tisana nocturna con la Toma 3 de AminoSinergix®.",
            thermo="Infusión templada a ≤60°C.",
            flavor="Manzanilla floral y hierbas finas.",
            texture="Infusión cálida.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Hierbas finas", 3, "g", CAT_SPICE),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y las hierbas finas en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C y disolver AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 3: MIÉRCOLES — 🇪🇸 ESCUELA 4: ASADOR ESPAÑOL Y TAPAS DE CAZUELA (Inspiración Asador Castellano)
    # Veg families: Desayuno (esparragos) | Comida (calabacitas) | Cena (espinacas, morron)
    # =========================================================================
    d3_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.3,
        starter=_course(
            title="Tartar de Zarzamora a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="blackberry_vanilla_tartare",
            note="Zarzamora con vainilla, semillas y nueces mixtas, nuez de la India y nuez pecana sin lácteos ([R4.6]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Zarzamora perfumada a la vainilla con semillas y nueces mixtas y nuez pecana.",
            texture="Dado fino de fruta con semillas.",
            ccp="Cero lácteos en la entrada frutal.",
            ingredients=[
                _ing("Zarzamora", 170, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 100, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Mezclar la zarzamora con el extracto de vainilla en moldes individuales.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Tortilla Española Cetogénica al Sartén de Huevos de Granja Rellena de Nopales Tiernos de la Granja y Triple Cebolla Confitada en Aceite de Coco Neutro",
            technique="castilian_nopales_onion_spanish_tortilla",
            note="Escuela 4 (Inspiración Asador Castellano): tortilla española cetogénica sustituyendo la papa por bastones de nopales tiernos de la granja y triple cebolla confitada en aceite de coco neutro.",
            thermo="Confitado lento en aceite de coco neutro (punto de humo 204°C) a 130°C y cuajado jugoso de la tortilla española a 145°C.",
            flavor="Tradición de taberna castellana con triple cebolla confitada y nopales tiernos de la granja.",
            texture="Exterior dorado y centro jugoso estilo Betanzos.",
            ccp="Voltear la tortilla española con plato tibio manteniendo el corazón tierno.",
            archetype="huevo_tortilla_espanola_calabacita",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Nopales", 200, "g", CAT_VEG),
                _ing("Cebolla", 3, "piezas", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar previamente los bastones de nopales de la granja en comal seco y confitar las 3 cebollas fileteadas en el aceite de coco neutro a fuego suave durante 6 minutos.",
                "Integrar los 18 huevos batidos con sal de mar, la cebolla confitada y los nopales, y cuajar la tortilla española en sartén por ambos lados.",
            ],
        ),
        side=_course(
            title="Gelatina de Flor de Jamaica y Limón Real (4°C) con Fórmula Nootrópica 33Plus®",
            technique="hibiscus_citrus_collagen_gel",
            note="Cuarta gelatina matutina ([R8]) con Jamaica de Granja El Herami, limón real y MultiSinergix®.",
            thermo="Gelificación a 4°C tras integrar a ≤42°C.",
            flavor="Acidez equilibrada de Jamaica y limón de la granja.",
            texture="Gel firme a 4°C.",
            ccp="Proteger MultiSinergix® a ≤42°C.",
            ingredients=[
                _ing("Jamaica", 24, "g", CAT_SPICE),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Grenetina", 16, "g", CAT_SUPP),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la Jamaica de la granja en agua purificada, hidratar la grenetina y templar a 40°C.",
                "Incorporar el jugo de limón real y MultiSinergix® (33Plus®) y refrigerar a 4°C.",
            ],
        ),
    )

    d3_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.2, 6.4,
        starter=_course(
            title="Sopa Castellana de Cebolla Caramelizada y Ajo en Fondo de Res con Hojas de Laurel, Tomillo y Aceite de Coco Neutro",
            technique="castilian_caramelized_onion_soup",
            note="Escuela 4 (Inspiración Asador Castellano): sopa de cebolla y ajo de asador español elaborada en fondo de res casero con hojas de laurel, tomillo y aceite de coco neutro sin pan ni lácteos ([R2]).",
            thermo="Caramelización lenta de la cebolla y ajo a 140°C y hervor suave en fondo de res.",
            flavor="Dulzor natural de cebolla dorada y ajo con fondo de res, hojas de laurel y tomillo.",
            texture="Caldo ambarino con hebras tiernas de cebolla.",
            ccp="Caramelizar la cebolla sin azúcares añadidos.",
            archetype="entrada_sopa_cebolla_castellana",
            ingredients=[
                _ing("Fondo de res", 900, "ml", CAT_SPICE),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Hojas de laurel", 3, "g", CAT_SPICE),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Rehogar la cebolla en pluma fina y el ajo laminado con el aceite de coco neutro, hojas de laurel y tomillo hasta que adquieran tono dorado.",
                "Verter el fondo de res casero, sazonar con sal de mar y hervir suavemente 8 minutos.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra a la Murciana en Cazuela de Jitomate Asado, Ajo, Alcaparras, Aceitunas Manzanilla, Orégano y Aceite de Coco Neutro",
            technique="murcian_fish_claypot_braise",
            note="Escuela 4 (Inspiración Asador Castellano): porción clínica completa de fajitas de mojarra de alacena (900 g = 150 g/comensal) a la murciana cocinada en cazuela con jitomate asado, ajo, alcaparras, aceitunas manzanilla, orégano, pimienta negra y aceite de coco neutro.",
            thermo="Cocción suave en cazuela a 155°C por 8 minutos hasta alcanzar 63°C en el pescado.",
            flavor="Salsa mediterránea española de jitomate, ajo, alcaparras y aceitunas manzanilla.",
            texture="Fajitas de mojarra jugosas en su jugo de cazuela.",
            ccp="No sobrecocinar la mojarra para preservar su textura firme.",
            archetype="pescado_a_la_murciana_cazuela",
            ingredients=[
                _ing("Fajitas de mojarra", 900, "g", CAT_PROT),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Alcaparras", 42, "g", CAT_SPICE),
                _ing("Aceitunas manzanilla", 55, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sofreír el ajo laminado y el jitomate troceado en aceite de coco neutro con las alcaparras, las aceitunas manzanilla, el orégano y la pimienta negra.",
                "Incorporar las fajitas de mojarra en la cazuela, tapar y cocinar 7 minutos a fuego medio.",
            ],
        ),
        side=_course(
            title="Láminas de Calabacitas Asadas al Comal con Romero de la Granja y Aceite de Coco Neutro",
            technique="griddled_rosemary_zucchini_ribbons",
            note="Cuarta guarnición de Comida ([R4-SIDE] 4/7: calabacitas) libre de lácteos.",
            thermo="Sellado en comal a 180°C por 2 minutos por lado.",
            flavor="Calabacitas asadas perfumadas con romero de la granja.",
            texture="Láminas tiernas con marcas de asado.",
            ccp="Cortar longitudinalmente de grosor uniforme.",
            ingredients=[
                _ing("Calabacitas", 280, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Laminar las calabacitas a lo largo y asar en el comal con aceite de coco neutro.",
                "Perfumar con romero de la granja y sal de mar.",
            ],
        ),
    )

    d3_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.2,
        starter=_course(
            title="Ensalada de Lechuga Romana y Hojas de Acelgas de la Granja con Limón Real, Orégano y Aceite de Oliva",
            technique="castilian_chard_citrus_salad",
            note="Entrada verde sin lácteos ([R2]) con doble porción de hojas de lechuga romana y acelgas tiernas de la granja que equilibra los Pimientos Rellenos Gratinados.",
            thermo="Emplatado en frío a 8°C.",
            flavor="Hojas de lechuga romana y acelga tierna de la granja con limón de la granja y orégano.",
            texture="Hojas enteras y tiernas.",
            ccp="Cero lácteos en la entrada ([R2]).",
            ingredients=[
                _ing("Lechuga", 2, "piezas", CAT_VEG),
                _ing("Acelgas", 300, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las 2 piezas de lechuga romana troceadas y las hojas de acelga de la granja en chiffonnade fina en platos fríos.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Pimientos Morrones Asados Rellenos de Atún en Agua, Queso Cottage, Yogur Griego y Cebolla con Costra Gratinada de Queso Manchego al Horno y Gajos de Aguacate Hass",
            technique="castilian_stuffed_peppers_bake",
            note="Escuela 4 (Inspiración Asador Castellano): pimientos morrones enteros asados y rellenos de lomo de atún en agua, queso cottage procesado en pasta tersa, yogur griego y cebolla al orégano, gratinados con queso manchego y servidos con gajos de aguacate Hass ([R5]).",
            thermo="Asado de los pimientos morrones y gratinado al horno a 185°C por 8 minutos.",
            flavor="Dulzor del pimiento morrón asado con relleno cremoso de atún, cottage procesado, yogur griego, manchego y aguacate Hass.",
            texture="Pimiento tierno con corazón proteico, costra dorada y gajos cremosos de aguacate.",
            ccp="Drenar completamente el atún en agua antes de mezclar con la pasta tersa de queso cottage y el yogur griego; única presencia diaria de aguacate ([R5]).",
            archetype="atun_pimientos_rellenos_gratinados",
            ingredients=[
                _ing("Atún en agua", 660, "g", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Yogur griego", 300, "g", CAT_DAIRY),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso manchego", 90, "g", CAT_DAIRY),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Coloca el Queso cottage en un colador fino durante 2 minutos para escurrir el exceso de suero líquido y después licúalo o procésalo durante 10 a 15 segundos. Obtendrás una pasta tersa, sin grumos e idéntica a la ricota, con mayor estructura y proteína limpia para tu platillo.",
                "Asar los pimientos morrones cortados en mitades y retirar las semillas.",
                "Mezclar el atún en agua drenado con la cebolla acitronada en aceite de coco neutro, la pasta tersa de queso cottage, el yogur griego, orégano y sal de mar.",
                "Rellenar los pimientos morrones, cubrir con el queso manchego, gratinar al horno por 8 minutos y servir con gajos de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla, Canela y Limón Real (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="chamomile_lemon_infusion",
            note="Cuarta tisana nocturna con la Toma 3 de AminoSinergix®.",
            thermo="Infusión templada a ≤60°C.",
            flavor="Manzanilla, canela y limón real.",
            texture="Infusión cálida.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y la canela en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C, agregar jugo de limón real y disolver AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 4: JUEVES — 🇫🇷 ESCUELA 5: BISTRÓ EUROPEO DE FOCACCIAS KETO Y ENSALADAS (Inspiración Alda Café)
    # Veg families: Desayuno (coliflor) | Comida (lechuga, pepino, esparragos) | Cena (champinon, espinacas)
    # =========================================================================
    d4_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Compota Fría de Granadas de la Granja y Canela con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="cold_pomegranate_cinnamon_compote",
            note="Arilos de granada de la granja macerados con canela, semillas y nueces mixtas, nuez de la India y nuez pecana sin lácteos ([R4.6]).",
            thermo="Maceración en frío a 6°C.",
            flavor="Granada de la granja y canela con semillas y nueces mixtas y frutos secos.",
            texture="Arilos rubí con semillas y nueces.",
            ccp="Cero lácteos en la entrada frutal.",
            ingredients=[
                _ing("Granadas", 150, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 100, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Desgranar las granadas de la granja y macerar ligeramente los arilos con la canela molida.",
                "Servir con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Focaccia Keto Horneada de Coliflor y 4 Quesos (Queso Manchego, Queso Cottage, Queso Doble Crema y Queso Philadelphia) Gratinada con Queso Mozzarella, Huevos al Plato y Romero de la Granja",
            technique="bistro_three_cheese_keto_focaccia",
            note="Escuela 5 (Inspiración Alda Café): pan focaccia cetogénico horneado con base de coliflor prensada, queso manchego, queso cottage procesado en pasta tersa, queso doble crema, queso Philadelphia y queso mozzarella al romero, coronado con 3 huevos por comensal.",
            thermo="Horneado de la masa de focaccia keto a 190°C por 12 minutos y cuajado de los huevos a 175°C.",
            flavor="Aroma de bistró europeo con romero de la granja y 5 quesos fundidos.",
            texture="Base alveolada de focaccia keto dorada con huevos tiernos.",
            ccp="Prensar los floretes de coliflor para lograr una focaccia firme y crujiente.",
            archetype="focaccia_keto_tres_quesos_esparragos",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Coliflor", 250, "g", CAT_VEG),
                _ing("Queso cottage", 180, "g", CAT_DAIRY),
                _ing("Queso doble crema", 130, "g", CAT_DAIRY),
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Queso manchego", 90, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 55, "g", CAT_DAIRY),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Mantequilla", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Coloca el Queso cottage en un colador fino durante 2 minutos para escurrir el exceso de suero líquido y después licúalo o procésalo durante 10 a 15 segundos. Obtendrás una pasta tersa, sin grumos e idéntica a la ricota, con mayor estructura y proteína limpia para tu platillo.",
                "Rallar la coliflor, mezclar con el queso manchego, la pasta tersa de queso cottage, el queso doble crema, el queso Philadelphia, el queso mozzarella y el romero, y hornear formando una focaccia dorada.",
                "Cascar los 18 huevos sobre la focaccia con mantequilla y sal de mar, y hornear 6 minutos hasta cuajar las claras.",
            ],
        ),
        side=_course(
            title="Infusión Matutina de Té Chai, Canela y Aceite de Coco (≤60°C) con Fórmula Nootrópica 33Plus®",
            technique="chai_mct_emulsion",
            note="Infusión especiada matutina con té chai, canela, aceite de coco y la Toma 2 de MultiSinergix®.",
            thermo="Infusión a 85°C templada a ≤60°C.",
            flavor="Especias chai con cuerpo lipídico de coco.",
            texture="Bebida sedosa.",
            ccp="Integrar MultiSinergix® a ≤60°C.",
            ingredients=[
                _ing("Té chai", 12, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 30, "g", CAT_FAT),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar el té chai y la canela en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 55°C, emulsionar con el aceite de coco y MultiSinergix® (33Plus®).",
            ],
        ),
    )

    d4_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.6,
        starter=_course(
            title="Ensalada Bistró de Lechuga Romana, Pepino y Pistaches Tostados con Vinagreta Francesa de Mostaza, Limón Real, Orégano y Aceite de Oliva",
            technique="european_bistro_cucumber_salad",
            note="Ensalada verde obligatoria para plato denso de carne molida ([R2]), con pistaches tostados y vinagreta francesa de mostaza 100% libre de lácteos y mantequilla para acompañar la Cazuela de Queso Relleno Yucateco.",
            thermo="Emplatado en frío a 8°C.",
            flavor="Vinagreta francesa de mostaza, limón real, orégano y aceite de oliva con pistaches sobre lechuga y pepino.",
            texture="Hojas crujientes, rodajas de pepino y pistaches.",
            ccp="Cero lácteos ni mantequilla en la entrada ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Pepino", 300, "g", CAT_VEG),
                _ing("Pistaches", 50, "g", CAT_FAT),
                _ing("Mostaza", 60, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar la lechuga romana y el pepino en rodajas finas y disponer con los pistaches.",
                "Emulsionar la mostaza con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar, y aderezar al servir.",
            ],
        ),
        main=_course(
            title="Cazuela de Queso Relleno Yucateco (Queso Manchego, Queso Doble Crema y Queso Cottage Fundidos) con Picadillo de Carne Molida de Res al Ajo, Aceitunas Manzanilla, Alcaparras, Pimiento Morrón y Abanico de Aguacate Hass en Caldo K'ool de Jitomate",
            technique="yucatecan_queso_relleno_casserole",
            note="Clásico Queso Relleno Yucateco elaborado en cazuela con queso manchego, queso doble crema y queso cottage procesado en pasta tersa rellenos de picadillo de carne molida de res al ajo, aceitunas manzanilla, alcaparras y pimiento morrón sobre salsa roja de jitomate con abanico de aguacate Hass ([R5]).",
            thermo="Cocción del picadillo de res a 72°C y gratinado en cazuela a 180°C.",
            flavor="Contraste barroco del sureste entre el queso fundido (manchego, doble crema y cottage procesado), las alcaparras, las aceitunas, el ajo, la carne de res y el aguacate Hass.",
            texture="Picadillo jugoso coronado por capa fundente de queso manchego, doble crema y cottage procesado con abanico de aguacate.",
            ccp="Escurrir la salmuera de aceitunas y alcaparras antes de integrar al picadillo; única presencia diaria de aguacate ([R5]).",
            archetype="res_queso_relleno_yucateco",
            ingredients=[
                _ing("Carne molida", 600, "g", CAT_PROT),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso doble crema", 160, "g", CAT_DAIRY),
                _ing("Queso manchego", 90, "g", CAT_DAIRY),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Aceitunas manzanilla", 60, "g", CAT_SPICE),
                _ing("Alcaparras", 36, "g", CAT_SPICE),
                _ing("Morrón", 1, "piezas", CAT_VEG),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Coloca el Queso cottage en un colador fino durante 2 minutos para escurrir el exceso de suero líquido y después licúalo o procésalo durante 10 a 15 segundos. Obtendrás una pasta tersa, sin grumos e idéntica a la ricota, con mayor estructura y proteína limpia para tu platillo.",
                "Cocinar la carne molida de res con el ajo finamente picado, el pimiento morrón picado, las aceitunas manzanilla, las alcaparras, el jitomate asado, orégano, sal de mar y pimienta negra.",
                "Disponer en cazuela con la pasta tersa de queso cottage y el queso doble crema, cubrir con el queso manchego para gratinar al horno y servir con abanico de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Ejotes Tiernos y Acelgas de la Granja Salteados a la Plancha con Limón Real, Sal con Ajo y Aceite de Coco Neutro",
            technique="chargrilled_citrus_green_beans_chard",
            note="Quinta guarnición de Comida ([R4-SIDE] 5/7: ejotes y acelgas) libre de lácteos ([R2]).",
            thermo="Salteado en plancha a 185°C con aceite de coco neutro durante 4 minutos.",
            flavor="Notas tostadas de ejotes tiernos y acelgas de la granja con limón real y sal con ajo.",
            texture="Vainas tiernas al dente y cintas sedosas de acelga.",
            ccp="Cero lácteos en la guarnición ([R2]).",
            ingredients=[
                _ing("Ejotes", 260, "g", CAT_VEG),
                _ing("Acelgas", 240, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear los ejotes despuntados y las acelgas de la granja en cintas en plancha caliente con aceite de coco neutro y sal con ajo.",
                "Terminar con jugo de limón de la granja al servir.",
            ],
        ),
    )

    d4_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Consomé Bistró de Fondo Claro de Pollo al Tomillo y Limón Real",
            technique="bistro_thyme_clear_consomme",
            note="Consomé ligero sin lácteos ([R2]) con tomillo y limón de la granja.",
            thermo="Infusión a 90°C.",
            flavor="Aroma herbal de tomillo en fondo claro de ave.",
            texture="Caldo diáfano.",
            ccp="Servir caliente sin cremas ([R2]).",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Hervir suavemente el fondo claro de pollo con el tomillo y sal de mar por 6 minutos.",
                "Servir con jugo de limón real y aceite de oliva.",
            ],
        ),
        main=_course(
            title="Focaccia Keto de Pollo Entero en Piezas Deshebradas (Pechuga, Muslo y Pierna), Champiñones Salteados, Espinacas, Queso Cottage, Queso Doble Crema, Queso Manchego y Queso Mozzarella Dorada al Sartén de Hierro con Romero",
            technique="iron_skillet_mushroom_keto_focaccia",
            note="Escuela 5 (Inspiración Alda Café): focaccia cetogénica dorada en sartén de hierro coronada con las piezas nobles deshebradas (pechuga, muslos y piernas) del pollo entero de mercado local (cuyo huacal, cuello, molleja, hígado y corazón sustentan los 5,400 ml de Fondo claro de pollo casero), champiñones salteados, espinacas, queso cottage procesado en pasta tersa, queso doble crema, queso manchego, queso mozzarella y romero de la granja (0 huevos en cena [R12]).",
            thermo="Dorado de la base en sartén de hierro a 170°C, salteado de las piezas nobles de pollo entero a 74°C y fundido superior con tapa a 150°C.",
            flavor="Umami de pollo en piezas doradas, champiñones y romero sobre base dorada de queso manchego, doble crema, mozzarella y cottage procesado.",
            texture="Base crujiente de sartén con topping jugoso de pollo deshebrado, hongos y espinacas.",
            ccp="Aprovechar huacal y menudencias del pollo entero para el fondo claro casero y dorar las piezas nobles en la focaccia sin usar huevo en la cena ([R12]).",
            archetype="focaccia_keto_hongos_gratinados",
            ingredients=[
                _ing("Pollo entero", 1, "piezas", CAT_PROT),
                _ing("Champiñón", 250, "g", CAT_VEG),
                _ing("Espinacas", 300, "g", CAT_VEG),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso doble crema", 130, "g", CAT_DAIRY),
                _ing("Queso manchego", 100, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 50, "g", CAT_DAIRY),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Mantequilla", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Coloca el Queso cottage en un colador fino durante 2 minutos para escurrir el exceso de suero líquido y después licúalo o procésalo durante 10 a 15 segundos. Obtendrás una pasta tersa, sin grumos e idéntica a la ricota, con mayor estructura y proteína limpia para tu platillo.",
                "Cocer y deshebrar las piezas nobles del pollo entero (pechuga, muslos y piernas; reservando huacal, cuello, molleja, hígado y corazón para el fondo claro de pollo casero) y saltearlas en mantequilla con los champiñones, las espinacas, el romero, sal de mar y pimienta negra.",
                "Formar la base en el sartén de hierro con queso manchego, queso mozzarella, queso doble crema y la pasta tersa de queso cottage hasta que dore por debajo, cubrir con el pollo y los champiñones salteados, y tapar 3 minutos para fundir.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla y Orégano (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="chamomile_oregano_infusion",
            note="Quinta tisana nocturna con la Toma 3 de AminoSinergix®.",
            thermo="Infusión templada a ≤60°C.",
            flavor="Manzanilla suave con toque de orégano.",
            texture="Infusión cálida.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y el orégano en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C y disolver AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 5: VIERNES — 🌊 ESCUELA 6: PACÍFICO & ORIENTE (Costa Mexicana, Teppanyaki & Curry Dorado)
    # Veg families: Desayuno (coliflor) | Comida (pepino, morron, acelgas) | Cena (calabacitas)
    # =========================================================================
    d5_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.5,
        starter=_course(
            title="Coulis Rústico de Fresas al Limón Real con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="citrus_strawberry_coulis_bowl",
            note="Fresas machacadas en frío con limón real, semillas y nueces mixtas, nuez de la India y nuez pecana sin lácteos ([R4.6]).",
            thermo="Preparación en frío a 6°C.",
            flavor="Fresas vibrantes con limón de la granja, semillas y nueces mixtas y nueces.",
            texture="Coulis rústico con crocancia de semillas y nuez pecana.",
            ccp="Cero lácteos en la entrada frutal.",
            ingredients=[
                _ing("Fresas", 300, "g", CAT_FRUIT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Semillas y nueces mixtas", 100, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Trocear las fresas con jugo de limón de la granja formando un coulis rústico.",
                "Añadir las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Omurice Keto Japonés (Omelette Terso de Huevos Relleno de Grano Fino de Coliflor Salteado al Wok con Germinado, Cebolla, Aceite de Coco y Emulsión de Curry Dorado con Leche de Coco y Cúrcuma)",
            technique="japanese_keto_omurice_wok",
            note="Escuela 6 (Pacífico & Oriente): versión cetogénica del clásico Omurice japonés empleando grano fino de coliflor salteado al wok con germinado, cebolla y aceite de coco, envuelto en manto terso de 3 huevos por comensal y bañado en salsa de curry dorado de leche de coco y cúrcuma.",
            thermo="Salteado de la coliflor al wok a 185°C, omelette japonés a 140°C y emulsión de leche de coco y cúrcuma a 80°C.",
            flavor="Notas orientales tostadas del wok con coliflor, germinado, huevo sedoso y curry dorado de leche de coco y cúrcuma.",
            texture="Interior granulado al dente de coliflor y exterior aterciopelado de huevo en salsa de coco.",
            ccp="Rallar la coliflor en grano fino y saltear en seco antes de añadir el aceite de coco.",
            archetype="huevo_omurice_keto_coliflor",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Coliflor", 250, "g", CAT_VEG),
                _ing("Leche de coco", 240, "ml", CAT_FAT),
                _ing("Cúrcuma", 9, "g", CAT_SPICE),
                _ing("Germinado", 180, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aceite de coco", 48, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Rallar la coliflor en grano fino y saltear al wok con el aceite de coco, la cebolla picada, el germinado y pimienta negra.",
                "Cuajar los 18 huevos batidos en mantos finos, envolver la coliflor salteada al estilo Omurice japonés y bañar con reducción tibia de leche de coco y cúrcuma.",
            ],
        ),
        side=_course(
            title="Gelatina de Flor de Jamaica y Romero de la Granja (4°C) con Fórmula Nootrópica 33Plus®",
            technique="hibiscus_rosemary_collagen_gel",
            note="Quinta gelatina matutina semanal ([R8] >= 5 gelatinas cumplidas) con Jamaica de Granja El Herami, romero y MultiSinergix®.",
            thermo="Gelificación a 4°C tras integrar MultiSinergix® a ≤42°C.",
            flavor="Jamaica herbal al romero de la granja.",
            texture="Gel cristalino a 4°C.",
            ccp="Incorporar MultiSinergix® a ≤42°C.",
            ingredients=[
                _ing("Jamaica", 24, "g", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Grenetina", 16, "g", CAT_SUPP),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la Jamaica de la granja y el romero en agua purificada, hidratar la grenetina y templar a 40°C.",
                "Incorporar MultiSinergix® (33Plus®) y refrigerar en moldes a 4°C.",
            ],
        ),
    )

    d5_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.2, 6.5,
        starter=_course(
            title="Ensalada Oriental Sunomono de Pepino en Láminas con Nuez de la India, Limón Real y Aceite de Oliva",
            technique="japanese_sunomono_cucumber_salad",
            note="Escuela 6 (Pacífico & Oriente): ensalada japonesa Sunomono de pepino laminado con nuez de la India y limón real sin lácteos ([R2]).",
            thermo="Maceración rápida en frío a 8°C.",
            flavor="Frescura cítrica oriental con nuez de la India tostada.",
            texture="Cintas crujientes de pepino.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Nuez de la India", 36, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Laminar el pepino finamente y drenar el exceso de humedad con una pizca de sal de mar.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen y nuez de la India picada.",
            ],
        ),
        main=_course(
            title="Teppanyaki de Flat Steak a la Plancha con Floretes de Brócoli al Wok, Pimiento Morrón, Cebolla Asada, Ajo y Germinado en Aceite de Coco",
            technique="japanese_teppanyaki_flat_steak",
            note="Escuela 6 (Pacífico & Oriente): cubos de flat steak sellados a la plancha estilo Teppanyaki con floretes de brócoli al wok, pimiento morrón, cebolla asada, ajo laminado y germinado en aceite de coco.",
            thermo="Plancha de hierro a 200°C para sellado rápido Maillard (68°C internos).",
            flavor="Umami de plancha japonesa con ajo dorado, floretes de brócoli, germinado crujiente y aceite de coco.",
            texture="Bocados jugosos de res con vegetales al dente.",
            ccp="Añadir el germinado en los últimos 45 segundos para mantener su crocancia.",
            archetype="res_teppanyaki_plancha_germinado",
            ingredients=[
                _ing("Flat steak", 645, "g", CAT_PROT),
                _ing("Brócoli", 450, "g", CAT_VEG),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Germinado", 180, "g", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Aceite de coco", 48, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Calentar la plancha con el aceite de coco y sellar el flat steak cortado en cubos junto con el ajo laminado, la cebolla, los floretes de brócoli y el pimiento morrón.",
                "Incorporar el germinado y sazonar con sal con ajo y pimienta negra recién molida antes de retirar de la plancha.",
            ],
        ),
        side=_course(
            title="Acelgas de la Granja Salteadas al Wok con Limón Real, Orégano y Aceite de Coco Neutro",
            technique="wok_sauteed_oregano_chard",
            note="Sexta guarnición de Comida ([R4-SIDE] 6/7: acelgas) libre de lácteos ([R2]).",
            thermo="Salteado rápido al wok a 180°C por 3 minutos.",
            flavor="Hojas de acelga de la granja con orégano y limón real.",
            texture="Tallos tiernos y hojas sedosas.",
            ccp="Cero lácteos en la guarnición ([R2]).",
            ingredients=[
                _ing("Acelgas", 480, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear las acelgas de la granja troceadas en el wok con aceite de coco neutro durante 3 minutos.",
                "Perfumar con jugo de limón real, orégano y sal de mar.",
            ],
        ),
    )

    d5_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Caldo Oriental al Curry Dorado de Fondo de Pollo, Leche de Coco, Cúrcuma, Cilantro de la Granja y Limón Real",
            technique="oriental_cilantro_clear_broth",
            note="Caldo oriental digestivo sin lácteos ([R2]) con leche de coco, cúrcuma, cilantro y limón de la granja.",
            thermo="Infusión a 90°C.",
            flavor="Fondo claro de ave con curry dorado de leche de coco, cúrcuma, cilantro de la granja y limón real.",
            texture="Caldo sedoso y aromático.",
            ccp="Servir a 72°C.",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Leche de coco", 240, "ml", CAT_FAT),
                _ing("Cúrcuma", 9, "g", CAT_SPICE),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Calentar el fondo claro de pollo con la leche de coco, la cúrcuma, sal de mar y aceite de oliva.",
                "Perfumar al servir con cilantro de la granja y jugo de limón real.",
            ],
        ),
        main=_course(
            title="Lomos de Sardina Bicolor a las Brasas Estilo Contramar (Mitad en Adobo Rojo de Achiote y Jitomate, Mitad en Emulsión Verde de Cilantro, Tomate y Aguacate Hass) sobre Calabacitas",
            technique="contramar_bicolor_grilled_fish",
            note="Escuela 6 (Pacífico & Oriente — Inspiración Contramar): porción completa de lomos de sardinas de alacena (860 g = 143.3 g/comensal) bicolor sin chiles irritantes ([R1]), mitad marinada en adobo rojo de achiote y jitomate asado y mitad en emulsión verde de cilantro, tomate y aguacate Hass ([R5]) sobre calabacitas asadas.",
            thermo="Asado a la plancha/brasas a 185°C hasta 63°C en centro térmico.",
            flavor="Doble perfil costero mexicano: tierra especiada de achiote y frescura herbal de cilantro y aguacate Hass sobre lomos de sardina.",
            texture="Lomos firmes de sardina sobre cama de calabacitas.",
            ccp="Elaborar el adobo rojo con achiote y jitomate 0% capsaicina ([R1]); única presencia diaria de aguacate ([R5]).",
            archetype="mojarra_bicolor_estilo_contramar",
            ingredients=[
                _ing("Sardinas", 860, "g", CAT_PROT),
                _ing("Calabacitas", 280, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Achiote", 18, "g", CAT_SPICE),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Tomate", 180, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Preparar el adobo rojo moliendo el achiote con el jitomate asado y pimienta negra, y la emulsión verde moliendo el tomate con el cilantro de la granja y la pulpa de aguacate Hass.",
                "Untar la mitad de los lomos de sardina con el adobo rojo y la otra mitad con la emulsión verde de aguacate, y asar a la plancha sobre láminas de calabacitas.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla y Canela Molida (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="night_chamomile_infusion",
            note="Sexta tisana nocturna con la Toma 3 de AminoSinergix®.",
            thermo="Infusión templada a ≤60°C.",
            flavor="Manzanilla y canela.",
            texture="Infusión cálida.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y la canela en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C y disolver AminoSinergix® (34Plus®).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 6: SÁBADO — 🇮🇹 ESCUELA 7: MARE NOSTRUM (Alta Trattoria Italiana & Islas Griegas)
    # Veg families: Desayuno (ninguno) | Comida (lechuga, calabacitas, champinon) | Cena (espinacas, pepino)
    # =========================================================================
    d6_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Macerado Mediterráneo de Fresas con Semillas y Nueces Mixtas, Nuez de la India, Nuez Pecana y Vainilla",
            technique="mediterranean_strawberry_maceration",
            note="Fresas sin lácteos ([R4.6]) con vainilla, semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresas a la vainilla con semillas y nueces mixtas y nuez pecana de la granja.",
            texture="Bayas en cuartos con semillas y nueces mixtas.",
            ccp="Cero lácteos en la entrada frutal.",
            ingredients=[
                _ing("Fresas", 300, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 100, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Perfumar las fresas con el extracto de vainilla.",
                "Distribuir las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Uova in Purgatorio de la Trattoria Napolitana (Huevos Escalfados en Salsa Rústica de Jitomate Asado, Ajo, Queso Cottage, Queso Parmesano, Hierbas Finas y Aceite de Oliva)",
            technique="neapolitan_uova_in_purgatorio",
            note="Escuela 7 (Mare Nostrum — Trattoria Italiana): 3 huevos por comensal escalfados directamente sobre reducción napolitana de jitomate asado y ajo, rosetones de queso cottage procesado en pasta tersa, queso parmesano, hierbas finas y aceite de oliva.",
            thermo="Reducción del sugo de jitomate y ajo a 92°C y escalfado de los huevos a 85°C por 4 minutos.",
            flavor="Sugo italiano de jitomate asado, ajo y hierbas finas con cremosidad de queso cottage procesado y parmesano.",
            texture="Claras cuajadas en el sugo y yemas líquidas con pasta tersa de cottage y parmesano.",
            ccp="Mantener las yemas cremosas al retirar del fuego.",
            archetype="huevo_uova_in_purgatorio",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso parmesano", 50, "g", CAT_DAIRY),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Hierbas finas", 6, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Coloca el Queso cottage en un colador fino durante 2 minutos para escurrir el exceso de suero líquido y después licúalo o procésalo durante 10 a 15 segundos. Obtendrás una pasta tersa, sin grumos e idéntica a la ricota, con mayor estructura y proteína limpia para tu platillo.",
                "Sofreír el ajo picado y triturar el jitomate asado con el aceite de oliva, las hierbas finas, la sal con ajo y la pimienta negra formando un sugo rústico en sartén amplia.",
                "Formar 18 cavidades en la salsa, cascar los huevos y escalfar tapados por 4 minutos; terminar con rosetones de la pasta tersa de queso cottage y queso parmesano rallado.",
            ],
        ),
        side=_course(
            title="Infusión Templada de Flor de Jamaica, Canela y Limón Real (≤60°C) con Fórmula Nootrópica 33Plus®",
            technique="hibiscus_cinnamon_morning_infusion",
            note="Infusión matutina antioxidante de Jamaica de Granja El Herami con la Toma 2 de MultiSinergix®.",
            thermo="Infusión templada a ≤60°C.",
            flavor="Jamaica de la granja, canela y limón real.",
            texture="Infusión cálida.",
            ccp="Integrar MultiSinergix® a ≤60°C.",
            ingredients=[
                _ing("Jamaica", 24, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("MultiSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la Jamaica de la granja y la canela en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 55°C, añadir jugo de limón real y disolver MultiSinergix® (33Plus®).",
            ],
        ),
    )

    d6_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Mare Nostrum de Lechuga Romana, Aceitunas Manzanilla, Pistaches, Orégano y Limón Real al Aceite de Oliva",
            technique="mare_nostrum_olive_salad",
            note="Ensalada verde obligatoria para plato denso de carne molida ([R2]), con pistaches y aceitunas manzanilla libre de mantequilla y lácteos.",
            thermo="Emplatado en frío a 8°C.",
            flavor="Perfil griego de aceitunas manzanilla, pistaches, orégano y limón real.",
            texture="Hojas crujientes de lechuga romana con pistaches.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Aceitunas manzanilla", 55, "g", CAT_SPICE),
                _ing("Pistaches", 50, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga romana y disponer en tazones con las aceitunas manzanilla y los pistaches.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Moussaka Griega al Horno en Capas de Calabacitas Asadas, Ragú de Carne Molida de Res al Ajo, Hojas de Laurel y Canela, y Gratinado de Yogur Griego, Queso Cottage, Queso Manchego y Queso Parmesano",
            technique="greek_keto_zucchini_moussaka",
            note="Escuela 7 (Mare Nostrum — Islas Griegas): Moussaka tradicional helénica adaptada con láminas de calabacita asada, ragú especiado de carne molida de res con ajo, hojas de laurel, toque de canela y orégano, y cobertura gratinada de yogur griego, queso cottage procesado en pasta tersa, queso manchego y queso parmesano.",
            thermo="Cocción del ragú a 75°C y horneado en capas a 185°C por 12 minutos.",
            flavor="Perfume cálido del Egeo con ajo, hojas de laurel, canela, orégano, carne de res y gratinado de yogur griego, cottage procesado, manchego y parmesano.",
            texture="Capas tiernas de calabacita y ragú bajo costra dorada.",
            ccp="Asar previamente las láminas de calabacita para evitar humedad excesiva en la Moussaka.",
            archetype="res_moussaka_griega_horno",
            ingredients=[
                _ing("Carne molida", 600, "g", CAT_PROT),
                _ing("Calabacitas", 280, "g", CAT_VEG),
                _ing("Yogur griego", 360, "g", CAT_DAIRY),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso manchego", 100, "g", CAT_DAIRY),
                _ing("Queso parmesano", 50, "g", CAT_DAIRY),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Hojas de laurel", 3, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Coloca el Queso cottage en un colador fino durante 2 minutos para escurrir el exceso de suero líquido y después licúalo o procésalo durante 10 a 15 segundos. Obtendrás una pasta tersa, sin grumos e idéntica a la ricota, con mayor estructura y proteína limpia para tu platillo.",
                "Asar las calabacitas en láminas longitudinales y cocinar el ragú de carne molida con cebolla, ajo picado, hojas de laurel, canela molida, orégano, sal de mar y pimienta negra.",
                "Armar capas alternadas de calabacita y ragú, cubrir con mezcla de yogur griego, la pasta tersa de queso cottage, queso manchego y queso parmesano, y gratinar al horno.",
            ],
        ),
        side=_course(
            title="Champiñones Silvestres Salteados al Ajillo con Ajo Laminado, Tomillo, Limón Real y Aceite de Coco Neutro",
            technique="garlic_thyme_sauteed_mushrooms",
            note="Séptima guarnición de Comida ([R4-SIDE] 7/7: champiñón) con generosa dosis de ajo laminado dorado (24 g = 4 dientes grandes) libre de mantequilla y lácteos ([R2]).",
            thermo="Salteado a 180°C en aceite de coco neutro por 5 minutos.",
            flavor="Champiñones al ajillo con dientes de ajo laminados, tomillo y toque de limón real.",
            texture="Láminas carnosas y doradas.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Champiñón", 280, "g", CAT_VEG),
                _ing("Ajo", 24, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo laminado en aceite de coco neutro, incorporar los champiñones fileteados y saltear a fuego vivo con sal con ajo y tomillo.",
                "Terminar con jugo de limón de la granja.",
            ],
        ),
    )

    d6_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Caldo Claro de la Trattoria de Fondo de Pollo con Hojas de Acelgas de la Granja, Limón Real y Orégano",
            technique="trattoria_chard_clear_broth",
            note="Caldo italiano ligero con hojas de acelgas tiernas de la granja y limón real.",
            thermo="Cocción suave a 90°C por 4 minutos.",
            flavor="Fondo claro de pollo con acelgas tiernas de la granja y orégano.",
            texture="Caldo sedoso con hojas de acelga.",
            ccp="Incorporar las acelgas de la granja 1 minuto antes de servir.",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Acelgas", 300, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Hervir el fondo claro de pollo con orégano y sal de mar, e incorporar las hojas de acelga de la granja por 1 minuto.",
                "Servir con jugo de limón real y aceite de oliva.",
            ],
        ),
        main=_course(
            title="Shawarma Griego de Fajitas de Pechuga de Pollo Maridado al Limón Real, Ajo, Comino y Orégano con Salsa Tzatziki de Yogur Griego y Pepino",
            technique="greek_chicken_shawarma_tzatziki",
            note="Escuela 7 (Mare Nostrum — Islas Griegas): fajitas de pechuga de pollo marinadas al limón real, ajo, comino y orégano doradas a la plancha, servidas con salsa Tzatziki fría de yogur griego y pepino.",
            thermo="Sellado a la plancha a 180°C hasta 74°C internos y salsa Tzatziki a 8°C.",
            flavor="Especias mediterráneas (ajo, comino, orégano y limón) con la acidez láctea del Tzatziki de pepino.",
            texture="Tiras doradas de ave sobre crema fría de yogur griego y pepino.",
            ccp="Drenar el pepino rallado antes de integrarlo al yogur griego.",
            archetype="pavo_shawarma_griego_tzatziki",
            ingredients=[
                _ing("Pechuga de pollo", 600, "g", CAT_PROT),
                _ing("Yogur griego", 420, "g", CAT_DAIRY),
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Marinar las fajitas de pechuga de pollo con jugo de limón real, ajo picado, comino, orégano, sal con ajo, pimienta negra y aceite de coco neutro, y asar en plancha caliente.",
                "Mezclar el yogur griego con el pepino en dados finos y servir acompañando el shawarma caliente.",
            ],
        ),
        side=_course(
            title="Tisana Nocturna de Manzanilla, Tomillo y Limón Real (≤60°C) con Fórmula Reparadora 34Plus®",
            technique="chamomile_thyme_night_infusion",
            note="Séptima tisana nocturna con la Toma 3 de AminoSinergix®.",
            thermo="Infusión templada a ≤60°C.",
            flavor="Manzanilla floral con tomillo y limón de la granja.",
            texture="Infusión cálida.",
            ccp="Disolver AminoSinergix® a ≤60°C.",
            ingredients=[
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("AminoSinergix®", 30, "g", CAT_SUPP),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
            ],
            steps=[
                "Infusionar la manzanilla y el tomillo en agua purificada a 85°C por 5 minutos y colar.",
                "Templar a 58°C, añadir jugo de limón real y disolver AminoSinergix® (34Plus®).",
            ],
        ),
    )

    base_meals_by_school = [
        [d0_b, d0_l, d0_d],  # Escuela 1: Nizú
        [d1_b, d1_l, d1_d],  # Escuela 2: IHOP
        [d2_b, d2_l, d2_d],  # Escuela 3: El Teapaneco
        [d3_b, d3_l, d3_d],  # Escuela 4: Asador Castellano
        [d4_b, d4_l, d4_d],  # Escuela 5: Alda Café
        [d5_b, d5_l, d5_d],  # Escuela 6: Pacífico & Oriente
        [d6_b, d6_l, d6_d],  # Escuela 7: Mare Nostrum
    ]

    school_keys = list(SEVEN_CULINARY_SCHOOLS.keys())
    for idx, d_meta in enumerate(day_entries):
        d_obj = copy.deepcopy(d_meta)
        s_key = school_keys[idx % 7]
        d_obj["culinary_school_id"] = s_key
        d_obj["culinary_school_name"] = SEVEN_CULINARY_SCHOOLS[s_key]["name"]
        d_obj["meals"] = copy.deepcopy(base_meals_by_school[idx])
        days_out.append(d_obj)

    return days_out


def _build_holiday_apple_punch_33plus_course() -> Dict[str, Any]:
    """
    Receta Oficial Matutina de Temporada Navideña (Excepción Semanas 47 a 52: 15 Nov al 25 Dic 2026 + Cata Viernes 20 Nov R#48 y Sábado 21 Nov R#57):
    Ponche Navideño Rubí de Autor de Manzana Especiada y Flor de Jamaica (50°C) con 33Plus®.
    Escalada exactamente para 6 comensales (1,500 ml = 1,100 ml calientes + 400 ml fríos, 30 g de 33Plus®).
    """
    return _course(
        title="Ponche Navideño Rubí de Autor de Manzana Especiada y Flor de Jamaica (50°C) con 33Plus®",
        technique="ruby_christmas_apple_punch_33plus_s47",
        serving_temp_c="50°C",
        note="Cata Organoléptica Matutina Navideña con 33Plus®: técnica de doble temperatura (<= 52°C) elaborada con los 27 g de premezcla navideña de manzana y especias en polvo de alacena ($0.00 MXN), flor de jamaica y tiras de cáscara de limón real de Granja El Herami ($0.00 MXN) en agua purificada, diseñada con cero colisiones intra-servicio [R4].",
        thermo="Infusión aromática a 88–90°C en 1,100 ml de agua purificada durante 7 minutos, clarificado en malla fina y choque térmico con 400 ml de agua purificada fría para estabilizar en 50–52°C antes de integrar 33Plus®.",
        flavor="Elixir rubí profundo donde la acidez floral de la jamaica y los aceites esenciales de la cáscara de limón real equilibran el dulzor natural de la manzana especiada (canela, clavo, pimienta negra y anís estrella) con el perfil frutal rojo de 33Plus®.",
        texture="Caldo clarificado aterciopelado por la pectina natural de la manzana con corona espumada ligera a 50°C.",
        ccp="Filtrar en malla fina tras los 7 minutos de infusión y verificar <= 52°C mediante choque térmico con 400 ml de agua fría antes de espumar los 30 g de 33Plus®.",
        ingredients=[
            _ing("Premezcla navideña de manzana y especias", 27, "g", CAT_SPICE),
            _ing("Jamaica", 25, "g", CAT_SPICE),
            _ing("Limones", 30, "g", CAT_VEG),
            _ing("Agua purificada", 1500, "ml", CAT_SPICE),
            _ing("33Plus®", 30, "g", CAT_SUPP),
        ],
        steps=[
            "Infusionar la flor de jamaica (25 g), las tiras de cáscara de limón real sin parte blanca (30 g) y los 27 g de premezcla navideña de manzana y especias en 1,100 ml de agua purificada a 88–90°C durante 7 minutos; filtrar en malla fina para clarificar.",
            "Aplicar choque térmico con los 400 ml restantes de agua purificada fría para bajar a 50–52°C, incorporar los 30 g de 33Plus®, espumar 15 segundos y servir al momento.",
        ],
    )


def _build_winter_coconut_apple_punch_34plus_course() -> Dict[str, Any]:
    """
    Receta Oficial Nocturna de Cata Invernal (Día 6 — 20 Nov · Cena · Tiempo 3 · R#54, 0% Teína):
    Ponche Cremoso Invernal de Manzana Especiada, Leche de Coco y Nuez Pecana (50°C) con 34Plus®.
    Escalada exactamente para 6 comensales (1,400 ml agua purificada + 100 ml leche de coco, 30 g de 34Plus®).
    """
    return _course(
        title="Ponche Cremoso Invernal de Manzana Especiada, Leche de Coco y Nuez Pecana (50°C) con 34Plus®",
        technique="winter_coconut_apple_punch_34plus_s47",
        serving_temp_c="50°C",
        note="Cata Organoléptica Nocturna Invernal (0% Teína) con 34Plus®: ponche sedoso templado a 50–52°C que infusiona 27 g de premezcla navideña de manzana y especias de alacena ($0.00 MXN), emulsionado con 100 ml de leche de coco de alacena (saldo proyectado S48 = 160 ml) y vainilla, servido sobre nuez pecana tostada de Granja El Herami ($0.00 MXN).",
        thermo="Infusión especiada a 88–90°C en 1,100 ml de agua purificada por 7 minutos, filtrado fino y templado térmico con 300 ml de agua fría + 100 ml de leche de coco hasta 50–52°C.",
        flavor="Abrazo invernal cremoso de manzana especiada, vainilla y leche de coco con fondo tostado de nuez pecana y el perfil reparador nocturno de 34Plus®.",
        texture="Emulsión tibia aterciopelada a 50°C con contraste crujiente de 10 g de nuez pecana tostada en el fondo de cada taza.",
        ccp="0% teína y 0% jamaica nocturna ([R6]); templar estrictamente a 50–52°C antes de emulsionar 15 segundos los 30 g de 34Plus®.",
        ingredients=[
            _ing("Premezcla navideña de manzana y especias", 27, "g", CAT_SPICE),
            _ing("Leche de coco", 100, "ml", CAT_FAT),
            _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            _ing("Nuez pecana", 60, "g", CAT_FAT),
            _ing("Agua purificada", 1400, "ml", CAT_SPICE),
            _ing("34Plus®", 30, "g", CAT_SUPP),
        ],
        steps=[
            "Infusionar los 27 g de premezcla navideña de manzana y especias en 1,100 ml de agua purificada a 88–90°C durante 7 minutos y filtrar en malla fina.",
            "Templar con los 300 ml de agua purificada fría, los 100 ml de leche de coco y los 6 ml de extracto de vainilla hasta 50–52°C, emulsionar 15 segundos con los 30 g de 34Plus® y servir sobre 10 g de nuez pecana tostada y troceada por taza (60 g totales).",
        ],
    )


def _build_heptagon_cycle_c_days(day_entries: List[Dict[str, Any]], target_week: int = 47) -> List[Dict[str, Any]]:
    """
    Construye los 7 días del Heptágono Culinario T.I.L.O.® (Rotación C: Semana 47 — 15 al 21 de Noviembre de 2026),
    aplicando las reglas físicas exactas sobre el inventario real sincronizado (`v65_ui_audit_nov14_synced`, `seq=279021`):
      1. `Pollo entero: 6 piezas` = 6 piezas anatómicas sueltas YA COCIDAS (2 muslos, 2 piernas y 2 alas) destinadas a
         UN SOLO SERVICIO (Domingo Cena R#08), deshebradas y gratinadas con Queso Philadelphia y Queso manchego (`0 piezas` saldo).
      2. `Fondo claro de pollo` = `0 ml` disponibles de arranque: todas las sopas y consomés de entrada se elaboran con
         infusiones vegetales y aromáticas en `Agua purificada` de Granja El Herami (`$0.00 MXN`).
      3. Vaciado prioritario exacto (`0` saldo, `$0.00 MXN` compra) de:
         - `Fajitas de mojarra` (`2,720 g` = `900 g + 900 g + 920 g` en 3 servicios),
         - `Pechuga de pavo` (`700 g` en 1 servicio),
         - `Pollo entero` (`6 piezas` cocidas en 1 servicio),
         - `Atún en agua` (`560 g` en 1 servicio),
         - `Sardinas` (`260 g` en 1 servicio),
         - `Carne molida` (`300 g` descontados en 1 servicio de `660 g` -> `360 g` compra neta),
         - `Huevo` (`126 piezas` = `18 × 7` desayunos -> `54 piezas` saldo),
         - `Yogur griego` (`2,000 g`), `Queso manchego` (`1,000 g`), `Mantequilla` (`720 g`), `Leche de coco` (`500 ml`),
           `Queso Philadelphia` (`360 g`), `Queso de cabra` (`200 g`), `Queso parmesano` (`100 g`),
         - `Frambuesas` (`220 g`), `Fresas` (`200 g`), `Apio` (`500 g`), `Espinacas` (`260 g`), `Germinado` (`100 g`),
           `Jitomate` (`1 pieza`), `Almendras fileteadas` (`100 g`), `Pistaches` (`50 g`), `Alcaparras` (`44 g`),
           `Grenetina` (`32 g` = 2 preparados gelificados de `16 g`), `Manzanilla` (`12 g`), `Tomillo` (`8 g`),
           `Aceitunas manzanilla` (`5 g`), `Nuez de la India` (`1,000 g`), `Semillas y nueces mixtas` (`600 g`), `Ajo` (`100 g`).
      4. 14 preparados funcionales cetogénicos distintos (`7 × 33Plus®` matutinos + `7 × 34Plus®` nocturnos, `0% Super Malla Biológica Tropical`).
    """
    days_out: List[Dict[str, Any]] = []

    # =========================================================================
    # DÍA 0: DOMINGO 15 NOV — 🇲🇽 ESCUELA 1: ANTOJO Y DESAYUNO MEXICANO DE AUTOR (Inspiración Nizú)
    # Veg families: Desayuno (acelgas) | Comida (lechuga, morron, nopales) | Cena (calabacitas)
    # =========================================================================
    d0_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Copa de Rubíes de Granada de la Granja al Limón Real con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="nizu_pomegranate_citrus_cup_s47",
            note="Arilos de granada de la granja sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana (cumple continuidad de frontera inter-semanal [R9]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada de la granja al limón real con nueces y semillas.",
            texture="Arilos crujientes con nuez pecana.",
            ccp="Cero lácteos en la entrada frutal ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Desgranar las granadas de la granja en copas frías y rociar con jugo de limón real.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Crepas Doradas sin Harina de Huevos Rellenas de Hojas de Acelga de la Granja Salteadas al Ajo, Cilantro y Costra Fundente de Queso Manchego a la Mantequilla",
            technique="nizu_egg_crepes_chard_manchego_s47",
            note="Escuela 1 (Inspiración Nizú): crepas 100% de huevo (3 huevos por comensal) doradas en mantequilla y rellenas de acelgas de la granja salteadas con ajo, cilantro y queso manchego fundido.",
            thermo="Cocción de crepas de huevo en comal a 145°C y fundido de queso manchego a 165°C.",
            flavor="Acelgas de la granja al ajo y cilantro envueltas en crepa dorada con mantequilla y manchego.",
            texture="Crepa elástica de huevo con interior fundente.",
            ccp="Cocción suave de la crepa sin harina.",
            archetype="heptagon_s47_huevo_crepa_acelga_nizu",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Acelgas", 360, "g", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Batir los 18 huevos con sal de mar y pimienta negra y formar 12 crepas delgadas en sartén con la mitad de la mantequilla.",
                "Saltear las acelgas de la granja con el ajo y el cilantro en el resto de la mantequilla, rellenar las crepas con el queso manchego rallado y doblar al comal.",
            ],
        ),
        side=_course(
            title="Sorbete Cremoso Instantáneo (Nice-Cream Keto) de Frambuesas Congeladas, Leche de Coco y Ralladura de Limón Real (-2°C) con 33Plus®",
            technique="keto_raspberry_coconut_nice_cream_33plus_s47",
            serving_temp_c="-2°C",
            note="Preparado Funcional Matutino 1/7 (Día 1 — 15 Nov, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): sorbete cremoso instantáneo tipo Nice-Cream a -2°C que agota al 100% los 220 g de frambuesas de alacena emulsionados con 260 ml de leche de coco de alacena ($0.00 MXN), limón real, vainilla y 33Plus®.",
            thermo="Procesado en frío con fruta congelada a -2°C (0% degradación térmica).",
            flavor="Helado artesanal de frambuesas y leche de coco con nota cítrica de limón real y vainilla.",
            texture="Sorbete espeso y aterciopelado de cuchara a -2°C.",
            ccp="Agota al 100% los 220 g de Frambuesas en alacena (0 g saldo, $0.00 MXN).",
            ingredients=[
                _ing("Frambuesas", 220, "g", CAT_FRUIT),
                _ing("Leche de coco", 260, "ml", CAT_FAT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Congelar previamente los 220 g de frambuesas de alacena y procesarlos en licuadora de alta potencia con los 260 ml de leche de coco fría, el jugo y ralladura de limón real y el extracto de vainilla.",
                "Integrar los 30 g de 33Plus® en el último pulso hasta obtener textura de sorbete cremoso a -2°C y servir de inmediato en copas heladas.",
            ],
        ),
    )

    d0_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.8,
        starter=_course(
            title="Ensalada Verde Mexicana de Lechuga Orejona, Cilantro de la Granja, Limón Real y Vinagreta al Orégano",
            technique="mexican_oregano_romaine_salad_s47",
            note="Ensalada verde ligera para abrir el servicio de Flat Steak ([R2]), 100% libre de lácteos y mantequilla.",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga crujiente con cilantro de la granja, limón real y orégano.",
            texture="Hojas enteras y crujientes.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga desinfectada y mezclar con las hojas de cilantro de la granja.",
                "Aliñar al momento con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Fajitas de Flat Steak Asadas al Comal en Adobo Rojo de Achiote, Pimiento Morrón, Cebolla Asada y Guacamole de Aguacate Hass",
            technique="comal_achiote_flat_steak_fajitas_s47",
            note="Escuela 1 (Inspiración Nizú): tiras de flat steak marinadas en achiote suave, ajo y comino, selladas al comal con pimiento morrón, cebolla asada y guacamole de aguacate Hass ([R5]).",
            thermo="Sellado en comal de hierro a 195°C (65°C al centro).",
            flavor="Adobo mexicano de achiote y comino sin picante irritante con aguacate Hass.",
            texture="Tiras jugosas de res con pimientos asados.",
            ccp="Única presencia diaria de aguacate ([R5]) y 0% picantes ([R1]).",
            archetype="heptagon_s47_res_fajitas_achiote_comal",
            ingredients=[
                _ing("Flat steak", 660, "g", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Achiote", 18, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Marinar las tiras de flat steak con el achiote disuelto en jugo de limón real, ajo picado, comino y sal de mar.",
                "Asar al comal en aceite de coco neutro junto con las tiras de pimiento morrón y cebolla, y servir con guacamole de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Pencas de Nopal de la Granja Asadas al Comal con Romero, Limón Real y Aceite de Coco Neutro",
            technique="comal_rosemary_nopales_side_s47",
            note="Primera guarnición de Comida ([R4-SIDE] 1/7: nopales) libre de lácteos y mantequilla ([R2]).",
            thermo="Asado al comal en seco a 190°C por 5 minutos.",
            flavor="Nopales de la granja al romero y limón real.",
            texture="Tiras firmes y jugosas.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Nopales", 480, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar las pencas de nopal de la granja en el comal caliente con aceite de coco neutro y romero.",
                "Cortar en bastones y sazonar con jugo de limón real y sal de mar.",
            ],
        ),
    )

    d0_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Caldo Tlalpeño Aromático de Infusión de Ajo Tatemado, Cilantro de la Granja, Orégano y Limón Real en Agua Purificada",
            technique="aromatic_tlalpeno_herb_infusion_s47",
            note="Caldo reconfortante nocturno elaborado con infusión herbal y vegetal en agua purificada de Granja El Herami (0 ml de fondo de pollo preexistente), libre de lácteos ([R2]).",
            thermo="Infusión aromática a 92°C por 8 minutos.",
            flavor="Ajo tatemado, orégano, cilantro de la granja y limón real.",
            texture="Caldo limpio, cristalino y aromático.",
            ccp="Elaborado 100% con Agua purificada de la Granja sin inventar fondo de pollo.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Tatemar el ajo en el aceite de coco neutro y verter los 960 ml de agua purificada de la granja con el orégano y la sal de mar; hervir suavemente 8 minutos.",
                "Perfumar al apagar con las ramas de cilantro de la granja y el jugo de limón real.",
            ],
        ),
        main=_course(
            title="Cazuela Suiza Gratinada de las 6 Piezas de Pollo Cocido Deshebrado (2 Muslos, 2 Piernas y 2 Alas) sobre Láminas de Calabacita en Salsa Verde de Tomate, Yogur Griego, Queso Philadelphia y Queso Manchego",
            technique="shredded_cooked_chicken_swiss_bake_s47",
            note="Escuela 1 (Inspiración Nizú): aprovechamiento exacto en UN SOLO SERVICIO de las 6 piezas anatómicas de pollo ya cocidas de alacena (2 muslos, 2 piernas y 2 alas deshebradas y doradas al sartén), complementadas para 6 comensales con salsa suiza de tomate verde, yogur griego (360 g), queso Philadelphia (120 g) y gratinado de queso manchego (160 g) sobre láminas de calabacita.",
            thermo="Dorado de la carne cocida deshebrada a 170°C y gratinado al horno a 185°C por 8 minutos.",
            flavor="Salsa suiza cremosa de tomate verde, cilantro, yogur griego y queso Philadelphia con costra dorada de manchego.",
            texture="Hebras jugosas de muslo, pierna y ala bajo gratinado fundente.",
            ccp="Agota al 100% las 6 piezas de Pollo entero ya cocidas de alacena (0 piezas de saldo) sin generar caldo nuevo.",
            archetype="heptagon_s47_pollo_cocido_cazuela_suiza",
            ingredients=[
                _ing("Pollo entero", 6, "piezas", CAT_PROT),
                _ing("Yogur griego", 360, "g", CAT_DAIRY),
                _ing("Queso manchego", 160, "g", CAT_DAIRY),
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Tomate", 240, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Deshebrar en limpio la carne de las 6 piezas anatómicas de pollo ya cocidas (2 muslos, 2 piernas y 2 alas) y dorarla ligeramente en sartén con aceite de coco neutro y láminas de calabacita.",
                "Licuar el tomate cocido con cebolla, ajo, cilantro de la granja, los 360 g de yogur griego y los 120 g de queso Philadelphia; bañar la cazuela de pollo y calabacitas, cubrir con los 160 g de queso manchego rallado y gratinar al horno.",
            ],
        ),
        side=_course(
            title="Infusión Floral Nocturna de Lavanda Francesa, Pasiflora y Limón Real (56°C) con 34Plus®",
            technique="french_lavender_passionflower_tisane_34plus_s47",
            serving_temp_c="56°C",
            note="Preparado Funcional Nocturno 1/7 (Día 1 — 15 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): tisana floral sedante de flores de lavanda francesa, pasiflora y limón real de la granja en agua purificada templada a 56°C con 34Plus®.",
            thermo="Infusión floral a 85°C por 5 minutos y templado a 56°C.",
            flavor="Notas florales de lavanda francesa y pasiflora con toque cítrico de limón real.",
            texture="Tisana limpia, cristalina y sedante a 56°C.",
            ccp="Templar a 56°C antes de disolver 34Plus® (30 g).",
            ingredients=[
                _ing("Flor de lavanda y pasiflora", 12, "g", CAT_SPICE),
                _ing("Limones", 36, "g", CAT_VEG),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar los 12 g de flor de lavanda y pasiflora en los 1,080 ml de agua purificada a 85°C durante 5 minutos y colar.",
                "Dejar templar a 56°C, añadir el jugo de limón real y disolver los 30 g de 34Plus®.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 1: LUNES 16 NOV — 🇺🇸 ESCUELA 2: BRUNCH & GRILL AMERICANO CLÁSICO (Inspiración IHOP)
    # Veg families: Desayuno (champinon) | Comida (pepino, morron, ejotes) | Cena (calabacitas)
    # =========================================================================
    d1_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.3,
        starter=_course(
            title="Copa Americana de Rubíes de Granada de la Granja a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="ihop_pomegranate_vanilla_cup_s47",
            note="Arilos de granada de la granja a la vainilla sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada a la vainilla con nueces tostadas.",
            texture="Arilos crujientes con semillas y nuez pecana.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Disponer los arilos de granada de la granja en copas frías con extracto de vainilla.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Omelette Steakhouse Americano de Huevos a la Mantequilla con Champiñones Salteados al Ajo, Cebolla y Queso Manchego Fundido",
            technique="american_steakhouse_mushroom_omelette_s47",
            note="Escuela 2 (Inspiración IHOP): omelette americano de 3 huevos por comensal cocinado en mantequilla con champiñones laminados al ajo, cebolla y queso manchego de alacena.",
            thermo="Salteado de champiñones a 175°C y cocción del omelette en mantequilla a 140°C.",
            flavor="Brunch clásico americano con champiñones dorados, mantequilla y manchego fundido.",
            texture="Omelette esponjoso con interior jugoso.",
            ccp="Cocción en sartén de hierro a baja temperatura.",
            archetype="heptagon_s47_huevo_omelette_steakhouse",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear los champiñones laminados con la cebolla y el ajo picado en la mitad de la mantequilla.",
                "Cuajar los 18 huevos batidos en el resto de la mantequilla formando omelettes, rellenar con los champiñones y el queso manchego rallado, y doblar.",
            ],
        ),
        side=_course(
            title="Iced Matcha Ceremonial con Espuma Fría de Leche de Almendra y Vainilla (6°C) con 33Plus®",
            technique="iced_ceremonial_matcha_almond_foam_33plus_s47",
            serving_temp_c="6°C",
            note="Preparado Funcional Matutino 2/7 (Día 2 — 16 Nov, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): té verde matcha ceremonial japonés batido en frío con espuma de leche de almendra sin azúcar, extracto de vainilla y 33Plus® a 6°C.",
            thermo="Emulsión en frío a 6°C (0% calor).",
            flavor="Notas vegetales umami de matcha ceremonial japonés con espuma de leche de almendra y vainilla.",
            texture="Latte frío sedoso con corona de espuma ligera.",
            ccp="Disolver el matcha ceremonial y 33Plus® (30 g) en frío.",
            ingredients=[
                _ing("Té matcha", 12, "g", CAT_SPICE),
                _ing("Leche de almendra", 600, "ml", CAT_DAIRY),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 300, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Batir enérgicamente los 12 g de té matcha ceremonial en los 300 ml de agua purificada fría hasta disolver sin grumos.",
                "Espumar en frío los 600 ml de leche de almendra con el extracto de vainilla y los 30 g de 33Plus®, y verter sobre el matcha frío a 6°C.",
            ],
        ),
    )

    d1_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Verde Americana de Pepino en Rodajas, Cilantro de la Granja, Limón Real y Vinagreta al Vino Tinto",
            technique="american_cucumber_red_wine_salad_s47",
            note="Ensalada verde obligatoria para plato denso de carne molida ([R2]), libre de mantequilla y lácteos.",
            thermo="Servicio en frío a 8°C.",
            flavor="Pepino crujiente con vinagre de vino tinto, limón real y cilantro.",
            texture="Rodajas firmes y refrescantes.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar el pepino en rodajas y disponer con hojas de cilantro de la granja.",
                "Emulsionar el vinagre de vino tinto con jugo de limón real, aceite de oliva y sal de mar, y aliñar.",
            ],
        ),
        main=_course(
            title="Philly Skillet de Carne Molida de Res al Sartén de Hierro con Tiras de Pimiento Morrón Asado, Cebolla Caramelizada y Costra de Queso Manchego",
            technique="philly_ground_beef_pepper_skillet_s47",
            note="Escuela 2 (Inspiración IHOP): salteado estilo Philly en sartén de hierro con 660 g de carne molida de res (agotando los 300 g de alacena + 360 g de mercado), pimiento morrón asado, cebolla caramelizada y queso manchego fundido.",
            thermo="Dorado en sartén de hierro a 190°C y fundido de manchego a 175°C.",
            flavor="Clásico Philly americano con pimientos asados, cebolla dulce y queso manchego.",
            texture="Carne dorada y jugosa bajo capa de queso manchego fundido.",
            ccp="Descuenta exactamente los 300 g de Carne molida de alacena (0 g saldo).",
            archetype="heptagon_s47_res_philly_skillet_molida",
            ingredients=[
                _ing("Carne molida", 660, "g", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar la carne molida de res en sartén de hierro con aceite de coco neutro, ajo, orégano, sal con ajo y pimienta negra.",
                "Incorporar las julianas de pimiento morrón y cebolla caramelizada, cubrir con el queso manchego rallado y tapar 2 minutos para fundir.",
            ],
        ),
        side=_course(
            title="Ejotes Tiernos al Vapor Salteados con Ajo Dorado, Limón Real y Aceite de Coco Neutro",
            technique="steamed_garlic_green_beans_s47",
            note="Segunda guarnición de Comida ([R4-SIDE] 2/7: ejotes) libre de mantequilla y lácteos ([R2]).",
            thermo="Vapor de 4 minutos y salteado a 165°C.",
            flavor="Ejotes al ajo dorado y limón real.",
            texture="Vainas crujientes al dente.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Ejotes", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los ejotes al vapor durante 4 minutos.",
                "Saltear en aceite de coco neutro con el ajo picado, jugo de limón real y sal de mar.",
            ],
        ),
    )

    d1_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Consomé Americano de Infusión de Apio en Brunoise, Ajo Dorado, Tomillo y Limón Real en Agua Purificada",
            technique="american_celery_thyme_infusion_broth_s47",
            note="Caldo ligero nocturno elaborado en agua purificada de Granja El Herami con 260 g de apio de alacena y 3 g de tomillo (0 ml de fondo de pollo fantasma).",
            thermo="Infusión a 92°C por 8 minutos.",
            flavor="Notas herbales de apio, tomillo y ajo dorado con limón real.",
            texture="Consomé cristalino con brunoise tierna de apio.",
            ccp="Cero lácteos ([R2]) y 100% infusión vegetal en agua purificada.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Apio", 260, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Rehogar los 260 g de apio en brunoise y el ajo en el aceite de coco neutro con el tomillo durante 2 minutos.",
                "Verter los 960 ml de agua purificada de la granja con sal de mar, hervir 8 minutos y servir con jugo de limón real.",
            ],
        ),
        main=_course(
            title="Fajitas de Pechuga de Pavo al Grill a la Mantequilla de Hierbas Finas y Ajo sobre Zoodles de Calabacita y Abanico de Aguacate Hass",
            technique="herb_butter_turkey_zoodles_grill_s47",
            note="Escuela 2 (Inspiración IHOP): agotamiento exacto de los 700 g de pechuga de pavo de alacena ($0.00 MXN), asados al grill con mantequilla de hierbas finas y ajo sobre espirales de calabacita y aguacate Hass ([R5]).",
            thermo="Asado al grill a 180°C (74°C internos) y salteado corto de zoodles a 160°C.",
            flavor="Mantequilla de hierbas finas y ajo sobre pavo jugoso, zoodles y aguacate Hass.",
            texture="Tiras suaves de pavo con cintas al dente de calabacita.",
            ccp="Agota al 100% los 700 g de Pechuga de pavo en alacena (0 g saldo) y única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s47_pavo_zoodles_mantequilla_hierbas",
            ingredients=[
                _ing("Pechuga de pavo", 700, "g", CAT_PROT),
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Hierbas finas", 6, "g", CAT_SPICE),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar los 700 g de fajitas de pechuga de pavo en la mitad de la mantequilla con ajo, hierbas finas, sal de mar y pimienta negra.",
                "Saltear los zoodles de calabacita 2 minutos con el resto de la mantequilla y jugo de limón real, montar el pavo encima y coronar con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Horchata Fría Andaluza de Almendra Fileteada, Vainilla y Agua de Azahar (8°C) con 34Plus®",
            technique="andalusian_cold_almond_orange_blossom_horchata_34plus_s47",
            serving_temp_c="8°C",
            note="Preparado Funcional Nocturno 2/7 (Día 2 — 16 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): horchata blanca andaluza en frío que agota al 100% los 100 g de almendras fileteadas de alacena ($0.00 MXN), emulsionados con agua de azahar, vainilla y 34Plus® a 8°C.",
            thermo="Emulsión en frío a 8°C (0% calor).",
            flavor="Almendra blanca y vainilla con perfume floral de agua de azahar.",
            texture="Leche de almendra sedosa y refrescante a 8°C.",
            ccp="Agota al 100% los 100 g de Almendras fileteadas en alacena (0 g saldo).",
            ingredients=[
                _ing("Almendras fileteadas", 100, "g", CAT_FAT),
                _ing("Agua de azahar", 12, "ml", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Remojar previamente y licuar en frío los 100 g de almendras fileteadas de alacena con los 900 ml de agua purificada fría hasta obtener una horchata tersa.",
                "Integrar los 12 ml de agua de azahar, el extracto de vainilla y los 30 g de 34Plus®, batir 10 segundos y servir a 8°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 2: MARTES 17 NOV — 🌴 ESCUELA 3: ALTA COCINA DEL SURESTE YUCATECO-TABASQUEÑO (Inspiración El Teapaneco)
    # Veg families: Desayuno (nopales) | Comida (lechuga, morron, acelgas) | Cena (calabacitas)
    # =========================================================================
    d2_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.4,
        starter=_course(
            title="Macerado del Sureste de Rubíes de Granada de la Granja y Canela con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="teapaneco_pomegranate_cinnamon_cup_s47",
            note="Granada de la granja sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada a la canela con nuez de la India y nuez pecana.",
            texture="Arilos jugosos con crocancia de semillas.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 160, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Perfumar los arilos de granada de la granja con la canela molida en copas frías.",
                "Añadir las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Huevos Motuleños Cetogénicos sobre Pencas de Nopal de la Granja Asadas al Comal en Costra de Queso Manchego y Recado Rojo de Achiote y Cebolla",
            technique="keto_motulenos_nopal_achiote_s47",
            note="Escuela 3 (Inspiración El Teapaneco): 3 huevos por comensal al comal sobre penca de nopal de la granja con costra dorada de queso manchego y reducción yucateca de cebolla y achiote.",
            thermo="Asado de nopal y costra de manchego a 180°C y huevos al comal a 145°C.",
            flavor="Sabor yucateco de achiote suave, cebolla asada y queso manchego dorado.",
            texture="Base firme de nopal y costra de queso con yema tierna.",
            ccp="Achiote 100% libre de capsaicina ([R1]).",
            archetype="heptagon_s47_huevo_motulenos_nopal",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Nopales", 420, "g", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Achiote", 12, "g", CAT_SPICE),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar las pencas de nopal de la granja al comal, cubrir con el queso manchego para formar costra y sofreír la cebolla con el achiote en aceite de coco neutro.",
                "Cocinar los 18 huevos al comal, montar sobre los nopales con costra de manchego, bañar con el recado de achiote y decorar con cilantro de la granja.",
            ],
        ),
        side=_course(
            title="Batido Californiano de Aguacate Hass, Hojas de Albahaca, Leche de Almendra y Limón Real (6°C) con 33Plus®",
            technique="californian_avocado_basil_almond_smoothie_33plus_s47",
            serving_temp_c="6°C",
            note="Preparado Funcional Matutino 3/7 (Día 3 — 17 Nov, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): batido cremoso en frío que utiliza la única pieza diaria de aguacate Hass ([R5]) emulsionada con hojas de albahaca, leche de almendra, limón real y 33Plus® a 6°C.",
            thermo="Emulsión en frío a 6°C (0% calor).",
            flavor="Aguacate Hass sedoso con notas aromáticas de albahaca y limón real.",
            texture="Batido aterciopelado a 6°C.",
            ccp="Única presencia diaria de aguacate ([R5]) y 33Plus® (30 g) integrado en frío.",
            ingredients=[
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Albahaca", 18, "g", CAT_VEG),
                _ing("Leche de almendra", 480, "ml", CAT_DAIRY),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Agua purificada", 240, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar en frío la pulpa del aguacate Hass con las hojas de albahaca, los 480 ml de leche de almendra, el agua purificada fría y el jugo de limón real.",
                "Integrar los 30 g de 33Plus® en el último pulso y servir a 6°C.",
            ],
        ),
    )

    d2_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Costera del Sureste de Lechuga Romana, Cilantro de la Granja, Limón Real y Aceite de Oliva VEVO",
            technique="southeast_coastal_romaine_salad_s47",
            note="Ensalada verde crujiente sin lácteos ni mantequilla ([R2]) para abrir el servicio de Salmón Tikin Xic.",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga al limón real con cilantro de la granja.",
            texture="Hojas crujientes.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las hojas de lechuga troceadas con el cilantro de la granja.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Lomo de Salmón Estilo Tikin Xic Yucateco al Sartén en Adobo Suave de Achiote, Limón Real, Orégano, Mantequilla y Juliana de Pimiento Morrón",
            technique="yucatecan_tikin_xic_salmon_skillet_s47",
            note="Escuela 3 (Inspiración El Teapaneco): lomo de salmón marinado en adobo yucateco Tikin Xic de achiote, jugo de limón real, orégano y ajo, sellado en mantequilla con juliana de pimiento morrón y cebolla.",
            thermo="Sellado en sartén a 180°C hasta 62°C internos.",
            flavor="Recado rojo yucateco Tikin Xic con mantequilla, limón real y morrón dulce.",
            texture="Lomo jugoso de salmón con pimientos tiernos.",
            ccp="Sin costra de semillas para preservar firma única [R10-DNA].",
            archetype="heptagon_s47_salmon_tikin_xic_sureste",
            ingredients=[
                _ing("Lomo de salmón", 720, "g", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Achiote", 18, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Untar los lomos de salmón con el achiote disuelto en jugo de limón real, ajo, orégano y sal de mar.",
                "Sellar en sartén con los 60 g de mantequilla junto con las julianas de pimiento morrón y cebolla.",
            ],
        ),
        side=_course(
            title="Hojas de Acelga de la Granja Salteadas al Ajo Dorado, Limón Real y Aceite de Coco Neutro",
            technique="sauteed_farm_chard_garlic_s47",
            note="Tercera guarnición de Comida ([R4-SIDE] 3/7: acelgas) libre de mantequilla y lácteos ([R2]).",
            thermo="Salteado rápido a 175°C por 3 minutos.",
            flavor="Acelgas de la granja al ajo dorado y limón real.",
            texture="Hojas sedosas y tallos tiernos.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Acelgas", 480, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo en aceite de coco neutro e incorporar las acelgas de la granja troceadas.",
                "Saltear 3 minutos y terminar con jugo de limón real y sal de mar.",
            ],
        ),
    )

    d2_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Sopa de Lima Yucateca en Infusión de Agua Purificada con Ajo Dorado, Orégano, Cilantro de la Granja y Limón Real",
            technique="yucatecan_lime_herb_water_broth_s47",
            note="Sopa de lima nocturna elaborada en infusión aromática con Agua purificada de Granja El Herami (0 ml de fondo de pollo fantasma), libre de lácteos ([R2]).",
            thermo="Infusión herbal y cítrica a 92°C por 8 minutos.",
            flavor="Perfume cítrico de limón real con orégano, ajo dorado y cilantro de la granja.",
            texture="Caldo cristalino y aromático.",
            ccp="100% infusión en Agua purificada de la Granja.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar suavemente el ajo en el aceite de coco neutro con el orégano y verter los 960 ml de agua purificada con sal de mar; hervir 8 minutos.",
                "Perfumar fuera del fuego con jugo de limón real y cilantro de la granja picado.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra Tabasqueñas al Horno en Salsa Cremosa de Yogur Griego, Cilantro de la Granja y Comino sobre Medallones de Calabacita",
            technique="tabasco_baked_tilapia_yogurt_cilantro_s47",
            note="Escuela 3 (Inspiración El Teapaneco): primer servicio de fajitas de mojarra de alacena (900 g de 2,720 g = $0.00 MXN) horneadas sobre medallones de calabacita con emulsión tabasqueña de yogur griego (440 g), cilantro de la granja y comino.",
            thermo="Horneado a 180°C por 12 minutos.",
            flavor="Pescado blanco tierno en salsa verde cremosa de yogur griego y cilantro de la granja.",
            texture="Filetes suaves de mojarra sobre calabacitas asadas.",
            ccp="El aguacate de la jornada se sirve en el batido matutino ([R5]).",
            archetype="heptagon_s47_mojarra_horno_yogur_tabasco",
            ingredients=[
                _ing("Fajitas de mojarra", 900, "g", CAT_PROT),
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Yogur griego", 440, "g", CAT_DAIRY),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer los 900 g de fajitas de mojarra sobre medallones de calabacita con aceite de coco neutro, comino y sal de mar, y hornear 12 minutos a 180°C.",
                "Emulsionar los 440 g de yogur griego con el cilantro de la granja y el jugo de limón real, y napar el pescado al salir del horno.",
            ],
        ),
        side=_course(
            title="Leche Persa Tibia de Pistache, Cardamomo Verde y Vainilla (52°C) con 34Plus®",
            technique="warm_persian_pistachio_cardamom_milk_34plus_s47",
            serving_temp_c="52°C",
            note="Preparado Funcional Nocturno 3/7 (Día 3 — 17 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): leche persa tibia de pistache (120 g = 50 g de alacena + 70 g de mercado), cardamomo verde aromático, vainilla y 34Plus® a 52°C.",
            thermo="Emulsión en licuadora con agua tibia a 52°C.",
            flavor="Pistache tostado con perfume exótico de cardamomo verde y vainilla.",
            texture="Leche esmeralda tersa y reconfortante a 52°C.",
            ccp="Descuenta los 50 g de Pistaches de alacena (0 g saldo) y licúa a 52°C con 34Plus® (30 g).",
            ingredients=[
                _ing("Pistaches", 120, "g", CAT_FAT),
                _ing("Cardamomo verde", 2, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar los 120 g de pistaches con los 960 ml de agua purificada tibia (52°C), los 2 g de cardamomo verde y el extracto de vainilla hasta obtener una leche esmeralda tersa.",
                "Incorporar los 30 g de 34Plus® y batir 10 segundos.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 3: MIÉRCOLES 18 NOV — 🇪🇸 ESCUELA 4: ASADOR CASTELLANO Y TAPAS ESPAÑOLAS
    # Veg families: Desayuno (calabacitas) | Comida (pepino, champinon, espinacas) | Cena (morron)
    # =========================================================================
    d3_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Espejo Castellano de Rubíes de Granada de la Granja al Limón Real con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="castilian_pomegranate_citrus_mirror_s47",
            note="Granada de la granja al limón real sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada al limón real con nueces.",
            texture="Arilos crujientes con nuez pecana.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Disponer los arilos de granada de la granja en platos fríos con jugo de limón real.",
                "Acompañar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Frittata Castellana al Sartén de Huevos a la Mantequilla con Medallones de Calabacita Confitada, Cebolla, Orégano y Queso Manchego",
            technique="castilian_zucchini_manchego_frittata_s47",
            note="Escuela 4 (Asador Castellano): frittata española de 3 huevos por comensal cuajada en mantequilla con calabacitas confitadas, cebolla, orégano y queso manchego fundido.",
            thermo="Confitado a 135°C y cuajado en sartén a 140°C.",
            flavor="Sabor de mesón español con calabacita tierna, mantequilla y queso manchego.",
            texture="Frittata jugosa y dorada.",
            ccp="Cuajado uniforme sin resecar.",
            archetype="heptagon_s47_huevo_frittata_castellana",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Calabacitas", 320, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Confitar las calabacitas en medias lunas y la cebolla en los 60 g de mantequilla con orégano.",
                "Verter los 18 huevos batidos con sal de mar y pimienta negra, esparcir el queso manchego rallado y cuajar a fuego lento.",
            ],
        ),
        side=_course(
            title="Infusión Tónica de Rooibos Rojo Sudafricano, Anís Estrella y Limón Real (55°C) con 33Plus®",
            technique="south_african_rooibos_star_anise_tonic_33plus_s47",
            serving_temp_c="55°C",
            note="Preparado Funcional Matutino 4/7 (Día 4 — 18 Nov, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): infusión antioxidante de rooibos rojo sudafricano, anís estrella y limón real de la granja templada a 55°C con 33Plus®.",
            thermo="Infusión a 88°C por 5 minutos y templado a 55°C.",
            flavor="Rooibos rojo amaderado con perfume especiado de anís estrella y toque cítrico de limón real.",
            texture="Infusión color ámbar rojizo limpia a 55°C.",
            ccp="Templar a 55°C antes de disolver 33Plus® (30 g).",
            ingredients=[
                _ing("Rooibos rojo", 18, "g", CAT_SPICE),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Limones", 45, "g", CAT_VEG),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar los 18 g de rooibos rojo y los 3 g de anís estrella en los 1,080 ml de agua purificada caliente durante 5 minutos y colar.",
                "Templar a 55°C, añadir el jugo de limón real de la granja y disolver los 30 g de 33Plus®.",
            ],
        ),
    )

    d3_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada del Mesón Castellano de Pepino en Láminas, Orégano, Limón Real y Aceite de Oliva VEVO",
            technique="castilian_cucumber_oregano_salad_s47",
            note="Ensalada verde crujiente sin lácteos ni mantequilla ([R2]) para abrir la Comida de la Escuela 4.",
            thermo="Servicio en frío a 8°C.",
            flavor="Pepino al orégano y limón real.",
            texture="Láminas crujientes.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar el pepino en láminas delgadas y disponer en platos fríos.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Pechuga de Pollo al Ajillo Castellano Dorada en Mantequilla con Champiñones Laminados, Romero de la Granja, Limón Real y Aguacate Hass",
            technique="castilian_garlic_butter_chicken_mushrooms_s47",
            note="Escuela 4 (Asador Castellano): fajitas de pechuga de pollo doradas al sartén en mantequilla con ajo laminado, champiñones, romero de la granja y aguacate Hass ([R5]).",
            thermo="Sellado en sartén a 180°C (74°C internos).",
            flavor="Clásico pollo al ajillo español con mantequilla, champiñones y romero.",
            texture="Pechuga jugosa con champiñones dorados y aguacate cremoso.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s47_pollo_ajillo_castellano",
            ingredients=[
                _ing("Pechuga de pollo", 660, "g", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Ajo", 5, "g", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo laminado y el romero de la granja en los 60 g de mantequilla e incorporar la pechuga de pollo y los champiñones.",
                "Terminar con jugo de limón real y servir acompañado de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Hojas de Espinaca Salteadas al Ajo Dorado, Limón Real y Aceite de Coco Neutro",
            technique="garlic_coconut_oil_spinach_side_s47",
            note="Cuarta guarnición de Comida ([R4-SIDE] 4/7: espinacas) que agota exactamente los 260 g de espinacas en alacena ($0.00 MXN compra), libre de mantequilla y lácteos ([R2]).",
            thermo="Salteado corto a 165°C por 2 minutos.",
            flavor="Espinacas tiernas al ajo y limón real.",
            texture="Hojas sedosas.",
            ccp="Agota al 100% los 260 g de Espinacas de alacena (0 g saldo, $0.00 MXN).",
            ingredients=[
                _ing("Espinacas", 260, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo laminado en el aceite de coco neutro.",
                "Incorporar los 260 g de espinacas de alacena por 2 minutos y sazonar con jugo de limón real y sal de mar.",
            ],
        ),
    )

    d3_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Sopa Castellana de Cebolla Confitada, Ajo Dorado y Romero de la Granja en Infusión de Agua Purificada",
            technique="castilian_onion_rosemary_water_soup_s47",
            note="Sopa castellana nocturna elaborada en infusión lenta de cebolla confitada, ajo y romero en agua purificada de la granja (0 ml de fondo de pollo fantasma), libre de lácteos ([R2]).",
            thermo="Confitado a 130°C e infusión a 92°C por 10 minutos.",
            flavor="Dulzor de cebolla confitada con ajo dorado y romero de la granja.",
            texture="Caldo sedoso con juliana de cebolla.",
            ccp="Cero lácteos ([R2]) y 0 ml de fondo de pollo preexistente.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Confitar la cebolla fileteada con el ajo y el romero de la granja en aceite de coco neutro durante 6 minutos.",
                "Verter los 960 ml de agua purificada y sal de mar, hervir suavemente 10 minutos y servir caliente.",
            ],
        ),
        main=_course(
            title="Cazuela Murciana al Sartén de Pimientos Morrones Asados y Atún en Emulsión Cremosa de Mayonesa al Limón, Cilantro, Comino y Queso Manchego Fundido",
            technique="murcian_roasted_pepper_tuna_skillet_s47",
            note="Escuela 4 (Asador Castellano): agotamiento exacto de los 560 g de atún en agua y de los 200 g de mayonesa de alacena ($0.00 MXN), complementados para 6 comensales con 120 g de queso manchego fundido al sartén sobre pimientos morrones asados con cilantro y comino.",
            thermo="Salteado en sartén de hierro a 170°C, ligado fuera del fuego con la mayonesa y gratinado corto de manchego.",
            flavor="Tapa española de pimientos asados con atún, cilantro, comino, emulsión de mayonesa al limón real y queso manchego fundido.",
            texture="Tiras dulces de morrón con relleno cremoso sin corte térmico.",
            ccp="Agota al 100% los 560 g de Atún en agua y los 200 g de Mayonesa de alacena (0 g saldo).",
            archetype="heptagon_s47_atun_cazuela_murciana_mayonesa",
            ingredients=[
                _ing("Atún en agua", 560, "g", CAT_PROT),
                _ing("Morrón", 3, "piezas", CAT_VEG),
                _ing("Mayonesa", 200, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar y cortar en tiras los pimientos morrones y saltearlos en sartén con el ajo, el comino y el aceite de coco neutro.",
                "Retirar un instante del fuego para integrar los 560 g de atún drenado ligados con los 200 g de mayonesa de alacena, cilantro de la granja y jugo de limón real; cubrir con los 120 g de queso manchego rallado y tapar el sartén 2 minutos para fundir.",
            ],
        ),
        side=_course(
            title="Crema Helada Mediterránea Estilo Halva de Yogur Griego, Tahini de Ajonjolí y Canela (6°C) con 34Plus®",
            technique="mediterranean_halva_tahini_yogurt_cream_34plus_s47",
            serving_temp_c="6°C",
            note="Preparado Funcional Nocturno 4/7 (Día 4 — 18 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): crema helada de cuchara inspirada en el halva mediterráneo con 480 g de yogur griego de alacena, pasta de ajonjolí (tahini), canela, vainilla y 34Plus® a 6°C.",
            thermo="Emulsión en frío a 6°C (0% calor).",
            flavor="Sésamo tostado estilo halva con canela, vainilla y acidez láctica de yogur griego.",
            texture="Crema untuosa y densa de cuchara a 6°C.",
            ccp="Integrar 34Plus® (30 g) en frío en la emulsión de yogur y tahini.",
            ingredients=[
                _ing("Yogur griego", 480, "g", CAT_DAIRY),
                _ing("Tahini de ajonjolí", 60, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Batir en frío los 480 g de yogur griego con los 60 g de tahini de ajonjolí, la canela molida y el extracto de vainilla hasta formar una crema homogénea estilo halva.",
                "Incorporar los 30 g de 34Plus®, batir suavemente y servir en copas frías a 6°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 4: JUEVES 19 NOV — 🇫🇷 ESCUELA 5: BISTRÓ FRANCÉS-EUROPEO Y ALTA PANADERÍA KETO (Inspiración Alda)
    # Veg families: Desayuno (champinon) | Comida (lechuga, ejotes, brocoli) | Cena (acelgas, calabacitas)
    # =========================================================================
    d4_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Copa Bistró de Rubíes de Granada de la Granja con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="bistro_pomegranate_nut_cup_s47",
            note="Granada de la granja sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana (distinta a las fresas del Porridge en Tiempo 3 [R4]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada de la granja con nuez de la India y nuez pecana.",
            texture="Arilos jugosos con nueces crujientes.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 80, "g", CAT_FAT),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Servir los arilos de granada de la granja en copas frías.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Galette Bistró sin Harina de Huevos a la Mantequilla Rellena de Duxelles de Champiñones, Cebolla, Hierbas Finas y Queso Manchego",
            technique="bistro_mushroom_duxelles_egg_galette_s47",
            note="Escuela 5 (Bistró Europeo): galette francesa al sartén con 3 huevos por comensal, mantequilla, duxelles de champiñones, hierbas finas y los últimos 120 g de queso manchego de alacena (total semanal = 1,000 g -> 0 g saldo).",
            thermo="Cocción en sartén a 140°C.",
            flavor="Bistró parisino con mantequilla, champiñones, hierbas finas y manchego.",
            texture="Galette dorada al sartén con centro fundente.",
            ccp="Agota al 100% los 1,000 g de Queso manchego en alacena (0 g saldo).",
            archetype="heptagon_s47_huevo_galette_duxelles_bistro",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Hierbas finas", 7, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear finamente los champiñones y la cebolla en la mitad de la mantequilla con las hierbas finas.",
                "Formar las galettes en sartén con los 18 huevos batidos y el resto de la mantequilla, rellenar con la duxelles y los 120 g de queso manchego, y plegar los bordes.",
            ],
        ),
        side=_course(
            title="Porridge Frío Cetogénico (No-Oats) de Corazones de Cáñamo, Linaza Dorada, Fresas y Leche de Almendra (6°C) con 33Plus®",
            technique="keto_no_oats_hemp_flax_strawberry_porridge_33plus_s47",
            serving_temp_c="6°C",
            note="Preparado Funcional Matutino 5/7 (Día 5 — 19 Nov, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): porridge cetogénico sin cereales (No-Oats) de corazones de cáñamo y linaza dorada molida hidratados en leche de almendra con vainilla y 33Plus®, coronado con los 200 g de fresas de alacena (0 g saldo).",
            thermo="Hidratación en frío a 6°C (0% calor).",
            flavor="Porridge cremoso de cáñamo, linaza dorada y vainilla con fresas en brunoise.",
            texture="Textura de avena cetogénica cremosa de cuchara con dados de fresa.",
            ccp="Agota al 100% los 200 g de Fresas en alacena (0 g saldo, $0.00 MXN).",
            ingredients=[
                _ing("Corazones de cáñamo", 90, "g", CAT_FAT),
                _ing("Linaza dorada molida", 60, "g", CAT_FAT),
                _ing("Fresas", 200, "g", CAT_FRUIT),
                _ing("Leche de almendra", 480, "ml", CAT_DAIRY),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Hidratar en frío los 90 g de corazones de cáñamo y los 60 g de linaza dorada molida en los 480 ml de leche de almendra con el extracto de vainilla y los 30 g de 33Plus® durante 10 minutos.",
                "Servir en tazones a 6°C y coronar con los 200 g de fresas de alacena cortadas en brunoise.",
            ],
        ),
    )

    d4_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Bistró de Lechuga Romana, Vinagre de Vino Tinto, Limón Real y Aceite de Oliva VEVO",
            technique="french_bistro_red_wine_romaine_salad_s47",
            note="Ensalada verde francesa sin lácteos ni mantequilla ([R2]) para abrir el servicio de Flat Steak.",
            thermo="Servicio en frío a 8°C.",
            flavor="Vinagreta bordelesa de vino tinto y limón real sobre lechuga.",
            texture="Hojas crujientes.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga en ensaladera fría.",
                "Emulsionar el vinagre de vino tinto con el jugo de limón real, el aceite de oliva y la sal de mar.",
            ],
        ),
        main=_course(
            title="Medallones de Flat Steak al Sartén Bistró con Mantequilla de Tomillo, Cebolla Caramelizada y Ejotes Franceses",
            technique="bistro_thyme_butter_flat_steak_skillet_s47",
            note="Escuela 5 (Bistró Europeo): medallones de flat steak sellados en sartén de hierro (sin parrilla) con mantequilla de tomillo (3 g de alacena), cebolla caramelizada y ejotes tiernos.",
            thermo="Sellado en sartén a 195°C (65°C internos).",
            flavor="Mantequilla francesa al tomillo y cebolla caramelizada sobre res jugosa.",
            texture="Medallones tiernos con ejotes al dente.",
            ccp="Cocción en sartén para preservar huella única [R10-DNA].",
            archetype="heptagon_s47_res_medallones_tomillo_bistro",
            ingredients=[
                _ing("Flat steak", 660, "g", CAT_PROT),
                _ing("Ejotes", 300, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar los medallones de flat steak en sartén caliente con sal de mar y pimienta negra.",
                "Bañar con los 60 g de mantequilla fundida con el ajo, el tomillo, la cebolla caramelizada y los ejotes previamente blanqueados.",
            ],
        ),
        side=_course(
            title="Floretes de Brócoli al Vapor con Limón Real, Orégano y Aceite de Oliva VEVO",
            technique="steamed_lemon_oregano_broccoli_s47",
            note="Quinta guarnición de Comida ([R4-SIDE] 5/7: brócoli) libre de mantequilla y lácteos ([R2]).",
            thermo="Vapor a 96°C por 5 minutos.",
            flavor="Brócoli al vapor con limón real y orégano.",
            texture="Floretes firmes al dente.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Brócoli", 420, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los floretes de brócoli al vapor durante 5 minutos.",
                "Aliñar con aceite de oliva extra virgen, jugo de limón real, orégano y sal de mar.",
            ],
        ),
    )

    d4_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Consomé Bistró de Infusión de Tallos de Apio, Hojas de Acelga de la Granja, Ajo Dorado y Romero en Agua Purificada",
            technique="bistro_celery_chard_rosemary_water_consomme_s47",
            note="Caldo francés nocturno que utiliza exactamente los 200 g de apio disponibles en alacena ($0.00 MXN) con acelgas y romero de la granja en agua purificada (0 ml de fondo de pollo fantasma), libre de lácteos ([R2]).",
            thermo="Infusión a 92°C por 7 minutos.",
            flavor="Apio, acelgas tiernas y romero de la granja con ajo dorado.",
            texture="Caldo limpio con brunoise de apio y cintas de acelga.",
            ccp="Cubre al 100% los 200 g de Apio desde alacena ($0.00 MXN) y 100% infusión vegetal en Agua purificada.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Apio", 200, "g", CAT_VEG),
                _ing("Acelgas", 300, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Rehogar los 200 g de apio en brunoise con el ajo y el romero de la granja en aceite de coco neutro y verter los 960 ml de agua purificada con sal de mar; hervir 5 minutos.",
                "Incorporar las cintas de acelga de la granja por 2 minutos y servir con jugo de limón real.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra a la Grenobloise Bistró Doradas en Mantequilla de Alcaparras y Limón Real sobre Cintas de Calabacita y Aguacate Hass",
            technique="french_grenobloise_caper_tilapia_s47",
            note="Escuela 5 (Bistró Europeo): segundo servicio de fajitas de mojarra de alacena (900 g = $0.00 MXN) doradas al sartén en mantequilla noisette con 24 g de alcaparras de alacena, limón real, calabacitas y aguacate Hass ([R5]).",
            thermo="Cocción en sartén a 175°C hasta 63°C internos.",
            flavor="Clásica salsa francesa Grenobloise de mantequilla, alcaparras y limón real.",
            texture="Filetes suaves de mojarra con cintas de calabacita y aguacate.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s47_mojarra_grenobloise_bistro",
            ingredients=[
                _ing("Fajitas de mojarra", 900, "g", CAT_PROT),
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Alcaparras", 24, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar los 900 g de fajitas de mojarra y las cintas de calabacita en la mitad de la mantequilla con sal de mar y pimienta negra.",
                "Fundir el resto de la mantequilla con las 24 g de alcaparras y el jugo de limón real, bañar el pescado y acompañar con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Crema Catalana Cetogénica Tibia Bistró de Queso Philadelphia, Anís Estrella, Albahaca y Ralladura de Limón Real (52°C) con 34Plus®",
            technique="bistro_keto_crema_catalana_philadelphia_anise_basil_34plus_s47",
            serving_temp_c="52°C",
            note="Preparado Funcional Nocturno 5/7 (Día 5 — 19 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): crema catalana cetogénica tibia emulsionada a 52°C con 120 g de queso Philadelphia de alacena ($0.00 MXN), infusión de anís estrella y hojas de albahaca de alacena, ralladura de limón real de Granja El Herami y 34Plus®.",
            thermo="Infusión aromática a 88°C y emulsión sedosa a 52°C (<= 55°C).",
            flavor="Notas mediterráneas de crema catalana al anís estrella, albahaca aromática y ralladura cítrica de limón real.",
            texture="Crema aterciopelada y reconfortante a 52°C.",
            ccp="Emplea 120 g de Queso Philadelphia de alacena (consumo pendiente total = 120+80+120 = 320 g -> 580 g saldo S48) y 34Plus® (30 g) a 52°C.",
            ingredients=[
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Albahaca", 12, "g", CAT_SPICE),
                _ing("Limones", 36, "g", CAT_VEG),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar los 3 g de anís estrella y los 12 g de hojas de albahaca en los 900 ml de agua purificada caliente por 4 minutos, colar y enfriar a 52°C; licuar con los 120 g de queso Philadelphia, la ralladura de limón real y el extracto de vainilla.",
                "Incorporar los 30 g de 34Plus®, batir 10 segundos y servir tibio a 52°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 5: VIERNES 20 NOV — 🌊 ESCUELA 6: PACÍFICO & ORIENTE (Costa Mexicana, Teppanyaki & Curry Dorado)
    # Veg families: Desayuno (nopales) | Comida (pepino, brocoli, coliflor) | Cena (morron)
    # =========================================================================
    d5_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Copa del Pacífico de Rubíes de Granada de la Granja a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="pacific_pomegranate_vanilla_cup_s47",
            note="Granada de la granja sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada a la vainilla con nueces.",
            texture="Arilos jugosos con semillas crujientes.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Semillas y nueces mixtas", 70, "g", CAT_FAT),
                _ing("Nuez de la India", 80, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Perfumar los arilos de granada de la granja con el extracto de vainilla.",
                "Coronar con los 70 g de semillas y nueces mixtas, los 80 g de nuez de la India y los 60 g de nuez pecana.",
            ],
        ),
        main=_course(
            title="Tamagoyaki Costero al Sartén de Huevos a la Mantequilla Relleno de Juliana de Nopal de la Granja, Cilantro y Queso Philadelphia Cremoso",
            technique="coastal_nopal_philadelphia_tamagoyaki_s47",
            note="Escuela 6 (Pacífico & Oriente): rollo japonés Tamagoyaki de 3 huevos por comensal dorado al sartén en mantequilla y relleno de juliana de nopal de la granja, cilantro y 80 g de queso Philadelphia de alacena (relevo quirúrgico de queso de cabra -> $0.00 MXN).",
            thermo="Laminado en capas en sartén a 140°C.",
            flavor="Fusión Pacífico-Japón con mantequilla, nopal asado y cremosidad fundente de queso Philadelphia.",
            texture="Rollo multicapa esponjoso con centro cremoso.",
            ccp="Relevo quirúrgico EGM: 80 g de Queso Philadelphia de alacena ($0.00 MXN compra).",
            archetype="heptagon_s47_huevo_tamagoyaki_nopal_cabra",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Nopales", 360, "g", CAT_VEG),
                _ing("Queso Philadelphia", 80, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Asar la juliana de nopal de la granja con cilantro picado.",
                "Cuajar los 18 huevos batidos en capas sucesivas en el sartén con los 60 g de mantequilla, rellenar con los nopales y los 80 g de queso Philadelphia, y enrollar estilo Tamagoyaki.",
            ],
        ),
        side=(
            _build_holiday_apple_punch_33plus_course()
            if int(target_week) == 47
            else _course(
                title="Lassi Purpúreo Probiótico de Zarzamora, Yogur Griego, Anís Estrella y Vainilla (6°C) con 33Plus®",
                technique="blackberry_star_anise_probiotic_lassi_33plus_s47",
                serving_temp_c="6°C",
                note="Preparado Funcional Matutino 6/7 (100% Inédito en Ventana de 4 Semanas [R10-DNA]): bebida probiótica tipo Lassi batida en frío con yogur griego, zarzamora antioxidante, anís estrella, vainilla y 33Plus® a 6°C.",
                thermo="Emulsión en frío a 6°C (0% calor).",
                flavor="Zarzamora vibrante con eco especiado de anís estrella y vainilla en yogur griego.",
                texture="Lassi líquido aterciopelado color púrpura a 6°C.",
                ccp="100% cubierto en alacena y 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Yogur griego", 480, "g", CAT_DAIRY),
                    _ing("Zarzamora", 180, "g", CAT_FRUIT),
                    _ing("Anís estrella", 3, "g", CAT_SPICE),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 420, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar los 3 g de anís estrella en 120 ml de agua purificada caliente por 4 minutos, colar y enfriar en hielo con los 300 ml restantes de agua purificada.",
                    "Licuar en frío los 480 g de yogur griego con los 180 g de zarzamora de alacena, el extracto de vainilla, la infusión fría de anís estrella y los 30 g de 33Plus®; servir a 6°C.",
                ],
            )
        ),
    )

    d5_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Oriental Sunomono de Pepino en Cintas, Cilantro de la Granja, Limón Real y Aceite de Oliva VEVO",
            technique="oriental_cucumber_sunomono_salad_s47",
            note="Ensalada oriental sin lácteos ni mantequilla ([R2]) para abrir la Comida de la Escuela 6.",
            thermo="Maceración en frío a 8°C.",
            flavor="Cintas de pepino al limón real y cilantro.",
            texture="Cintas crujientes.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar el pepino en cintas longitudinales con pelador.",
                "Aliñar con jugo de limón real, cilantro de la granja picado, aceite de oliva y sal de mar.",
            ],
        ),
        main=_course(
            title="Lomo de Salmón del Pacífico al Sartén en Velouté Tailandés de Leche de Coco, Cúrcuma y Cilantro con Floretes de Brócoli y Aguacate Hass",
            technique="thai_coconut_turmeric_salmon_broccoli_s47",
            note="Escuela 6 (Pacífico & Oriente): lomo de salmón sellado al sartén (720 g de 1,470 g -> 750 g saldo S48) y bañado con 240 ml de leche de coco de alacena ($0.00 MXN), cúrcuma y cilantro sobre brócoli con aguacate Hass ([R5]).",
            thermo="Sellado a 180°C y reducción de leche de coco a 85°C.",
            flavor="Salsa tailandesa de leche de coco y cúrcuma sin picante con salmón y aguacate.",
            texture="Lomo jugoso con floretes de brócoli al dente.",
            ccp="100% cubierto en alacena y única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s47_salmon_veloute_coco_brocoli",
            ingredients=[
                _ing("Lomo de salmón", 720, "g", CAT_PROT),
                _ing("Brócoli", 360, "g", CAT_VEG),
                _ing("Leche de coco", 240, "ml", CAT_FAT),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Cúrcuma", 12, "g", CAT_SPICE),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar los lomos de salmón y los floretes de brócoli en aceite de coco neutro con el ajo y la sal de mar.",
                "Bañar con los 240 ml de leche de coco emulsionados con la cúrcuma y el cilantro de la granja, y acompañar con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Floretes de Coliflor Rostizados al Wok con Cúrcuma, Limón Real y Aceite de Oliva VEVO",
            technique="wok_turmeric_roasted_cauliflower_s47",
            note="Sexta guarnición de Comida ([R4-SIDE] 6/7: coliflor) libre de mantequilla y lácteos ([R2]).",
            thermo="Rostizado al wok a 185°C por 7 minutos.",
            flavor="Coliflor dorada a la cúrcuma, aceite de oliva y limón real.",
            texture="Floretes firmes con bordes tostados.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Coliflor", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Cúrcuma", 6, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear los floretes de coliflor en el wok caliente con cúrcuma y sal de mar.",
                "Terminar fuera del fuego con aceite de oliva extra virgen y jugo de limón real.",
            ],
        ),
    )

    d5_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Caldo Claro del Pacífico en Infusión de Agua Purificada con Ajo Dorado, Cilantro de la Granja y Limón Real",
            technique="pacific_garlic_cilantro_water_broth_s47",
            note="Caldo oriental nocturno elaborado en infusión de agua purificada de Granja El Herami con ajo dorado y cilantro (0 ml de fondo de pollo fantasma).",
            thermo="Infusión a 92°C por 7 minutos.",
            flavor="Ajo dorado, cilantro de la granja y limón real.",
            texture="Caldo diáfano y reconfortante.",
            ccp="100% infusión en Agua purificada de la Granja.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo laminado en el aceite de coco neutro y verter los 960 ml de agua purificada con sal de mar; hervir 7 minutos.",
                "Añadir al momento de servir el cilantro de la granja y el jugo de limón real.",
            ],
        ),
        main=_course(
            title="Teppanyaki Oriental al Wok de Pechuga de Pollo de Despiece con Germinado, Pimiento Morrón, Nuez de la India Tostada y Salsa de Soya",
            technique="teppanyaki_chicken_sprouts_cashews_wok_s47",
            note="Escuela 6 (Pacífico & Oriente — Despiece Anatómico Contable EGM): cubre los 660 g de pollo mediante el despiece en cocina del Pollo entero crudo de alacena (1 pieza ~1,800 g -> 500 g de pechuga limpia sin hueso + 160 g de pulpa deshuesada de los 2 muslos = 660 g exactos, $0.00 MXN compra), reservando las 2 piernas (~220 g netos) y el huacal/rabadilla/alas para elaborar 4,500–6,300 ml de Fondo claro de pollo casero ($0.00 MXN) rumbo a la Semana 48.",
            thermo="Salteado al wok a 190°C.",
            flavor="Umami japonés de salsa de soya y ajo con crocancia de nuez de la India tostada y germinado.",
            texture="Tiras jugosas de pechuga y muslo deshuesado con vegetales crujientes.",
            ccp="Despiece anatómico de Pollo entero (1 -> 0 piezas; Pechuga de pavo intacta en 1,400 g; habilita 2 piernas ~220 g y Fondo claro de pollo 4.5–6.3 L para S48).",
            archetype="heptagon_s47_pollo_teppanyaki_nuez_india",
            ingredients=[
                _ing("Pechuga de pollo" if int(target_week) == 47 else "Pechuga de pollo", 660, "g", CAT_PROT),
                _ing("Germinado", 100, "g", CAT_VEG),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Salsa de soya", 24, "ml", CAT_SPICE),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Despiezar en cocina el pollo entero crudo (~1,800 g): extraer la pechuga limpia sin hueso (~500 g) y deshuesar los 2 muslos (~160 g) para obtener exactamente 660 g de fajitas; reservar en refrigeración las 2 piernas (~220 g) y destinar huacal, rabadilla, huesos y las 2 alas a la olla de fondo claro casero.",
                "Saltear los 660 g de tiras de pollo y el pimiento morrón en el wok con aceite de coco neutro y ajo; incorporar los 100 g de germinado de alacena, la salsa de soya y los 120 g de nuez de la India tostada.",
            ],
        ),
        side=_build_winter_coconut_apple_punch_34plus_course(),
    )

    # =========================================================================
    # DÍA 6: SÁBADO 21 NOV — 🇮🇹 ESCUELA 7: MARE NOSTRUM (Alta Trattoria Italiana & Islas Griegas)
    # Veg families: Desayuno (acelgas) | Comida (lechuga, champinon, calabacitas) | Cena (morron)
    # =========================================================================
    d6_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Copa Mare Nostrum de Rubíes de Granada de la Granja y Canela con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="mare_nostrum_pomegranate_nut_cup_s47",
            note="Arilos de granada de la granja con semillas y nueces mixtas, nuez de la India y nuez pecana ($0.00 MXN), sin lácteos ([R4.6]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada de la granja a la canela con nueces.",
            texture="Arilos crujientes con semillas.",
            ccp="Cero lácteos en la entrada frutal ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Semillas y nueces mixtas", 70, "g", CAT_FAT),
                _ing("Nuez de la India", 80, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Disponer los arilos de granada de la granja con canela molida en copas frías.",
                "Coronar con los 70 g de semillas y nueces mixtas, 80 g de nuez de la India y 60 g de nuez pecana.",
            ],
        ),
        main=_course(
            title="Uova in Purgatorio de la Trattoria (Huevos Cuajados al Sartén en Mantequilla, Jitomate Asado, Hojas de Acelga de la Granja, Orégano y Queso Parmesano)",
            technique="trattoria_chard_parmesan_eggs_skillet_s47",
            note="Escuela 7 (Mare Nostrum): 3 huevos por comensal cuajados al sartén en mantequilla con jitomate asado de alacena, acelgas de la granja, orégano y 40 g de queso parmesano de alacena.",
            thermo="Cocción suave en sartén a 140°C (sin horno).",
            flavor="Trattoria italiana con jitomate asado, mantequilla, acelgas y queso parmesano.",
            texture="Huevos tiernos sobre cama de acelgas y jitomate.",
            ccp="100% cubierto en alacena y granja.",
            archetype="heptagon_s47_huevo_purgatorio_parmesano",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Acelgas", 360, "g", CAT_VEG),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Queso parmesano", 40, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Ajo", 5, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear en sartén el jitomate picado, el ajo y las acelgas de la granja en los 60 g de mantequilla con orégano.",
                "Cascar los 18 huevos sobre la cama caliente en el sartén, tapar 4 minutos y espolvorear los 40 g de queso parmesano.",
            ],
        ),
        side=(
            _build_holiday_apple_punch_33plus_course()
            if 47 <= int(target_week) <= 52
            else _course(
                title="Agua Botánica Espumosa de Pulpa de Maracuyá, Hierbabuena y Limón Real (4°C) con 33Plus®",
                technique="sparkling_passionfruit_mint_botanical_water_33plus_s47",
                serving_temp_c="4°C",
                note="Preparado Funcional Matutino 7/7 (100% Inédito en Ventana de 4 Semanas [R10-DNA]): agua botánica espumosa de pulpa de maracuyá, hojas de hierbabuena y limón real de la granja batida en frío con 33Plus® a 4°C.",
                thermo="Emulsión en frío a 4°C (0% calor).",
                flavor="Acidez exótica de maracuyá con hierbabuena y limón real.",
                texture="Agua botánica ligera con espuma fina a 4°C.",
                ccp="Pulpa 100% pura y 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Pulpa de maracuyá sin azúcar", 180, "g", CAT_FRUIT),
                    _ing("Hierbabuena", 12, "g", CAT_VEG),
                    _ing("Limones", 45, "g", CAT_VEG),
                    _ing("Agua purificada", 900, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Licuar brevemente en frío los 180 g de pulpa de maracuyá sin azúcar con las hojas de hierbabuena, el jugo de limón real y los 900 ml de agua purificada helada.",
                    "Integrar los 30 g de 33Plus®, batir 5 segundos para espumar y servir a 4°C.",
                ],
            )
        ),
    )

    d6_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada de la Trattoria de Lechuga Romana, Nuez Pecana Tostada de la Granja, Limón Real, Orégano y Aceite de Oliva VEVO",
            technique="trattoria_pecan_oregano_salad_s47",
            note="Ensalada verde italiana con nuez pecana de Granja El Herami ($0.00 MXN), libre de mantequilla y lácteos ([R2]).",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga con nuez pecana tostada, orégano y limón real.",
            texture="Hojas crujientes con nuez pecana.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las hojas de lechuga troceadas con los 60 g de nuez pecana de la granja.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra al Limone de la Trattoria Doradas en Mantequilla con Champiñones, Alcaparras y Aguacate Hass",
            technique="trattoria_piccata_limone_tilapia_s47",
            note="Escuela 7 (Mare Nostrum): tercer y último servicio de fajitas de mojarra que agota exactamente los 2,720 g de alacena (900+900+920 g -> 0 g saldo, $0.00 MXN), los 720 g de mantequilla (60 g × 12 -> 0 g saldo) y los 44 g de alcaparras (24+20 g -> 0 g saldo), con champiñones y aguacate Hass ([R5]).",
            thermo="Dorado al sartén en mantequilla a 175°C.",
            flavor="Piccata italiana al limón real con mantequilla, alcaparras y champiñones.",
            texture="Filetes suaves de mojarra con champiñones dorados y aguacate.",
            ccp="Agota al 100% las Fajitas de mojarra (2,720 g), la Mantequilla (720 g) y las Alcaparras (44 g) en alacena.",
            archetype="heptagon_s47_mojarra_piccata_limone",
            ingredients=[
                _ing("Fajitas de mojarra", 920, "g", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Alcaparras", 20, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 5, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar los últimos 920 g de fajitas de mojarra y los champiñones laminados en los últimos 60 g de mantequilla con el ajo.",
                "Integrar los últimos 20 g de alcaparras y el jugo de limón real, y servir con abanico de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Medallones de Calabacita Asados a la Parrilla con Romero de la Granja, Limón Real y Aceite de Oliva VEVO",
            technique="grilled_rosemary_zucchini_medallions_s47",
            note="Séptima guarnición de Comida ([R4-SIDE] 7/7: calabacitas) libre de mantequilla y lácteos ([R2]).",
            thermo="Asado a la parrilla a 185°C por 5 minutos.",
            flavor="Calabacitas asadas al romero de la granja y limón real.",
            texture="Medallones tiernos con marcas de parrilla.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar las calabacitas en medallones y asar en parrilla caliente.",
                "Aliñar con aceite de oliva extra virgen, jugo de limón real, romero de la granja y sal de mar.",
            ],
        ),
    )

    d6_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Consomé Mediterráneo de Infusión de Romero de la Granja, Ajo Dorado, Orégano y Limón Real en Agua Purificada",
            technique="mediterranean_rosemary_garlic_water_broth_s47",
            note="Caldo mediterráneo nocturno elaborado en infusión con agua purificada de Granja El Herami, romero, orégano y los últimos 5 g de ajo de alacena (total semanal = 100 g -> 0 g saldo).",
            thermo="Infusión a 92°C por 8 minutos.",
            flavor="Romero de la granja, orégano, ajo dorado y limón real.",
            texture="Consomé limpio y aromático.",
            ccp="Agota al 100% los 100 g de Ajo en alacena (0 g saldo, $0.00 MXN).",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 5, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar los últimos 5 g de ajo con el romero de la granja y el orégano en el aceite de coco neutro.",
                "Verter los 960 ml de agua purificada con sal de mar, hervir 8 minutos y terminar con jugo de limón real.",
            ],
        ),
        main=_course(
            title="Cazuela Egea al Sartén de Lomos de Sardina, Pimientos Morrones Asados, Orégano, Queso de Cabra y Queso Parmesano",
            technique="aegean_sardine_goat_cheese_pepper_skillet_s47",
            note="Escuela 7 (Mare Nostrum): cazuela mediterránea al sartén (sin horno) con 660 g de lomos de sardina para 6 comensales (agotando los 260 g de alacena + 400 g de mercado = 110 g/comensal), los últimos 120 g de queso de cabra (total = 200 g) y los últimos 60 g de queso parmesano (total = 100 g) de alacena.",
            thermo="Salteado en sartén de hierro a 170°C.",
            flavor="Sabor de las Islas Griegas con lomos de sardina, pimiento morrón asado, orégano, queso de cabra y parmesano.",
            texture="Lomos jugosos con pimientos tiernos y medallones cremosos de queso de cabra.",
            ccp="Descuenta al 100% las Sardinas de alacena (260 g -> 0 g saldo) y agota Queso de cabra (200 g) y Queso parmesano (100 g).",
            archetype="heptagon_s47_sardina_egea_cabra_sarten",
            ingredients=[
                _ing("Sardinas", 660, "g", CAT_PROT),
                _ing("Queso de cabra", 120, "g", CAT_DAIRY),
                _ing("Queso parmesano", 60, "g", CAT_DAIRY),
                _ing("Morrón", 3, "piezas", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar y cortar en tiras los pimientos morrones y saltearlos en sartén con aceite de coco neutro, orégano y los 660 g de lomos de sardina.",
                "Coronar en el sartén caliente con los últimos 120 g de queso de cabra, los 60 g de queso parmesano y jugo de limón real.",
            ],
        ),
        side=_course(
            title="Vaso Cheesecake Deconstruido al Limón Real sobre Crumble Tostado de Coco y Nuez Pecana (6°C) con 34Plus®",
            technique="deconstructed_lemon_cheesecake_coconut_pecan_crumble_34plus_s47",
            serving_temp_c="6°C",
            note="Preparado Funcional Nocturno 7/7 (Día 7 — 21 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): vaso cheesecake nocturno deconstruido en frío que agota exactamente los últimos 240 g de queso Philadelphia (120+240 g = 360 g -> 0 g saldo) y los últimos 240 g de yogur griego (total semanal = 2,000 g -> 0 g saldo) sobre crumble tostado de coco rallado sin azúcar y nuez pecana de la granja con 34Plus®.",
            thermo="Crumble tostado en seco y crema batida en frío a 6°C.",
            flavor="Cheesecake cítrico al limón real y vainilla sobre base tostada de coco y nuez pecana.",
            texture="Contraste de crema sedosa de cheesecake con crumble crujiente a 6°C.",
            ccp="Agota al 100% el Queso Philadelphia (360 g) y el Yogur griego (2,000 g) en alacena (0 g saldo, $0.00 MXN).",
            ingredients=[
                _ing("Queso Philadelphia", 240, "g", CAT_DAIRY),
                _ing("Yogur griego", 240, "g", CAT_DAIRY),
                _ing("Coco rallado sin azúcar", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Tostar ligeramente en sartén seco los 60 g de coco rallado sin azúcar con los 60 g de nuez pecana de la granja picada para formar la base de crumble en el fondo de 6 vasos.",
                "Batir en frío los últimos 240 g de queso Philadelphia con los últimos 240 g de yogur griego, el jugo y ralladura de limón real, el extracto de vainilla y los 30 g de 34Plus®; montar sobre el crumble y refrigerar a 6°C.",
            ],
        ),
    )

    base_meals_by_school = [
        [d0_b, d0_l, d0_d],  # Escuela 1: Nizú
        [d1_b, d1_l, d1_d],  # Escuela 2: IHOP
        [d2_b, d2_l, d2_d],  # Escuela 3: El Teapaneco
        [d3_b, d3_l, d3_d],  # Escuela 4: Asador Castellano
        [d4_b, d4_l, d4_d],  # Escuela 5: Alda Bistró
        [d5_b, d5_l, d5_d],  # Escuela 6: Pacífico & Oriente
        [d6_b, d6_l, d6_d],  # Escuela 7: Mare Nostrum
    ]

    school_keys = list(SEVEN_CULINARY_SCHOOLS.keys())
    for idx, d_meta in enumerate(day_entries):
        d_obj = copy.deepcopy(d_meta)
        s_key = school_keys[idx % 7]
        d_obj["culinary_school_id"] = s_key
        d_obj["culinary_school_name"] = SEVEN_CULINARY_SCHOOLS[s_key]["name"]
        d_obj["meals"] = copy.deepcopy(base_meals_by_school[idx])
        days_out.append(d_obj)

    return days_out


def _build_heptagon_cycle_b_days(day_entries: List[Dict[str, Any]], target_week: int = 46) -> List[Dict[str, Any]]:
    """
    Construye los 7 días del Heptágono Culinario T.I.L.O.® (Rotación B: Semanas 46, 50, 54, 58...),
    asignando 1 Escuela Culinaria por día de la semana (Escuelas 1 a 7), con:
      - 14 preparaciones funcionales cetogénicas distintas:
          * 7 matutinas (Desayuno · Tiempo 3) exclusivamente con 33Plus® (30 g / 6p).
          * 7 nocturnas (Cena · Tiempo 3) exclusivamente con 34Plus® (30 g / 6p, 0% teína).
      - Cero mención a Super Malla Biológica Tropical.
      - 126 huevos exactos (18 por desayuno, 0 en comidas y cenas).
      - 7 vegetales distintos en las 7 guarniciones de Comida ([R4-SIDE] 7/7).
      - Cero repetición de títulos, arquetipos, ADN estructural 4D ni Jaccard >= 0.60 contra S42-S45.
      - Frontera Sábado(W-1) -> Domingo(W) validada ([R9]).
    """
    days_out: List[Dict[str, Any]] = []

    # =========================================================================
    # DÍA 0: DOMINGO 08 NOV — 🇲🇽 ESCUELA 1: ANTOJO Y DESAYUNO MEXICANO DE AUTOR (Inspiración Nizú)
    # Veg families: Desayuno (nopales) | Comida (pepino, calabacitas, coliflor) | Cena (champinon)
    # =========================================================================
    d0_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Copa de Rubíes de Granada de la Granja a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="ruby_pomegranate_vanilla_cup_s46",
            note="Arilos de granada de la granja sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Dulzor ácido de granada de la granja con vainilla y nueces.",
            texture="Arilos jugosos con crocancia de nuez pecana y semillas.",
            ccp="Cero lácteos en la entrada frutal ([R4.6]) y fruta distinta a la zarzamora de la gelatina ([R4]).",
            ingredients=[
                _ing("Granadas", 150, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Desgranar las granadas de la granja en copas frías y perfumar con extracto de vainilla.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Huevos Divorciados de Autor sobre Pencas de Nopal Asado al Comal (Mitad en Salsa Roja Tatemada de Jitomate y Achiote, Mitad en Salsa Verde de Tomate y Cilantro) con Queso Doble Crema",
            technique="divorced_eggs_nopal_skillet_s46",
            note="Escuela 1 (Inspiración Nizú): 3 huevos estrellados por comensal sobre pencas de nopal de la granja asadas al comal, bañados mitad en salsa roja de jitomate y achiote (0% picante [R1]) y mitad en salsa verde de tomate y cilantro con queso doble crema.",
            thermo="Asado de nopales al comal a 190°C, fritura en aceite de coco a 145°C y salsas a 78°C.",
            flavor="Doble salsa mexicana tradicional sin capsaicina irritante con queso doble crema desmoronado.",
            texture="Pencas tiernas de nopal, claras doradas y yemas líquidas.",
            ccp="Salsas 100% libres de picantes irritantes ([R1]).",
            archetype="heptagon_s46_huevo_divorciados_nopal",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Nopales", 480, "g", CAT_VEG),
                _ing("Jitomate", 2, "piezas", CAT_VEG),
                _ing("Tomate", 200, "g", CAT_VEG),
                _ing("Queso doble crema", 150, "g", CAT_DAIRY),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Achiote", 12, "g", CAT_SPICE),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar las pencas de nopal de la granja al comal y preparar por separado la salsa roja de jitomate tatemado, ajo y achiote, y la salsa verde de tomate y cilantro.",
                "Estrellar los 18 huevos en aceite de coco neutro, disponer sobre los nopales, bañar con ambas salsas y espolvorear queso doble crema.",
            ],
        ),
        side=_course(
            title="Gelatina Artesanal de Zarzamora Viva y Menta Fresca (4°C) con 33Plus®",
            technique="live_blackberry_mint_collagen_gel_s46",
            serving_temp_c="4°C",
            note="Preparado Funcional Matutino 1/7 (Día 1 — 08 Nov): gelatina viva de zarzamora licuada en frío con limón de la granja, hojas de menta fresca, grenetina y 33Plus® integrada a ≤40°C para proteger antocianinas y vitamina C.",
            thermo="Hidratación de grenetina a 60°C, unión con puré frío a ≤40°C y cuajado a 4°C.",
            flavor="Zarzamora viva al limón real con notas refrescantes de menta.",
            texture="Gel firme a 4°C coronado con zarzamoras enteras y hojas de menta.",
            ccp="Unir la grenetina disuelta con el puré frío de zarzamora para bajar a ≤40°C antes de disolver 33Plus®.",
            ingredients=[
                _ing("Zarzamora", 170, "g", CAT_FRUIT),
                _ing("Grenetina", 16, "g", CAT_SUPP),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Menta", 10, "g", CAT_SPICE),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar 120 g de zarzamora en frío con agua purificada y jugo de limón de la granja (reservar 50 g de zarzamoras enteras con hojas de menta fresca para decorar).",
                "Hidratar y disolver la grenetina a 60°C, unir con el puré frío para bajar la temperatura a ≤40°C, disolver 33Plus® (30 g) y cuajar en copas a 4°C.",
            ],
        ),
    )

    d0_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.8,
        starter=_course(
            title="Tiradito Verde Costero de Pepino Laminado, Alcaparras, Cilantro de la Granja, Limón Real y Aceite de Oliva",
            technique="coastal_green_cucumber_tiradito_s46",
            note="Entrada ligera de la Escuela 1 sin lácteos ([R2]) con láminas de pepino y alcaparras en emulsión verde de cilantro y limón de la granja.",
            thermo="Emulsión en frío a 8°C.",
            flavor="Acidez cítrica de limón real, alcaparras y cilantro sobre pepino crujiente.",
            texture="Medias lunas crujientes de pepino.",
            ccp="Cero picantes irritantes ([R1]) y cero lácteos ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Alcaparras", 30, "g", CAT_SPICE),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Licuar el jugo de limón de la granja con el cilantro, aceite de oliva extra virgen y sal de mar.",
                "Bañar las láminas de pepino frío y coronar con las alcaparras al momento de servir.",
            ],
        ),
        main=_course(
            title="Enchiladas Suizas Cetogénicas de Pechuga de Pavo en Láminas de Calabacita Bañadas en Salsa Cremosa de Tomate, Cilantro, Queso Philadelphia y Costra Gratinada de Queso Manchego",
            technique="keto_swiss_turkey_enchiladas_s46",
            note="Escuela 1 (Inspiración Nizú): rollos de pechuga de pavo y calabacita bañados en salsa suiza de tomate verde, cilantro y queso Philadelphia, gratinados al horno con queso manchego.",
            thermo="Horneado y gratinado a 185°C por 8 minutos.",
            flavor="Salsa suiza cremosa de tomate y queso Philadelphia con gratinado dorado de manchego.",
            texture="Rollos suaves de pavo bajo costra fundente.",
            ccp="Centro térmico ≥74°C y 0 huevos en comida ([R12]).",
            archetype="heptagon_s46_pavo_enchiladas_suizas",
            ingredients=[
                _ing("Pechuga de pavo", 700, "g", CAT_PROT),
                _ing("Calabacitas", 280, "g", CAT_VEG),
                _ing("Tomate", 220, "g", CAT_VEG),
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar las láminas de pechuga de pavo y calabacita en aceite de coco neutro y formar rollos.",
                "Licuar el tomate cocido con cebolla, ajo, cilantro y queso Philadelphia; bañar los rollos, cubrir con queso manchego y gratinar al horno.",
            ],
        ),
        side=_course(
            title="Floretes de Coliflor Rostizados al Comal con Limón Real, Orégano y Aceite de Coco Neutro",
            technique="charred_comal_cauliflower_s46",
            note="Primera guarnición de Comida ([R4-SIDE] 1/7: coliflor) libre de lácteos ([R2]).",
            thermo="Rostizado al comal a 185°C por 8 minutos.",
            flavor="Coliflor tostada con orégano y limón de la granja.",
            texture="Floretes al dente con bordes dorados.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Coliflor", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar la coliflor en floretes medianos y rostizar en comal caliente con aceite de coco neutro.",
                "Terminar con jugo de limón real, orégano y sal de mar.",
            ],
        ),
    )

    d0_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Caldo Tlalpeño Claro de Fondo de Pollo con Cilantro de la Granja, Ajo Tatemado y Limón Real",
            technique="clear_tlalpeno_broth_s46",
            note="Caldo reconfortante nocturno sin lácteos ([R2]) con fondo claro de pollo, ajo tatemado y cilantro de la granja.",
            thermo="Infusión a 90°C por 6 minutos.",
            flavor="Fondo de ave limpio con notas herbales de cilantro y limón real.",
            texture="Caldo diáfano y sedoso.",
            ccp="Servir a 72°C.",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Hervir el fondo claro de pollo con el ajo tatemado y sal de mar.",
                "Servir caliente con cilantro de la granja picado, jugo de limón real y aceite de oliva.",
            ],
        ),
        main=_course(
            title="Cazuelitas de Champiñones al Ajillo con Pollo Deshebrado, Aguacate Hass y Costra de Queso Cottage y Queso Doble Crema",
            technique="mushroom_garlic_skillet_cottage_s46",
            note="Escuela 1 (Inspiración Nizú): champiñones salteados al ajillo con hebras de pollo, pasta tersa de queso cottage, queso doble crema y abanico de aguacate Hass ([R5]).",
            thermo="Salteado en cazuela a 175°C y gratinado suave a 180°C.",
            flavor="Champiñones al ajillo con cremosidad de cottage procesado, doble crema y aguacate Hass.",
            texture="Hongos carnosos y jugosos con cubierta láctea.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s46_champinon_cazuela_ajillo",
            ingredients=[
                _ing("Champiñón", 450, "g", CAT_VEG),
                _ing("Pollo entero", 1, "piezas", CAT_PROT),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso doble crema", 120, "g", CAT_DAIRY),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Ajo", 12, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Escurrir el queso cottage 2 minutos y licuar 15 segundos hasta obtener una pasta tersa.",
                "Saltear los champiñones con ajo laminado y hebras cocidas de pollo en aceite de coco neutro; cubrir con la pasta de cottage y queso doble crema, y coronar con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Leche Dorada Nocturna (Golden Milk Keto) de Cúrcuma, Leche de Coco, Canela y Pimienta Negra (55°C) con 34Plus®",
            technique="keto_golden_milk_34plus_s46",
            serving_temp_c="55°C",
            note="Preparado Funcional Nocturno 1/7 (Día 1 — 08 Nov, 0% Teína): emulsión antiinflamatoria nocturna de cúrcuma, leche de coco, canela y pizca de pimienta negra (piperina para biodisponibilidad de curcumina) templada a 55°C con 34Plus®.",
            thermo="Cocción de especias a 85°C por 4 minutos y templado a 55°C.",
            flavor="Cúrcuma dorada y canela en leche de coco cremosa.",
            texture="Emulsión tibia, sedosa y espumosa.",
            ccp="Templar con la leche de coco a 55°C antes de integrar 34Plus® (30 g).",
            ingredients=[
                _ing("Cúrcuma", 12, "g", CAT_SPICE),
                _ing("Leche de coco", 480, "ml", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Pimienta negra", 1, "g", CAT_SPICE),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Calentar el agua purificada con la cúrcuma, la canela molida y la pizca de pimienta negra a 85°C durante 4 minutos.",
                "Integrar la leche de coco para templar a 55°C, agregar 34Plus® (30 g) y batir hasta obtener una emulsión dorada.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 1: LUNES 09 NOV — 🇺🇸 ESCUELA 2: BRUNCH & GRILL AMERICANO CLÁSICO (Inspiración IHOP)
    # Veg families: Desayuno (morron) | Comida (lechuga, champinon, calabacitas) | Cena (espinacas, brocoli)
    # =========================================================================
    d1_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.3,
        starter=_course(
            title="Carpaccio de Fresas al Limón Real con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="citrus_strawberry_carpaccio_s46",
            note="Fresas laminadas sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana de la granja.",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresas al limón real con nueces tostadas.",
            texture="Láminas de fresa con crocancia de semillas.",
            ccp="Cero lácteos en la entrada frutal ([R4.6]).",
            ingredients=[
                _ing("Fresas", 300, "g", CAT_FRUIT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Laminar las fresas y aliñar con gotas de limón real.",
                "Distribuir las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Southwest Scramble Americano de Huevos Cremosísimos al Sartén con Pimiento Morrón Asado, Cebolla, Aguacate Hass y Queso Manchego Fundido",
            technique="american_southwest_egg_scramble_s46",
            note="Escuela 2 (Inspiración IHOP): 3 huevos por comensal cocinados a baja temperatura en mantequilla con pimiento morrón asado, cebolla, queso manchego fundido y cubos de aguacate Hass ([R5]).",
            thermo="Cocción suave en sartén a 135°C para cuajada cremosa.",
            flavor="Brunch americano clásico con mantequilla, morrón dulce, manchego y aguacate Hass.",
            texture="Huevos tiernos y aterciopelados.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s46_huevo_southwest_scramble",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 54, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear el pimiento morrón y la cebolla en mantequilla hasta suavizar.",
                "Incorporar los 18 huevos batidos con sal de mar y pimienta negra, fundir el queso manchego y coronar fuera del fuego con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Chai Latte Espumoso Bulletproof de Canela, Leche de Almendra y Aceite de Coco (55°C) con 33Plus®",
            technique="bulletproof_chai_latte_33plus_s46",
            serving_temp_c="55°C",
            note="Preparado Funcional Matutino 2/7 (Día 2 — 09 Nov): infusión especiada de té chai con canela molida templada con leche de almendra sin azúcar a 55°C y emulsionada con aceite de coco neutro y 33Plus®.",
            thermo="Infusión a 85°C por 5 minutos y emulsión a 55°C.",
            flavor="Especias orientales de té chai y canela en espuma sedosa de almendra y coco.",
            texture="Latte espumoso tipo barista.",
            ccp="Templar a 55°C con la leche de almendra antes de emulsionar con 33Plus® (30 g).",
            ingredients=[
                _ing("Té chai", 12, "g", CAT_SPICE),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Leche de almendra", 300, "ml", CAT_DAIRY),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar el té chai y la canela molida en el agua purificada a 85°C durante 5 minutos y colar.",
                "Templar con la leche de almendra sin azúcar a 55°C, agregar el aceite de coco neutro y 33Plus® (30 g), y emulsionar 15 segundos hasta espumar.",
            ],
        ),
    )

    d1_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Steakhouse de Lechuga Orejona Crujiente, Alcaparras, Limón Real y Vinagreta de Mostaza al Aceite de Oliva",
            technique="steakhouse_mustard_romaine_salad_s46",
            note="Ensalada verde obligatoria para corte denso de carne molida ([R2]), libre de lácteos y mantequilla.",
            thermo="Servicio en frío a 8°C.",
            flavor="Acidez brillante de mostaza, alcaparras y limón de la granja.",
            texture="Hojas crujientes de lechuga.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Alcaparras", 36, "g", CAT_SPICE),
                _ing("Mostaza", 18, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga desinfectada y disponer con las alcaparras.",
                "Emulsionar la mostaza con jugo de limón real, aceite de oliva y sal de mar, y aliñar.",
            ],
        ),
        main=_course(
            title="Garlic Butter Steakhouse Burger de Carne Molida de Res a la Parrilla con Champiñones Salteados, Cebolla Dorada, Ajo Asado y Queso Doble Crema Fundido",
            technique="garlic_steakhouse_burger_skillet_s46",
            note="Escuela 2 (Inspiración IHOP): medallones gruesos de carne molida de res sellados a la plancha con ajo asado, champiñones salteados, cebolla dorada y queso doble crema fundido (sin pan, sobre cama de champiñones).",
            thermo="Sellado a 195°C hasta 71°C internos.",
            flavor="Jugosidad de res al ajo tostado con champiñones y queso doble crema.",
            texture="Medallón firme al exterior y jugoso al centro.",
            ccp="Cocción interna ≥71°C.",
            archetype="heptagon_s46_res_garlic_burger",
            ingredients=[
                _ing("Carne molida", 660, "g", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Queso doble crema", 150, "g", CAT_DAIRY),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 12, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Formar 6 medallones de carne molida sazonados con sal con ajo y pimienta negra, y asar a la plancha en aceite de coco neutro.",
                "Saltear los champiñones con la cebolla y el ajo picado, cubrir los medallones y gratinar con queso doble crema.",
            ],
        ),
        side=_course(
            title="Bastones de Calabacita Asados a la Parrilla con Hierbas Finas, Limón Real y Aceite de Coco Neutro",
            technique="grilled_herb_zucchini_spears_s46",
            note="Segunda guarnición de Comida ([R4-SIDE] 2/7: calabacitas) libre de mantequilla y lácteos ([R2]).",
            thermo="Asado en parrilla a 185°C por 5 minutos.",
            flavor="Calabacita asada con hierbas finas y limón real.",
            texture="Bastones tiernos con marcas de parrilla.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Hierbas finas", 6, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar las calabacitas en bastones longitudinales y asar en parrilla con aceite de coco neutro.",
                "Sazonar con hierbas finas, jugo de limón real y sal de mar.",
            ],
        ),
    )

    d1_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Consomé Americano de Fondo Claro de Pollo con Hojas Tiernas de Espinaca, Tomillo y Limón Real",
            technique="american_spinach_thyme_broth_s46",
            note="Consomé digestivo nocturno sin lácteos ([R2]) con hojas de espinaca y tomillo.",
            thermo="Infusión a 90°C por 4 minutos.",
            flavor="Fondo de ave al tomillo con espinaca tierna.",
            texture="Caldo ligero y reconfortante.",
            ccp="Servir a 72°C.",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Espinacas", 240, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Calentar el fondo claro de pollo con el tomillo y la sal de mar.",
                "Incorporar las hojas de espinaca por 1 minuto y servir con limón real y aceite de oliva.",
            ],
        ),
        main=_course(
            title="Fajitas de Pechuga de Pollo al Grill en Salsa Alfredo Ligera de Queso Cottage Procesado, Queso Manchego y Ajo con Floretes de Brócoli al Vapor",
            technique="grilled_chicken_broccoli_alfredo_s46",
            note="Escuela 2 (Inspiración IHOP): fajitas de pechuga de pollo asadas al grill sobre floretes de brócoli al vapor, bañadas en salsa Alfredo al ajo elaborada con pasta tersa de queso cottage y queso manchego fundido.",
            thermo="Sellado de ave a 180°C y emulsión Alfredo a 75°C.",
            flavor="Salsa Alfredo al ajo tostado y queso manchego sobre pollo al grill y brócoli.",
            texture="Tiras jugosas de pechuga y floretes de brócoli al dente.",
            ccp="No hervir la salsa de queso cottage procesado.",
            archetype="heptagon_s46_pollo_alfredo_brocoli",
            ingredients=[
                _ing("Pechuga de pollo", 660, "g", CAT_PROT),
                _ing("Brócoli", 420, "g", CAT_VEG),
                _ing("Queso cottage", 300, "g", CAT_DAIRY),
                _ing("Queso manchego", 50, "g", CAT_DAIRY),
                _ing("Mantequilla", 36, "g", CAT_FAT),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Escurrir 2 minutos y procesar 15 segundos hasta lograr una crema lisa.",
                "Asar las fajitas de pechuga de pollo en mantequilla con el ajo picado, sal con ajo y pimienta negra; mezclar con la crema de cottage y queso manchego rallado, y servir sobre floretes de brócoli al vapor.",
            ],
        ),
        side=_course(
            title="Panna Cotta Sedante de Yogur Griego, Leche de Coco, Vainilla e Infusión de Manzanilla (4°C) con 34Plus®",
            technique="chamomile_yogurt_panna_cotta_34plus_s46",
            serving_temp_c="4°C",
            note="Preparado Funcional Nocturno 2/7 (Día 2 — 09 Nov, 0% Teína): postre de cuchara nocturno de yogur griego y leche de coco infusionado con manzanilla y vainilla, gelificado con grenetina y enriquecido a ≤38°C con 34Plus®.",
            thermo="Infusión de manzanilla a 85°C, disolución de grenetina, templado a ≤38°C y cuajado a 4°C.",
            flavor="Cremosidad láctea de vainilla y coco con fondo floral de manzanilla.",
            texture="Panna cotta sedosa y firme a 4°C.",
            ccp="Integrar 34Plus® (30 g) cuando la mezcla baje a ≤38°C antes de refrigerar.",
            ingredients=[
                _ing("Yogur griego", 480, "g", CAT_DAIRY),
                _ing("Leche de coco", 240, "ml", CAT_FAT),
                _ing("Grenetina", 16, "g", CAT_SUPP),
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 240, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar la manzanilla en los 240 ml de agua purificada caliente, colar y disolver ahí la grenetina previamente hidratada.",
                "Integrar la leche de coco, el yogur griego y el extracto de vainilla para bajar la mezcla a ≤38°C; incorporar 34Plus® (30 g), verter en ramekines y refrigerar a 4°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 2: MARTES 10 NOV — 🌴 ESCUELA 3: ALTA COCINA DEL SURESTE YUCATECO-TABASQUEÑO (Inspiración El Teapaneco)
    # Veg families: Desayuno (acelgas) | Comida (pepino, champinon, ejotes) | Cena (nopales, morron)
    # =========================================================================
    d2_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.4,
        starter=_course(
            title="Macerado de Frambuesas y Fresas al Limón Real con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="citrus_raspberry_maceration_s46",
            note="Frambuesas y fresas sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana (distinta a la granada del Parfait en Tiempo 3 [R4]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Frambuesas y fresas al limón real con semillas y nueces.",
            texture="Bayas enteras y cuartos de fresa con crocancia de nuez pecana.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Frambuesas", 90, "g", CAT_FRUIT),
                _ing("Fresas", 210, "g", CAT_FRUIT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Colocar las frambuesas y las fresas en copas frías y rociar con jugo de limón real.",
                "Añadir las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Tortilla Embarazada Tabasqueña (Omelette Grueso de Huevos en Costra de Queso Manchego Relleno de Hojas de Acelga de la Granja, Cebolla, Achiote y Queso Doble Crema)",
            technique="tabasco_stuffed_cheese_omelette_s46",
            note="Escuela 3 (Inspiración El Teapaneco): omelette tabasqueño de 3 huevos por comensal envuelto en costra dorada de queso manchego y relleno de acelgas de la granja salteadas con cebolla, achiote y queso doble crema.",
            thermo="Costra de manchego a 175°C y cocción del omelette a 145°C.",
            flavor="Sabor del sureste con achiote suave, acelgas de la granja y doble queso.",
            texture="Costra crujiente exterior e interior jugoso.",
            ccp="Achiote 100% libre de capsaicina ([R1]).",
            archetype="heptagon_s46_huevo_tortilla_embarazada",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Acelgas", 360, "g", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Queso doble crema", 150, "g", CAT_DAIRY),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Achiote", 12, "g", CAT_SPICE),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear las acelgas de la granja con la cebolla picada y el achiote en aceite de coco neutro.",
                "Dorar el queso manchego en el comal, verter los 18 huevos batidos, rellenar con las acelgas y el queso doble crema, y doblar.",
            ],
        ),
        side=_course(
            title="Parfait Cremoso de Yogur Griego al Limón Real, Vainilla, Nuez Pecana y Rubíes de Granada de la Granja (6°C) con 33Plus®",
            technique="greek_yogurt_pomegranate_parfait_33plus_s46",
            serving_temp_c="6°C",
            note="Preparado Funcional Matutino 3/7 (Día 3 — 10 Nov): matriz probiótica en frío (6°C) de yogur griego batido con jugo de limón real, extracto de vainilla y 33Plus®, coronada con arilos de granada y nuez pecana de la granja (100% retención enzimática sin calor).",
            thermo="Emulsión en frío a 6°C (0% impacto térmico).",
            flavor="Yogur griego cítrico a la vainilla con rubíes de granada y nuez pecana.",
            texture="Crema espesa con arilos crujientes de granada.",
            ccp="Batir 33Plus® (30 g) directamente en el yogur frío a 6°C.",
            ingredients=[
                _ing("Yogur griego", 480, "g", CAT_DAIRY),
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Limones", 45, "g", CAT_VEG),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Batir en frío el yogur griego con el jugo de limón real, el extracto de vainilla y los 30 g de 33Plus® hasta obtener una crema homogénea.",
                "Servir en copas y coronar con los rubíes de granada de la granja y la nuez pecana troceada.",
            ],
        ),
    )

    d2_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada del Sureste de Pepino en Cubos, Semillas Mixtas, Cilantro de la Granja, Limón Real y Aceite de Oliva VEVO",
            technique="southeast_cucumber_cilantro_salad_s46",
            note="Entrada ligera sin lácteos ([R2]) con semillas y nueces mixtas para acompañar la Sabanita de Flat Steak.",
            thermo="Servicio en frío a 8°C.",
            flavor="Pepino al limón real con semillas tostadas y cilantro de la granja.",
            texture="Cubos crujientes de pepino.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Semillas y nueces mixtas", 60, "g", CAT_FAT),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar el pepino en dados y mezclar con el cilantro de la granja picado y las semillas y nueces mixtas.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Sabanita de Flat Steak Asada al Grill sobre Pipián Verde del Sureste de Semillas y Nueces Mixtas, Tomate, Cilantro de la Granja y Champiñones Salteados",
            technique="flat_steak_southeast_green_pipian_s46",
            note="Escuela 3 (Inspiración El Teapaneco): sabanitas de flat steak asadas al grill sobre espejo de pipián verde cetogénico elaborado con semillas y nueces mixtas tostadas, tomate, cilantro de la granja y champiñones.",
            thermo="Sellado del flat steak a 195°C (65°C al centro) y pipián verde a 82°C.",
            flavor="Fusión del sureste con pipián verde de semillas, cilantro de la granja y res asada.",
            texture="Láminas jugosas de res sobre salsa aterciopelada de semillas.",
            ccp="Cocción rápida de las sabanitas para mantener su jugosidad.",
            archetype="heptagon_s46_res_sabanita_pipian",
            ingredients=[
                _ing("Flat steak", 660, "g", CAT_PROT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Tomate", 200, "g", CAT_VEG),
                _ing("Champiñón", 280, "g", CAT_VEG),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Tostar las semillas y nueces mixtas y licuar con el tomate cocido, cebolla, ajo y cilantro de la granja hasta formar el pipián verde.",
                "Sellar las sabanitas de flat steak y los champiñones en aceite de coco neutro y servir sobre el espejo de pipián caliente.",
            ],
        ),
        side=_course(
            title="Ejotes Tiernos Salteados al Ajo Tostado, Limón Real y Aceite de Oliva VEVO",
            technique="garlic_citrus_green_beans_s46",
            note="Tercera guarnición de Comida ([R4-SIDE] 3/7: ejotes) libre de lácteos ([R2]).",
            thermo="Vapor corto de 4 minutos y salteado a 165°C.",
            flavor="Ejotes al ajo tostado con limón de la granja.",
            texture="Vainas tiernas y crujientes.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Ejotes", 300, "g", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Blanquear los ejotes al vapor durante 4 minutos.",
                "Saltear con ajo fileteado, aceite de oliva extra virgen, jugo de limón real y sal de mar.",
            ],
        ),
    )

    d2_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Sopa de Lima Yucateca de Fondo Claro de Pollo con Juliana de Pimiento Morrón, Orégano y Cilantro de la Granja",
            technique="yucatecan_lime_broth_starter_s46",
            note="Clásica Sopa de Lima del sureste en versión ligera sin totopos de maíz y sin lácteos ([R2]).",
            thermo="Infusión aromática a 90°C.",
            flavor="Perfume cítrico yucateco con orégano, morrón y cilantro.",
            texture="Caldo cristalino con juliana fina de morrón.",
            ccp="Servir a 72°C.",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Morrón", 1, "piezas", CAT_VEG),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Infusionar el fondo claro de pollo con la juliana de pimiento morrón, orégano y sal de mar por 6 minutos.",
                "Terminar con jugo de limón de la granja, cilantro de la granja picado y aceite de oliva.",
            ],
        ),
        main=_course(
            title="Fajitas de Pechuga de Pavo al Pibil Suave (Achiote, Limón Real, Orégano y Ajo) sobre Pencas de Nopal Asado y Abanico de Aguacate Hass",
            technique="pibil_turkey_nopal_platter_s46",
            note="Escuela 3 (Inspiración El Teapaneco): fajitas de pechuga de pavo marinadas en recado rojo de achiote, jugo de limón real, ajo y orégano, asadas a la plancha sobre pencas de nopal de la granja con aguacate Hass ([R5]).",
            thermo="Plancha a 180°C hasta 74°C internos.",
            flavor="Adobo pibil tradicional del sureste 0% irritante con nopal asado y aguacate.",
            texture="Tiras tiernas de pavo sobre nopal jugoso.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s46_pavo_pibil_nopal",
            ingredients=[
                _ing("Pechuga de pavo", 660, "g", CAT_PROT),
                _ing("Nopales", 420, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Achiote", 18, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Marinar las fajitas de pechuga de pavo con el achiote disuelto en jugo de limón real, ajo picado, orégano y sal de mar.",
                "Asar a la plancha en aceite de coco neutro junto con las pencas de nopal de la granja y servir con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Crema Aterciopelada Tibia de Cacao 100% Puro, Nuez de la India y Canela (52°C) con 34Plus®",
            technique="warm_cashew_cacao_velvet_34plus_s46",
            serving_temp_c="52°C",
            note="Preparado Funcional Nocturno 3/7 (Día 3 — 10 Nov, 0% Teína): bebida espesa estilo chocolate de mesa cetogénico sin lácteos ni azúcar, emulsionando nuez de la India hidratada con cacao 100% puro rico en magnesio, canela, vainilla y 34Plus® a 52°C.",
            thermo="Emulsión en licuadora de alta velocidad a 52°C.",
            flavor="Chocolate profundo 100% cacao con canela, vainilla y crema de nuez de la India.",
            texture="Crema tibia aterciopelada.",
            ccp="Licuar a 52°C con 34Plus® (30 g) sin superar los 60°C.",
            ingredients=[
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Cacao 100% puro en polvo", 24, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar la nuez de la India previamente hidratada con el agua purificada tibia (52°C), el cacao 100% puro en polvo, la canela molida y el extracto de vainilla.",
                "Agregar 34Plus® (30 g) y emulsionar 20 segundos hasta obtener una crema aterciopelada estilo chocolate de mesa keto.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 3: MIÉRCOLES 11 NOV — 🇪🇸 ESCUELA 4: ASADOR CASTELLANO Y TAPAS ESPAÑOLAS
    # Veg families: Desayuno (champinon) | Comida (lechuga, morron, brocoli) | Cena (calabacitas, espinacas)
    # =========================================================================
    d3_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Espejo de Fresas al Limón Real con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="spanish_strawberry_citrus_mirror_s46",
            note="Fresas sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresa al limón real con nuez pecana de la granja.",
            texture="Láminas firmes de fresa con nueces.",
            ccp="Cero lácteos en la entrada frutal ([R4.6]).",
            ingredients=[
                _ing("Fresas", 300, "g", CAT_FRUIT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Servir las fresas laminadas en platos fríos con gotas de limón real.",
                "Acompañar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Huevos Rotos del Mesón Castellano Estrellados sobre Cama de Champiñones Laminados, Cebolla Confitada, Ajo Dorado y Lascas de Queso Manchego",
            technique="castilian_broken_eggs_mushrooms_s46",
            note="Escuela 4 (Asador Castellano): 3 huevos estrellados por comensal rotos al momento sobre cama de champiñones laminados, cebolla confitada, ajo dorado y lascas de queso manchego.",
            thermo="Confitado de cebolla y ajo a 130°C y huevos a la plancha a 145°C.",
            flavor="Tradición de mesón castellano con ajo dorado, champiñones y queso manchego.",
            texture="Yemas líquidas que envuelven las láminas de champiñón y cebolla.",
            ccp="Romper las yemas justo al emplatar sobre los champiñones calientes.",
            archetype="heptagon_s46_huevo_rotos_castellanos",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Champiñón", 320, "g", CAT_VEG),
                _ing("Cebolla", 2, "piezas", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Confitar la cebolla fileteada y el ajo con los champiñones en aceite de coco neutro.",
                "Estrellar los 18 huevos, disponer sobre la cama de champiñones y cebolla, cubrir con lascas de queso manchego y romper las yemas al servir.",
            ],
        ),
        side=_course(
            title="Pudding Cetogénico de Semillas de Chía, Vainilla y Cacao Nibs en Leche de Coco (4°C) con 33Plus®",
            technique="keto_chia_cacao_pudding_33plus_s46",
            serving_temp_c="4°C",
            note="Preparado Funcional Matutino 4/7 (Día 4 — 11 Nov): gel mucilaginoso en frío (4°C) de semillas de chía orgánicas hidratadas en leche de coco con vainilla, canela y 33Plus®, coronado con cacao nibs (liberación sostenida de energía y saciedad).",
            thermo="Hidratación en frío a 4°C por mínimo 2 horas.",
            flavor="Coco, vainilla y canela con notas tostadas de cacao nibs.",
            texture="Pudding espeso de chía con crocancia de cacao nibs.",
            ccp="Disolver 33Plus® (30 g) en frío en la leche de coco antes de hidratar la chía.",
            ingredients=[
                _ing("Semillas de chía orgánicas", 72, "g", CAT_FAT),
                _ing("Leche de coco", 600, "ml", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Cacao nibs", 30, "g", CAT_FAT),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Mezclar en frío la leche de coco con el extracto de vainilla, la canela molida y los 30 g de 33Plus®.",
                "Incorporar las semillas de chía orgánicas, refrigerar a 4°C durante mínimo 2 horas hasta formar el gel y coronar con los cacao nibs.",
            ],
        ),
    )

    d3_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Mediterránea del Asador de Lechuga Romana, Aceitunas Manzanilla, Limón Real y Aceite de Oliva VEVO",
            technique="asador_olive_romaine_salad_s46",
            note="Ensalada verde ligera para abrir la Comida de la Escuela 4, libre de mantequilla y lácteos ([R2]).",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga crujiente con aceitunas manzanilla y limón real.",
            texture="Hojas enteras de lechuga.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Aceitunas manzanilla", 60, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las hojas de lechuga troceadas con las aceitunas manzanilla.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Lomo de Salmón a la Donostiarra Estilo Asador Vasco al Sartén con Ajo Laminado Dorado, Pimiento Morrón Asado, Limón Real y Aguacate Hass",
            technique="basque_donostiarra_salmon_skillet_s46",
            note="Escuela 4 (Asador Castellano): lomo de salmón sellado al sartén y bañado en refrito vasco a la Donostiarra de ajo laminado y limón real sobre tiras de pimiento morrón asado con aguacate Hass ([R5]).",
            thermo="Sellado a 185°C hasta 62°C internos.",
            flavor="Refrito vasco de ajo dorado y limón real sobre salmón y morrón asado.",
            texture="Lomo jugoso de salmón con pimientos tiernos.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s46_salmon_donostiarra_vasco",
            ingredients=[
                _ing("Lomo de salmón", 780, "g", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 12, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar los lomos de salmón en aceite de coco neutro con sal de mar y pimienta negra, y reservar sobre tiras de pimiento morrón asado.",
                "Dorar el ajo laminado, emulsionar con jugo de limón real, verter sobre el salmón y acompañar con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Floretes de Brócoli al Vapor con Alcaparras, Limón Real y Aceite de Oliva VEVO",
            technique="steamed_caper_broccoli_florets_s46",
            note="Cuarta guarnición de Comida ([R4-SIDE] 4/7: brócoli) libre de lácteos y mantequilla ([R2]).",
            thermo="Vapor a 96°C por 5 minutos.",
            flavor="Brócoli tierno con toque salino de alcaparras y limón real.",
            texture="Floretes firmes al dente.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Brócoli", 420, "g", CAT_VEG),
                _ing("Alcaparras", 30, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los floretes de brócoli al vapor durante 5 minutos.",
                "Aliñar al servir con aceite de oliva extra virgen, jugo de limón real, alcaparras y sal de mar.",
            ],
        ),
    )

    d3_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Sopa Castellana de Cebolla Confitada, Ajo Dorado, Hojas de Laurel y Espinaca en Fondo Claro de Pollo",
            technique="castilian_onion_garlic_soup_s46",
            note="Sopa castellana reconfortante sin pan ni lácteos ([R2]), con cebolla confitada, ajo y espinaca.",
            thermo="Confitado a 130°C e infusión a 90°C.",
            flavor="Dulzor de cebolla confitada con ajo dorado y laurel en fondo de ave.",
            texture="Caldo sedoso con hebras de cebolla y espinaca.",
            ccp="Servir a 72°C.",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Espinacas", 240, "g", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Hojas de laurel", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar suavemente la cebolla fileteada y el ajo con hojas de laurel en aceite de oliva.",
                "Verter el fondo claro de pollo, hervir 6 minutos e integrar las hojas de espinaca antes de servir.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra al Tronco Estilo Asador Español al Sartén con Ajo Laminado, Romero de la Granja, Limón Real y Medallones de Calabacita",
            technique="spanish_asador_garlic_tilapia_s46",
            note="Escuela 4 (Asador Castellano): fajitas de mojarra doradas al sartén con refrito español de ajo laminado, romero de la granja y limón real sobre medallones de calabacita.",
            thermo="Cocción en sartén a 175°C hasta 63°C internos.",
            flavor="Refrito clásico de asador vasco-castellano con ajo dorado, romero y limón.",
            texture="Pescado blanco jugoso sobre calabacitas tiernas.",
            ccp="Dorar el ajo sin quemarlo para evitar amargor.",
            archetype="heptagon_s46_mojarra_tronco_asador",
            ingredients=[
                _ing("Fajitas de mojarra", 840, "g", CAT_PROT),
                _ing("Calabacitas", 300, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Ajo", 12, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar los medallones de calabacita y las fajitas de mojarra en aceite de coco neutro con sal de mar y pimienta negra.",
                "Perfumar con láminas de ajo dorado, romero de la granja y jugo de limón real.",
            ],
        ),
        side=_course(
            title="Bavarois Nocturno de Queso Cottage Procesado (Caseína Lenta), Limón Real y Manzanilla (6°C) con 34Plus®",
            technique="cottage_chamomile_bavarois_34plus_s46",
            serving_temp_c="6°C",
            note="Preparado Funcional Nocturno 4/7 (Día 4 — 11 Nov, 0% Teína): mousse-gelatina nocturna tipo Bavarois que combina caseína de liberación lenta del queso cottage procesado con infusión de manzanilla, limón real y 34Plus® para sostener la síntesis proteica nocturna.",
            thermo="Infusión de manzanilla a 85°C, templado a ≤38°C con pasta de cottage y cuajado a 6°C.",
            flavor="Mousse cítrico de limón real y manzanilla.",
            texture="Bavarois aireado, terso y cremoso a 6°C.",
            ccp="Integrar 34Plus® (30 g) a ≤38°C antes de moldear.",
            ingredients=[
                _ing("Queso cottage", 360, "g", CAT_DAIRY),
                _ing("Grenetina", 12, "g", CAT_SUPP),
                _ing("Manzanilla", 6, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Agua purificada", 360, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Escurrir y licuar los 360 g de queso cottage hasta obtener una pasta tersa.",
                "Infusionar la manzanilla en el agua purificada, colar, disolver la grenetina hidratada y templar a ≤38°C; licuar con la pasta de queso cottage, el jugo de limón real y 34Plus® (30 g), y refrigerar a 6°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 4: JUEVES 12 NOV — 🇫🇷 ESCUELA 5: BISTRÓ FRANCÉS-EUROPEO Y ALTA PANADERÍA KETO (Inspiración Alda)
    # Veg families: Desayuno (espinacas) | Comida (pepino, champinon, nopales) | Cena (coliflor, lechuga)
    # =========================================================================
    d4_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Macerado Bistró de Rubíes de Granada de la Granja y Canela con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="bistro_pomegranate_cinnamon_maceration_s46",
            note="Granada de la granja sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana (distinta a la frambuesa del Mousse en Tiempo 3 [R4]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada de la granja a la canela con nuez pecana.",
            texture="Arilos crujientes con semillas y nueces.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 150, "g", CAT_FRUIT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Disponer los arilos de granada de la granja en copas frías con un toque de canela molida.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Galette Bistró sin Harina de Huevos Dorados al Sartén Rellena de Espinacas Tiernas, Cebolla Caramelizada, Queso Manchego y Queso Cottage",
            technique="bistro_crustless_spinach_galette_s46",
            note="Escuela 5 (Bistró Europeo): galette francesa sin harina cocinada al sartén con 3 huevos por comensal, espinacas tiernas, cebolla caramelizada, pasta tersa de queso cottage y queso manchego fundido.",
            thermo="Cocción en sartén de hierro a 145°C.",
            flavor="Bistró francés con mantequilla, espinaca, cottage y manchego.",
            texture="Galette dorada al exterior con relleno cremoso.",
            ccp="Pliegue francés de los bordes sobre el relleno caliente.",
            archetype="heptagon_s46_huevo_galette_bistro",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Espinacas", 300, "g", CAT_VEG),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Escurrir y procesar el queso cottage hasta obtener una pasta tersa.",
                "Saltear la cebolla y las espinacas en mantequilla; cuajar los 18 huevos batidos en sartén formando galettes, rellenar con la pasta de cottage, espinacas y queso manchego, y doblar los bordes.",
            ],
        ),
        side=_course(
            title="Mousse Aireado Bistró de Frambuesa Viva, Queso Philadelphia y Yogur Griego (6°C) con 33Plus®",
            technique="bistro_raspberry_mousse_33plus_s46",
            serving_temp_c="6°C",
            note="Preparado Funcional Matutino 5/7 (Día 5 — 12 Nov): mousse aireado en frío de la Escuela 5 batiendo queso Philadelphia suavizado con yogur griego, frambuesas enteras, vainilla y 33Plus® a 6°C.",
            thermo="Batido y aireado en frío a 6°C.",
            flavor="Frambuesa ácida sobre mousse de cheesecake francés a la vainilla.",
            texture="Mousse cremosa y aireada servida en copa bistró.",
            ccp="Emulsionar en frío (≤10°C) para preservar el 100% de los activos de 33Plus® (30 g).",
            ingredients=[
                _ing("Queso Philadelphia", 180, "g", CAT_DAIRY),
                _ing("Yogur griego", 240, "g", CAT_DAIRY),
                _ing("Frambuesas", 160, "g", CAT_FRUIT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 120, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Batir en frío el queso Philadelphia suavizado con el yogur griego, el agua purificada, el extracto de vainilla y los 30 g de 33Plus®.",
                "Integrar 120 g de frambuesas trituradas para marmolear el mousse y decorar en copas bistró con los 40 g restantes de frambuesas enteras.",
            ],
        ),
    )

    d4_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Carpaccio Bistró de Pepino con Vinagreta Francesa de Mostaza, Limón Real, Cilantro y Aceite de Oliva",
            technique="french_bistro_cucumber_carpaccio_s46",
            note="Entrada ligera de bistró sin lácteos ([R2]) con vinagreta clásica de mostaza y limón.",
            thermo="Servicio en frío a 8°C.",
            flavor="Vinagreta francesa de mostaza y limón sobre láminas finas de pepino.",
            texture="Rodajas traslúcidas y crujientes.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Mostaza", 18, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Cilantro", 18, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Laminar el pepino en rodajas muy finas y disponer en abanico.",
                "Emulsionar la mostaza con el jugo de limón real, aceite de oliva, cilantro picado y sal de mar.",
            ],
        ),
        main=_course(
            title="Roast Beef de Flat Steak al Sartén en Reducción Francesa de Cebolla Caramelizada, Champiñones, Ajo, Tomillo y Mantequilla de Hierbas",
            technique="french_bistro_roast_beef_onions_s46",
            note="Escuela 5 (Bistró Europeo): láminas de flat steak selladas estilo roast beef bistró bañadas en reducción de cebolla caramelizada, champiñones, ajo, tomillo y mantequilla.",
            thermo="Sellado a 195°C (65°C internos) y caramelizado lento de cebolla a 135°C.",
            flavor="Umami profundo de bistró parisino con cebolla caramelizada, tomillo y champiñones.",
            texture="Láminas jugosas de res con cebolla fundente.",
            ccp="Reposar la carne 4 minutos antes de trinchar.",
            archetype="heptagon_s46_res_roast_beef_bistro",
            ingredients=[
                _ing("Flat steak", 660, "g", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Cebolla", 2, "piezas", CAT_VEG),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Caramelizar las cebollas fileteadas con los champiñones, ajo y tomillo en la mitad de la mantequilla.",
                "Sellar el flat steak con sal de mar y pimienta negra, trinchar en láminas y napar con la cebolla caramelizada y el resto de la mantequilla.",
            ],
        ),
        side=_course(
            title="Pencas de Nopal de la Granja Asadas al Grill con Orégano, Limón Real y Aceite de Oliva VEVO",
            technique="grilled_farm_nopales_oregano_s46",
            note="Quinta guarnición de Comida ([R4-SIDE] 5/7: nopales) libre de lácteos y mantequilla ([R2]).",
            thermo="Asado al grill a 190°C por 5 minutos.",
            flavor="Nopales de la granja asados al orégano y limón real.",
            texture="Tiras firmes y jugosas sin baba.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Nopales", 480, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar los nopales de la granja en grill seco hasta evaporar su humedad.",
                "Cortar en tiras y aliñar con aceite de oliva extra virgen, jugo de limón real, orégano y sal de mar.",
            ],
        ),
    )

    d4_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Consomé Bistró de Fondo Claro de Pollo con Floretes Tiernos de Coliflor al Romero de la Granja y Aceite de Oliva",
            technique="bistro_cauliflower_rosemary_consomme_s46",
            note="Caldo claro francés con pequeños floretes de coliflor al dente y romero de la granja sin lácteos ([R2]).",
            thermo="Infusión a 90°C por 6 minutos.",
            flavor="Fondo de ave aromático al romero de la granja con coliflor.",
            texture="Consomé cristalino con floretes tiernos.",
            ccp="Cero lácteos en la entrada ([R2]).",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Coliflor", 300, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Hervir el fondo claro de pollo con el ajo, el romero de la granja y los floretes pequeños de coliflor durante 6 minutos.",
                "Servir caliente con aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Ensalada Asiática Tibia Estilo Alda Bistró de Fajitas de Pechuga de Pollo al Sartén sobre Hojas de Lechuga con Aguacate Hass, Almendras Fileteadas, Semillas Mixtas y Vinagreta de Limón y Aceite de Coco",
            technique="alda_warm_asian_chicken_salad_s46",
            note="Escuela 5 (Inspiración Alda Bistró): fajitas tibias de pechuga de pollo doradas al sartén sobre cama de lechuga con abanico de aguacate Hass ([R5]), almendras fileteadas y semillas y nueces mixtas.",
            thermo="Pollo sellado a 180°C sobre hojas frías a 8°C.",
            flavor="Contraste térmico bistró con almendras tostadas, aguacate Hass y limón real.",
            texture="Pollo jugoso con crocancia de almendras y semillas.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s46_pollo_ensalada_alda",
            ingredients=[
                _ing("Pechuga de pollo", 660, "g", CAT_PROT),
                _ing("Lechuga", 2, "piezas", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Almendras fileteadas", 60, "g", CAT_FAT),
                _ing("Semillas y nueces mixtas", 60, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar las fajitas de pechuga de pollo en aceite de coco neutro con sal con ajo y tostar ligeramente las almendras fileteadas.",
                "Servir tibias sobre camas de lechuga con aguacate Hass, semillas y nueces mixtas y jugo de limón real.",
            ],
        ),
        side=_course(
            title="Infusión Neuro-Sedante de Flor de Tila, Toronjil, Cáscara de Limón Real y Clavo de Olor (58°C) con 34Plus®",
            technique="neuro_sedative_linden_lemon_balm_34plus_s46",
            serving_temp_c="58°C",
            note="Preparado Funcional Nocturno 5/7 (Día 5 — 12 Nov, 0% Teína): tisana herbal neuro-relajante distinta a la manzanilla, infusionando flor de tila, toronjil, cáscara/jugo de limón real y clavo de olor, templada a 58°C con 34Plus®.",
            thermo="Infusión a 85°C por 5 minutos y templado a 58°C.",
            flavor="Notas florales y cítricas de tila, toronjil y clavo de olor.",
            texture="Infusión cristalina y aromática.",
            ccp="Colar y templar a 58°C antes de disolver 34Plus® (30 g).",
            ingredients=[
                _ing("Flor de tila y toronjil", 12, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Clavo de olor", 2, "g", CAT_SPICE),
                _ing("Agua purificada", 1200, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar la flor de tila y toronjil junto con el clavo de olor y los limones en agua purificada a 85°C por 5 minutos.",
                "Colar, templar a 58°C y disolver 34Plus® (30 g).",
            ],
        ),
    )

    # =========================================================================
    # DÍA 5: VIERNES 13 NOV — 🇯🇵 ESCUELA 6: PACÍFICO & ORIENTE (Cocina Japonesa, Tailandesa y Costera)
    # Veg families: Desayuno (calabacitas) | Comida (pepino, lechuga, acelgas) | Cena (espinacas, morron, brocoli)
    # =========================================================================
    d5_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Copa Oriental de Fresas en Cuartos con Semillas y Nueces Mixtas, Nuez de la India, Nuez Pecana y Vainilla",
            technique="oriental_strawberry_nut_cup_s46",
            note="Fresas sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresas a la vainilla con nuez pecana de la granja.",
            texture="Cuartos de fresa con crocancia de semillas.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Fresas", 300, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Perfumar las fresas en cuartos con el extracto de vainilla.",
                "Servir con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Tamagoyaki Imperial Japonés (Rollos Laminados de Huevo al Sartén Rellenos de Queso Philadelphia, Calabacitas en Bastones Finos, Germinado y Cebolla en Aceite de Coco)",
            technique="imperial_japanese_tamagoyaki_s46",
            note="Escuela 6 (Pacífico & Oriente): rollos japoneses multicapa de 3 huevos por comensal cocinados en aceite de coco neutro y rellenos de queso Philadelphia, bastones finos de calabacita y germinado.",
            thermo="Capas sucesivas en sartén a 140°C.",
            flavor="Suavidad japonesa de huevo y queso Philadelphia con calabacita y germinado.",
            texture="Capas sedosas enrolladas con centro cremoso.",
            ccp="Cocinar a fuego medio-bajo para evitar dorado excesivo de las capas.",
            archetype="heptagon_s46_huevo_tamagoyaki_imperial",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Calabacitas", 280, "g", CAT_VEG),
                _ing("Queso Philadelphia", 140, "g", CAT_DAIRY),
                _ing("Germinado", 180, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear brevemente los bastones finos de calabacita, la cebolla y el germinado en aceite de coco neutro.",
                "Verter capas delgadas de los 18 huevos batidos, untar queso Philadelphia, disponer el salteado y enrollar al estilo Tamagoyaki.",
            ],
        ),
        side=_course(
            title="Granizado Antioxidante (Slushie) de Flor de Jamaica, Jengibre Fresco, Romero y Limón Real (2°C) con 33Plus®",
            technique="hibiscus_ginger_slushie_33plus_s46",
            serving_temp_c="2°C",
            note="Preparado Funcional Matutino 6/7 (Día 6 — 13 Nov): granizado vivo (2°C) libre de grenetina que combina infusión concentrada de Jamaica de la granja, jengibre fresco y romero enfriada y frapeada con hielo de agua purificada, limón real y 33Plus®.",
            thermo="Infusión inicial a 85°C, enfriado a ≤25°C y frapeado a 2°C.",
            flavor="Frescura vibrante de jamaica, jengibre fresco, romero y limón real.",
            texture="Granizado cristalino tipo slushie a 2°C.",
            ccp="Enfriar el concentrado a ≤25°C antes de licuar con el hielo y 33Plus® (30 g).",
            ingredients=[
                _ing("Jamaica", 30, "g", CAT_SPICE),
                _ing("Jengibre", 18, "g", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar la flor de jamaica de la granja, el jengibre fresco laminado y el romero en 300 ml de agua purificada caliente; colar y enfriar a ≤25°C.",
                "Licuar el concentrado frío con los 600 ml restantes de agua purificada congelada en cubos de hielo, el jugo de limón real y los 30 g de 33Plus® hasta punto granizado (2°C).",
            ],
        ),
    )

    d5_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Japonesa Sunomono de Pepino Laminado, Limón Real, Cilantro de la Granja y Aceite de Oliva",
            technique="pacific_sunomono_cilantro_salad_s46",
            note="Ensalada oriental refrescante sin lácteos ([R2]) para abrir el servicio de Lettuce Wraps.",
            thermo="Maceración en frío a 8°C.",
            flavor="Pepino cítrico al limón real y cilantro.",
            texture="Cintas crujientes de pepino.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar el pepino en cintas delgadas con pelador.",
                "Aliñar con jugo de limón de la granja, cilantro picado, aceite de oliva y sal de mar.",
            ],
        ),
        main=_course(
            title="Lettuce Wraps Orientales al Wok de Carne Molida de Res con Jengibre, Ajo, Germinado, Cebolla, Aguacate Hass y Nuez de la India Tostada en Hojas de Lechuga",
            technique="oriental_wok_beef_lettuce_wraps_s46",
            note="Escuela 6 (Pacífico & Oriente): carne molida de res salteada al wok con jengibre, ajo, cebolla, germinado y nuez de la India picada, servida en barquitas de hojas de lechuga con aguacate Hass ([R5]).",
            thermo="Salteado rápido al wok a 195°C.",
            flavor="Aroma oriental de jengibre y ajo tostado con crocancia de nuez de la India y germinado.",
            texture="Tacos crujientes de hoja de lechuga con relleno jugoso.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s46_res_lettuce_wraps",
            ingredients=[
                _ing("Carne molida", 660, "g", CAT_PROT),
                _ing("Lechuga", 2, "piezas", CAT_VEG),
                _ing("Germinado", 180, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Jengibre", 12, "g", CAT_SPICE),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear al wok la carne molida de res en aceite de coco neutro con el ajo, el jengibre rallado y la cebolla picada.",
                "Integrar el germinado y la nuez de la India tostada, y servir dentro de hojas enteras de lechuga coronadas con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Acelgas de la Granja Salteadas al Wok con Ajo Dorado, Limón Real y Aceite de Coco Neutro",
            technique="wok_garlic_farm_chard_s46",
            note="Sexta guarnición de Comida ([R4-SIDE] 6/7: acelgas) libre de lácteos y mantequilla ([R2]).",
            thermo="Salteado al wok a 180°C por 3 minutos.",
            flavor="Acelgas de la granja al ajo dorado y limón real.",
            texture="Hojas sedosas y tallos al dente.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Acelgas", 480, "g", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo laminado en el wok con aceite de coco neutro e incorporar las acelgas de la granja.",
                "Saltear 3 minutos y terminar con jugo de limón real y sal de mar.",
            ],
        ),
    )

    d5_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Caldo Claro del Pacífico de Fondo de Pollo con Hojas de Espinaca, Jengibre, Cilantro y Limón Real",
            technique="pacific_ginger_spinach_broth_s46",
            note="Caldo oriental nocturno sin lácteos ([R2]) con jengibre, espinaca y cilantro de la granja.",
            thermo="Infusión a 90°C por 5 minutos.",
            flavor="Caldo limpio con perfume de jengibre y cilantro.",
            texture="Consomé sedoso con hojas tiernas de espinaca.",
            ccp="Servir a 72°C.",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Espinacas", 240, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Jengibre", 9, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Infusionar el fondo claro de pollo con el jengibre laminado y sal de mar por 5 minutos.",
                "Agregar las hojas de espinaca, el cilantro de la granja, jugo de limón real y aceite de oliva.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra en Curry Dorado Tailandés de Leche de Coco, Cúrcuma, Ajo y Cilantro con Floretes de Brócoli y Pimiento Morrón al Wok",
            technique="thai_golden_curry_tilapia_wok_s46",
            note="Escuela 6 (Pacífico & Oriente): fajitas de mojarra pochadas en salsa tailandesa de leche de coco, cúrcuma, ajo y cilantro de la granja con floretes de brócoli y pimiento morrón.",
            thermo="Salteado de vegetales a 180°C y pochado en curry de coco a 85°C.",
            flavor="Curry dorado tailandés aromático y suave (0% picante [R1]) con leche de coco y cúrcuma.",
            texture="Filetes suaves de mojarra en salsa cremosa de coco con brócoli al dente.",
            ccp="Cero picantes irritantes ([R1]).",
            archetype="heptagon_s46_mojarra_curry_tailandes",
            ingredients=[
                _ing("Fajitas de mojarra", 840, "g", CAT_PROT),
                _ing("Leche de coco", 300, "ml", CAT_FAT),
                _ing("Brócoli", 360, "g", CAT_VEG),
                _ing("Morrón", 1, "piezas", CAT_VEG),
                _ing("Cúrcuma", 9, "g", CAT_SPICE),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear al wok los floretes de brócoli, el pimiento morrón y el ajo en aceite de coco neutro.",
                "Verter la leche de coco con la cúrcuma y sal de mar, incorporar las fajitas de mojarra por 6 minutos y coronar con cilantro de la granja.",
            ],
        ),
        side=_course(
            title="Natilla Tibia de Nuez Pecana, Semillas Mixtas, Queso Philadelphia y Canela (50°C) con 34Plus®",
            technique="warm_pecan_philadelphia_custard_34plus_s46",
            serving_temp_c="50°C",
            note="Preparado Funcional Nocturno 6/7 (Día 6 — 13 Nov, 0% Teína): natilla reconfortante nocturna emulsionando nuez pecana de la granja, semillas y nueces mixtas, queso Philadelphia y canela en agua tibia a 50°C con 34Plus®.",
            thermo="Emulsión tibia a 50°C.",
            flavor="Nuez pecana tostada y canela en crema sedosa.",
            texture="Natilla bebible o de cuchara a 50°C.",
            ccp="Licuar a 50°C con 34Plus® (30 g) para preservar la integridad de los aminoácidos.",
            ingredients=[
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Queso Philadelphia", 80, "g", CAT_DAIRY),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar la nuez pecana de la granja, las semillas y nueces mixtas, el queso Philadelphia y la canela molida con el agua purificada tibia a 50°C.",
                "Incorporar 34Plus® (30 g) y batir 15 segundos hasta obtener una natilla tersa.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 6: SÁBADO 14 NOV — 🇮🇹 ESCUELA 7: MARE NOSTRUM (Alta Trattoria Italiana & Islas Griegas)
    # Veg families: Desayuno (pepino, espinacas) | Comida (lechuga, calabacitas, champinon) | Cena (acelgas, morron)
    # =========================================================================
    d6_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Macerado Helénico de Frambuesas y Fresas a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="hellenic_raspberry_vanilla_maceration_s46",
            note="Frambuesas y fresas sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Frambuesas y fresas a la vainilla con nuez pecana de la granja.",
            texture="Bayas enteras y cuartos de fresa con crocancia de semillas.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Frambuesas", 90, "g", CAT_FRUIT),
                _ing("Fresas", 210, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Perfumar las frambuesas y las fresas con el extracto de vainilla.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Strapatsada de las Islas Griegas (Huevos Cuajados al Sartén en Sugo de Jitomate Asado, Orégano, Ajo, Aceitunas Manzanilla y Rosetones de Queso Cottage y Queso Manchego)",
            technique="greek_island_strapatsada_eggs_s46",
            note="Escuela 7 (Mare Nostrum — Islas Griegas): clásico desayuno helénico de 3 huevos por comensal cocinados sobre reducción de jitomate asado, ajo, orégano y aceitunas manzanilla con pasta tersa de queso cottage y queso manchego gratinado.",
            thermo="Reducción de jitomate a 90°C y cuajado suave a 140°C.",
            flavor="Sol del Egeo con jitomate asado, orégano, aceitunas manzanilla y queso manchego.",
            texture="Huevos melosos integrados con el sugo griego.",
            ccp="Evitar resecar el huevo al integrar con el jitomate.",
            archetype="heptagon_s46_huevo_strapatsada_griega",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Jitomate", 2, "piezas", CAT_VEG),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso manchego", 50, "g", CAT_DAIRY),
                _ing("Aceitunas manzanilla", 45, "g", CAT_SPICE),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Escurrir y procesar el queso cottage hasta obtener una pasta tersa.",
                "Sofreír el ajo y el jitomate rallado con orégano y aceitunas manzanilla; incorporar los 18 huevos batidos en fuego suave y terminar con la pasta de cottage, queso manchego rallado y aceite de oliva.",
            ],
        ),
        side=_course(
            title="Elixir Verde Prensado en Frío de Pepino, Apio, Espinaca y Limón Real (8°C) con 33Plus®",
            technique="cold_pressed_green_elixir_33plus_s46",
            serving_temp_c="8°C",
            note="Preparado Funcional Matutino 7/7 (Día 7 — 14 Nov): jugo verde alcalinizante y electrolítico licuado en frío (8°C) con pepino, apio, hojas de espinaca, limón real de la granja y 33Plus®.",
            thermo="Licuado y filtrado en frío a 8°C (0% calor).",
            flavor="Frescura vegetal alcalina de pepino, apio y espinaca con limón real.",
            texture="Elixir verde ligero y refrescante.",
            ccp="Licuar en frío a 8°C y disolver al instante los 30 g de 33Plus®.",
            ingredients=[
                _ing("Pepino", 300, "g", CAT_VEG),
                _ing("Apio", 180, "g", CAT_VEG),
                _ing("Espinacas", 120, "g", CAT_VEG),
                _ing("Limones", 90, "g", CAT_VEG),
                _ing("Agua purificada", 600, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar en frío el pepino, el apio, las hojas de espinaca y el jugo de limón real con los 600 ml de agua purificada fría.",
                "Integrar los 30 g de 33Plus®, batir 5 segundos y servir de inmediato a 8°C.",
            ],
        ),
    )

    d6_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada de la Trattoria de Lechuga Romana, Pistaches, Limón Real, Orégano y Aceite de Oliva VEVO",
            technique="trattoria_pistachio_romaine_salad_s46",
            note="Ensalada verde italiana sin lácteos ni mantequilla ([R2]) con pistaches tostados.",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga crujiente con pistaches, orégano y limón real.",
            texture="Hojas enteras con crocancia de pistache.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Pistaches", 50, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer la lechuga troceada en tazones con los pistaches.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Lomo de Salmón Mediterráneo al Horno en Salsa Cremosa de Cilantro, Alcaparras, Queso Cottage y Limón Real sobre Láminas de Calabacita",
            technique="mediterranean_baked_salmon_capers_s46",
            note="Escuela 7 (Mare Nostrum): lomo de salmón horneado sobre láminas de calabacita con emulsión mediterránea de pasta tersa de queso cottage, alcaparras, ajo y limón real.",
            thermo="Horneado a 180°C por 12 minutos (62°C internos).",
            flavor="Salmón jugoso con acidez de alcaparras y limón en salsa cremosa de cottage.",
            texture="Lomo tierno de salmón sobre calabacitas asadas.",
            ccp="No sobrecocinar el salmón.",
            archetype="heptagon_s46_salmon_mare_nostrum",
            ingredients=[
                _ing("Lomo de salmón", 780, "g", CAT_PROT),
                _ing("Calabacitas", 280, "g", CAT_VEG),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Alcaparras", 36, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Escurrir y procesar el queso cottage hasta obtener una crema tersa.",
                "Hornear el lomo de salmón sobre láminas de calabacita con ajo y sal de mar; servir bañado con la crema tibia de cottage, alcaparras, limón real y aceite de oliva.",
            ],
        ),
        side=_course(
            title="Champiñones de la Trattoria Asados al Sartén con Romero de la Granja, Ajo Laminado y Aceite de Coco Neutro",
            technique="trattoria_rosemary_garlic_mushrooms_s46",
            note="Séptima guarnición de Comida ([R4-SIDE] 7/7: champiñón) libre de mantequilla y lácteos ([R2]).",
            thermo="Salteado a 180°C por 5 minutos.",
            flavor="Champiñones dorados al ajo y romero de la granja.",
            texture="Hongos carnosos y dorados.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Ajo", 15, "g", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo laminado y el romero de la granja en aceite de coco neutro.",
                "Saltear los champiñones en cuartos a fuego vivo y terminar con limón real y sal de mar.",
            ],
        ),
    )

    d6_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Consomé Mediterráneo de Fondo Claro de Pollo con Hojas de Acelga de la Granja, Ajo y Limón Real",
            technique="mediterranean_chard_garlic_consomme_s46",
            note="Caldo italiano nocturno sin lácteos ([R2]) con hojas de acelga de la granja.",
            thermo="Cocción suave a 90°C por 4 minutos.",
            flavor="Fondo de ave con acelgas de la granja y limón real.",
            texture="Caldo limpio con hojas tiernas.",
            ccp="Servir a 72°C.",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Acelgas", 300, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Hervir el fondo claro de pollo con el ajo y la sal de mar, e incorporar las acelgas de la granja por 1 minuto.",
                "Terminar con jugo de limón real y aceite de oliva.",
            ],
        ),
        main=_course(
            title="Pimientos Morrones Asados de la Trattoria Rellenos de Lomo de Atún, Aceitunas Manzanilla, Jitomate, Ajo, Aguacate Hass y Gratinado de Queso Manchego",
            technique="trattoria_tuna_stuffed_peppers_s46",
            note="Escuela 7 (Mare Nostrum): mitades de pimiento morrón asadas y rellenas de atún, jitomate, aceitunas manzanilla y ajo con gratinado de queso manchego y abanico de aguacate Hass ([R5]).",
            thermo="Horneado a 185°C por 10 minutos.",
            flavor="Sabor mediterráneo de atún, aceitunas, morrón asado y queso manchego fundido con aguacate.",
            texture="Pimiento tierno con relleno jugoso y cubierta fundida.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s46_atun_pimientos_trattoria",
            ingredients=[
                _ing("Atún en agua", 700, "g", CAT_PROT),
                _ing("Morrón", 3, "piezas", CAT_VEG),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Queso manchego", 105, "g", CAT_DAIRY),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Aceitunas manzanilla", 45, "g", CAT_SPICE),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar las mitades de pimiento morrón y rellenar con el atún drenado salteado con jitomate, ajo, aceitunas manzanilla y orégano en aceite de coco neutro.",
                "Gratinar con el queso manchego rallado y acompañar al servir con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Trufas Nocturnas (Fat Bombs) de Nuez de la India, Cacao Puro y Aceite de Coco (14°C) con 34Plus® + Infusión Limpia de Tomillo",
            technique="cashew_cacao_fat_bombs_thyme_34plus_s46",
            serving_temp_c="14°C / 60°C",
            note="Preparado Funcional Nocturno 7/7 (Día 7 — 14 Nov, 0% Teína): bocado funcional sólido (Fat Bomb) procesando en frío pasta de nuez de la India, aceite de coco neutro, cacao 100% puro, canela y 34Plus® (2 trufas por comensal a 14°C), acompañado de infusión digestiva limpia de tomillo.",
            thermo="Procesado de trufas en frío a 14°C e infusión limpia de tomillo a 60°C.",
            flavor="Trufa de cacao puro y nuez de la India con infusión herbal de tomillo.",
            texture="Bocado fundente de cacao acompañado de infusión cálida.",
            ccp="Integrar 34Plus® (30 g) en frío en la masa de las trufas (0% degradación térmica).",
            ingredients=[
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Cacao 100% puro en polvo", 18, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Tomillo", 2, "g", CAT_SPICE),
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Procesar en frío la nuez de la India con el aceite de coco neutro, el cacao 100% puro en polvo, la canela molida y los 30 g de 34Plus®; formar 12 trufas (2 por comensal) y refrigerar a 14°C.",
                "Servir las trufas acompañadas de una taza de infusión limpia de tomillo elaborada con los 900 ml de agua purificada.",
            ],
        ),
    )

    base_meals_by_school = [
        [d0_b, d0_l, d0_d],  # Escuela 1: Nizú
        [d1_b, d1_l, d1_d],  # Escuela 2: IHOP
        [d2_b, d2_l, d2_d],  # Escuela 3: El Teapaneco
        [d3_b, d3_l, d3_d],  # Escuela 4: Asador Castellano
        [d4_b, d4_l, d4_d],  # Escuela 5: Alda Bistró
        [d5_b, d5_l, d5_d],  # Escuela 6: Pacífico & Oriente
        [d6_b, d6_l, d6_d],  # Escuela 7: Mare Nostrum
    ]

    school_keys = list(SEVEN_CULINARY_SCHOOLS.keys())
    for idx, d_meta in enumerate(day_entries):
        d_obj = copy.deepcopy(d_meta)
        s_key = school_keys[idx % 7]
        d_obj["culinary_school_id"] = s_key
        d_obj["culinary_school_name"] = SEVEN_CULINARY_SCHOOLS[s_key]["name"]
        d_obj["meals"] = copy.deepcopy(base_meals_by_school[idx])
        days_out.append(d_obj)

    return days_out


def _build_holiday_apple_punch_33plus_course() -> Dict[str, Any]:
    """
    Receta Oficial Matutina de Temporada Navideña (Excepción Semanas 47 a 52: 15 Nov al 25 Dic 2026 + Cata Viernes 20 Nov R#48 y Sábado 21 Nov R#57):
    Ponche Navideño Rubí de Autor de Manzana Especiada y Flor de Jamaica (50°C) con 33Plus®.
    Escalada exactamente para 6 comensales (1,500 ml = 1,100 ml calientes + 400 ml fríos, 30 g de 33Plus®).
    """
    return _course(
        title="Ponche Navideño Rubí de Autor de Manzana Especiada y Flor de Jamaica (50°C) con 33Plus®",
        technique="ruby_christmas_apple_punch_33plus_s47",
        serving_temp_c="50°C",
        note="Cata Organoléptica Matutina Navideña con 33Plus®: técnica de doble temperatura (<= 52°C) elaborada con los 27 g de premezcla navideña de manzana y especias en polvo de alacena ($0.00 MXN), flor de jamaica y tiras de cáscara de limón real de Granja El Herami ($0.00 MXN) en agua purificada, diseñada con cero colisiones intra-servicio [R4].",
        thermo="Infusión aromática a 88–90°C en 1,100 ml de agua purificada durante 7 minutos, clarificado en malla fina y choque térmico con 400 ml de agua purificada fría para estabilizar en 50–52°C antes de integrar 33Plus®.",
        flavor="Elixir rubí profundo donde la acidez floral de la jamaica y los aceites esenciales de la cáscara de limón real equilibran el dulzor natural de la manzana especiada (canela, clavo, pimienta negra y anís estrella) con el perfil frutal rojo de 33Plus®.",
        texture="Caldo clarificado aterciopelado por la pectina natural de la manzana con corona espumada ligera a 50°C.",
        ccp="Filtrar en malla fina tras los 7 minutos de infusión y verificar <= 52°C mediante choque térmico con 400 ml de agua fría antes de espumar los 30 g de 33Plus®.",
        ingredients=[
            _ing("Premezcla navideña de manzana y especias", 27, "g", CAT_SPICE),
            _ing("Jamaica", 25, "g", CAT_SPICE),
            _ing("Limones", 30, "g", CAT_VEG),
            _ing("Agua purificada", 1500, "ml", CAT_SPICE),
            _ing("33Plus®", 30, "g", CAT_SUPP),
        ],
        steps=[
            "Infusionar la flor de jamaica (25 g), las tiras de cáscara de limón real sin parte blanca (30 g) y los 27 g de premezcla navideña de manzana y especias en 1,100 ml de agua purificada a 88–90°C durante 7 minutos; filtrar en malla fina para clarificar.",
            "Aplicar choque térmico con los 400 ml restantes de agua purificada fría para bajar a 50–52°C, incorporar los 30 g de 33Plus®, espumar 15 segundos y servir al momento.",
        ],
    )


def _build_winter_coconut_apple_punch_34plus_course() -> Dict[str, Any]:
    """
    Receta Oficial Nocturna de Cata Invernal (Día 6 — 20 Nov · Cena · Tiempo 3 · R#54, 0% Teína):
    Ponche Cremoso Invernal de Manzana Especiada, Leche de Coco y Nuez Pecana (50°C) con 34Plus®.
    Escalada exactamente para 6 comensales (1,400 ml agua purificada + 100 ml leche de coco, 30 g de 34Plus®).
    """
    return _course(
        title="Ponche Cremoso Invernal de Manzana Especiada, Leche de Coco y Nuez Pecana (50°C) con 34Plus®",
        technique="winter_coconut_apple_punch_34plus_s47",
        serving_temp_c="50°C",
        note="Cata Organoléptica Nocturna Invernal (0% Teína) con 34Plus®: ponche sedoso templado a 50–52°C que infusiona 27 g de premezcla navideña de manzana y especias de alacena ($0.00 MXN), emulsionado con 100 ml de leche de coco de alacena (saldo proyectado S48 = 160 ml) y vainilla, servido sobre nuez pecana tostada de Granja El Herami ($0.00 MXN).",
        thermo="Infusión especiada a 88–90°C en 1,100 ml de agua purificada por 7 minutos, filtrado fino y templado térmico con 300 ml de agua fría + 100 ml de leche de coco hasta 50–52°C.",
        flavor="Abrazo invernal cremoso de manzana especiada, vainilla y leche de coco con fondo tostado de nuez pecana y el perfil reparador nocturno de 34Plus®.",
        texture="Emulsión tibia aterciopelada a 50°C con contraste crujiente de 10 g de nuez pecana tostada en el fondo de cada taza.",
        ccp="0% teína y 0% jamaica nocturna ([R6]); templar estrictamente a 50–52°C antes de emulsionar 15 segundos los 30 g de 34Plus®.",
        ingredients=[
            _ing("Premezcla navideña de manzana y especias", 27, "g", CAT_SPICE),
            _ing("Leche de coco", 100, "ml", CAT_FAT),
            _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            _ing("Nuez pecana", 60, "g", CAT_FAT),
            _ing("Agua purificada", 1400, "ml", CAT_SPICE),
            _ing("34Plus®", 30, "g", CAT_SUPP),
        ],
        steps=[
            "Infusionar los 27 g de premezcla navideña de manzana y especias en 1,100 ml de agua purificada a 88–90°C durante 7 minutos y filtrar en malla fina.",
            "Templar con los 300 ml de agua purificada fría, los 100 ml de leche de coco y los 6 ml de extracto de vainilla hasta 50–52°C, emulsionar 15 segundos con los 30 g de 34Plus® y servir sobre 10 g de nuez pecana tostada y troceada por taza (60 g totales).",
        ],
    )


def _build_heptagon_cycle_c_days(day_entries: List[Dict[str, Any]], target_week: int = 47) -> List[Dict[str, Any]]:
    """
    Construye los 7 días del Heptágono Culinario T.I.L.O.® (Rotación C: Semana 47 — 15 al 21 de Noviembre de 2026),
    aplicando las reglas físicas exactas sobre el inventario real sincronizado (`v65_ui_audit_nov14_synced`, `seq=279021`):
      1. `Pollo entero: 6 piezas` = 6 piezas anatómicas sueltas YA COCIDAS (2 muslos, 2 piernas y 2 alas) destinadas a
         UN SOLO SERVICIO (Domingo Cena R#08), deshebradas y gratinadas con Queso Philadelphia y Queso manchego (`0 piezas` saldo).
      2. `Fondo claro de pollo` = `0 ml` disponibles de arranque: todas las sopas y consomés de entrada se elaboran con
         infusiones vegetales y aromáticas en `Agua purificada` de Granja El Herami (`$0.00 MXN`).
      3. Vaciado prioritario exacto (`0` saldo, `$0.00 MXN` compra) de:
         - `Fajitas de mojarra` (`2,720 g` = `900 g + 900 g + 920 g` en 3 servicios),
         - `Pechuga de pavo` (`700 g` en 1 servicio),
         - `Pollo entero` (`6 piezas` cocidas en 1 servicio),
         - `Atún en agua` (`560 g` en 1 servicio),
         - `Sardinas` (`260 g` en 1 servicio),
         - `Carne molida` (`300 g` descontados en 1 servicio de `660 g` -> `360 g` compra neta),
         - `Huevo` (`126 piezas` = `18 × 7` desayunos -> `54 piezas` saldo),
         - `Yogur griego` (`2,000 g`), `Queso manchego` (`1,000 g`), `Mantequilla` (`720 g`), `Leche de coco` (`500 ml`),
           `Queso Philadelphia` (`360 g`), `Queso de cabra` (`200 g`), `Queso parmesano` (`100 g`),
         - `Frambuesas` (`220 g`), `Fresas` (`200 g`), `Apio` (`500 g`), `Espinacas` (`260 g`), `Germinado` (`100 g`),
           `Jitomate` (`1 pieza`), `Almendras fileteadas` (`100 g`), `Pistaches` (`50 g`), `Alcaparras` (`44 g`),
           `Grenetina` (`32 g` = 2 preparados gelificados de `16 g`), `Manzanilla` (`12 g`), `Tomillo` (`8 g`),
           `Aceitunas manzanilla` (`5 g`), `Nuez de la India` (`1,000 g`), `Semillas y nueces mixtas` (`600 g`), `Ajo` (`100 g`).
      4. 14 preparados funcionales cetogénicos distintos (`7 × 33Plus®` matutinos + `7 × 34Plus®` nocturnos, `0% Super Malla Biológica Tropical`).
    """
    days_out: List[Dict[str, Any]] = []

    # =========================================================================
    # DÍA 0: DOMINGO 15 NOV — 🇲🇽 ESCUELA 1: ANTOJO Y DESAYUNO MEXICANO DE AUTOR (Inspiración Nizú)
    # Veg families: Desayuno (acelgas) | Comida (lechuga, morron, nopales) | Cena (calabacitas)
    # =========================================================================
    d0_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Copa de Rubíes de Granada de la Granja al Limón Real con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="nizu_pomegranate_citrus_cup_s47",
            note="Arilos de granada de la granja sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana (cumple continuidad de frontera inter-semanal [R9]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada de la granja al limón real con nueces y semillas.",
            texture="Arilos crujientes con nuez pecana.",
            ccp="Cero lácteos en la entrada frutal ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Desgranar las granadas de la granja en copas frías y rociar con jugo de limón real.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        main=_course(
            title="Crepas Doradas sin Harina de Huevos Rellenas de Hojas de Acelga de la Granja Salteadas al Ajo, Cilantro y Costra Fundente de Queso Manchego a la Mantequilla",
            technique="nizu_egg_crepes_chard_manchego_s47",
            note="Escuela 1 (Inspiración Nizú): crepas 100% de huevo (3 huevos por comensal) doradas en mantequilla y rellenas de acelgas de la granja salteadas con ajo, cilantro y queso manchego fundido.",
            thermo="Cocción de crepas de huevo en comal a 145°C y fundido de queso manchego a 165°C.",
            flavor="Acelgas de la granja al ajo y cilantro envueltas en crepa dorada con mantequilla y manchego.",
            texture="Crepa elástica de huevo con interior fundente.",
            ccp="Cocción suave de la crepa sin harina.",
            archetype="heptagon_s47_huevo_crepa_acelga_nizu",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Acelgas", 360, "g", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Batir los 18 huevos con sal de mar y pimienta negra y formar 12 crepas delgadas en sartén con la mitad de la mantequilla.",
                "Saltear las acelgas de la granja con el ajo y el cilantro en el resto de la mantequilla, rellenar las crepas con el queso manchego rallado y doblar al comal.",
            ],
        ),
        side=_course(
            title="Sorbete Cremoso Instantáneo (Nice-Cream Keto) de Frambuesas Congeladas, Leche de Coco y Ralladura de Limón Real (-2°C) con 33Plus®",
            technique="keto_raspberry_coconut_nice_cream_33plus_s47",
            serving_temp_c="-2°C",
            note="Preparado Funcional Matutino 1/7 (Día 1 — 15 Nov, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): sorbete cremoso instantáneo tipo Nice-Cream a -2°C que agota al 100% los 220 g de frambuesas de alacena emulsionados con 260 ml de leche de coco de alacena ($0.00 MXN), limón real, vainilla y 33Plus®.",
            thermo="Procesado en frío con fruta congelada a -2°C (0% degradación térmica).",
            flavor="Helado artesanal de frambuesas y leche de coco con nota cítrica de limón real y vainilla.",
            texture="Sorbete espeso y aterciopelado de cuchara a -2°C.",
            ccp="Agota al 100% los 220 g de Frambuesas en alacena (0 g saldo, $0.00 MXN).",
            ingredients=[
                _ing("Frambuesas", 220, "g", CAT_FRUIT),
                _ing("Leche de coco", 260, "ml", CAT_FAT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Congelar previamente los 220 g de frambuesas de alacena y procesarlos en licuadora de alta potencia con los 260 ml de leche de coco fría, el jugo y ralladura de limón real y el extracto de vainilla.",
                "Integrar los 30 g de 33Plus® en el último pulso hasta obtener textura de sorbete cremoso a -2°C y servir de inmediato en copas heladas.",
            ],
        ),
    )

    d0_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.8,
        starter=_course(
            title="Ensalada Verde Mexicana de Lechuga Orejona, Cilantro de la Granja, Limón Real y Vinagreta al Orégano",
            technique="mexican_oregano_romaine_salad_s47",
            note="Ensalada verde ligera para abrir el servicio de Flat Steak ([R2]), 100% libre de lácteos y mantequilla.",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga crujiente con cilantro de la granja, limón real y orégano.",
            texture="Hojas enteras y crujientes.",
            ccp="Cero lácteos ni mantequilla ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga desinfectada y mezclar con las hojas de cilantro de la granja.",
                "Aliñar al momento con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Fajitas de Flat Steak Asadas al Comal en Adobo Rojo de Achiote, Pimiento Morrón, Cebolla Asada y Guacamole de Aguacate Hass",
            technique="comal_achiote_flat_steak_fajitas_s47",
            note="Escuela 1 (Inspiración Nizú): tiras de flat steak marinadas en achiote suave, ajo y comino, selladas al comal con pimiento morrón, cebolla asada y guacamole de aguacate Hass ([R5]).",
            thermo="Sellado en comal de hierro a 195°C (65°C al centro).",
            flavor="Adobo mexicano de achiote y comino sin picante irritante con aguacate Hass.",
            texture="Tiras jugosas de res con pimientos asados.",
            ccp="Única presencia diaria de aguacate ([R5]) y 0% picantes ([R1]).",
            archetype="heptagon_s47_res_fajitas_achiote_comal",
            ingredients=[
                _ing("Flat steak", 660, "g", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Achiote", 18, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Marinar las tiras de flat steak con el achiote disuelto en jugo de limón real, ajo picado, comino y sal de mar.",
                "Asar al comal en aceite de coco neutro junto con las tiras de pimiento morrón y cebolla, y servir con guacamole de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Pencas de Nopal de la Granja Asadas al Comal con Romero, Limón Real y Aceite de Coco Neutro",
            technique="comal_rosemary_nopales_side_s47",
            note="Primera guarnición de Comida ([R4-SIDE] 1/7: nopales) libre de lácteos y mantequilla ([R2]).",
            thermo="Asado al comal en seco a 190°C por 5 minutos.",
            flavor="Nopales de la granja al romero y limón real.",
            texture="Tiras firmes y jugosas.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Nopales", 480, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar las pencas de nopal de la granja en el comal caliente con aceite de coco neutro y romero.",
                "Cortar en bastones y sazonar con jugo de limón real y sal de mar.",
            ],
        ),
    )

    d0_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Caldo Tlalpeño Aromático de Infusión de Ajo Tatemado, Cilantro de la Granja, Orégano y Limón Real en Agua Purificada",
            technique="aromatic_tlalpeno_herb_infusion_s47",
            note="Caldo reconfortante nocturno elaborado con infusión herbal y vegetal en agua purificada de Granja El Herami (0 ml de fondo de pollo preexistente), libre de lácteos ([R2]).",
            thermo="Infusión aromática a 92°C por 8 minutos.",
            flavor="Ajo tatemado, orégano, cilantro de la granja y limón real.",
            texture="Caldo limpio, cristalino y aromático.",
            ccp="Elaborado 100% con Agua purificada de la Granja sin inventar fondo de pollo.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Tatemar el ajo en el aceite de coco neutro y verter los 960 ml de agua purificada de la granja con el orégano y la sal de mar; hervir suavemente 8 minutos.",
                "Perfumar al apagar con las ramas de cilantro de la granja y el jugo de limón real.",
            ],
        ),
        main=_course(
            title="Cazuela Suiza Gratinada de las 6 Piezas de Pollo Cocido Deshebrado (2 Muslos, 2 Piernas y 2 Alas) sobre Láminas de Calabacita en Salsa Verde de Tomate, Yogur Griego, Queso Philadelphia y Queso Manchego",
            technique="shredded_cooked_chicken_swiss_bake_s47",
            note="Escuela 1 (Inspiración Nizú): aprovechamiento exacto en UN SOLO SERVICIO de las 6 piezas anatómicas de pollo ya cocidas de alacena (2 muslos, 2 piernas y 2 alas deshebradas y doradas al sartén), complementadas para 6 comensales con salsa suiza de tomate verde, yogur griego (360 g), queso Philadelphia (120 g) y gratinado de queso manchego (160 g) sobre láminas de calabacita.",
            thermo="Dorado de la carne cocida deshebrada a 170°C y gratinado al horno a 185°C por 8 minutos.",
            flavor="Salsa suiza cremosa de tomate verde, cilantro, yogur griego y queso Philadelphia con costra dorada de manchego.",
            texture="Hebras jugosas de muslo, pierna y ala bajo gratinado fundente.",
            ccp="Agota al 100% las 6 piezas de Pollo entero ya cocidas de alacena (0 piezas de saldo) sin generar caldo nuevo.",
            archetype="heptagon_s47_pollo_cocido_cazuela_suiza",
            ingredients=[
                _ing("Pollo entero", 6, "piezas", CAT_PROT),
                _ing("Yogur griego", 360, "g", CAT_DAIRY),
                _ing("Queso manchego", 160, "g", CAT_DAIRY),
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Tomate", 240, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Deshebrar en limpio la carne de las 6 piezas anatómicas de pollo ya cocidas (2 muslos, 2 piernas y 2 alas) y dorarla ligeramente en sartén con aceite de coco neutro y láminas de calabacita.",
                "Licuar el tomate cocido con cebolla, ajo, cilantro de la granja, los 360 g de yogur griego y los 120 g de queso Philadelphia; bañar la cazuela de pollo y calabacitas, cubrir con los 160 g de queso manchego rallado y gratinar al horno.",
            ],
        ),
        side=_course(
            title="Infusión Floral Nocturna de Lavanda Francesa, Pasiflora y Limón Real (56°C) con 34Plus®",
            technique="french_lavender_passionflower_tisane_34plus_s47",
            serving_temp_c="56°C",
            note="Preparado Funcional Nocturno 1/7 (Día 1 — 15 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): tisana floral sedante de flores de lavanda francesa, pasiflora y limón real de la granja en agua purificada templada a 56°C con 34Plus®.",
            thermo="Infusión floral a 85°C por 5 minutos y templado a 56°C.",
            flavor="Notas florales de lavanda francesa y pasiflora con toque cítrico de limón real.",
            texture="Tisana limpia, cristalina y sedante a 56°C.",
            ccp="Templar a 56°C antes de disolver 34Plus® (30 g).",
            ingredients=[
                _ing("Flor de lavanda y pasiflora", 12, "g", CAT_SPICE),
                _ing("Limones", 36, "g", CAT_VEG),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar los 12 g de flor de lavanda y pasiflora en los 1,080 ml de agua purificada a 85°C durante 5 minutos y colar.",
                "Dejar templar a 56°C, añadir el jugo de limón real y disolver los 30 g de 34Plus®.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 1: LUNES 16 NOV — 🇺🇸 ESCUELA 2: BRUNCH & GRILL AMERICANO CLÁSICO (Inspiración IHOP)
    # Veg families: Desayuno (champinon) | Comida (pepino, morron, ejotes) | Cena (calabacitas)
    # =========================================================================
    d1_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.3,
        starter=_course(
            title="Copa Americana de Rubíes de Granada de la Granja a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="ihop_pomegranate_vanilla_cup_s47",
            note="Arilos de granada de la granja a la vainilla sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada a la vainilla con nueces tostadas.",
            texture="Arilos crujientes con semillas y nuez pecana.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Disponer los arilos de granada de la granja en copas frías con extracto de vainilla.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Omelette Steakhouse Americano de Huevos a la Mantequilla con Champiñones Salteados al Ajo, Cebolla y Queso Manchego Fundido",
            technique="american_steakhouse_mushroom_omelette_s47",
            note="Escuela 2 (Inspiración IHOP): omelette americano de 3 huevos por comensal cocinado en mantequilla con champiñones laminados al ajo, cebolla y queso manchego de alacena.",
            thermo="Salteado de champiñones a 175°C y cocción del omelette en mantequilla a 140°C.",
            flavor="Brunch clásico americano con champiñones dorados, mantequilla y manchego fundido.",
            texture="Omelette esponjoso con interior jugoso.",
            ccp="Cocción en sartén de hierro a baja temperatura.",
            archetype="heptagon_s47_huevo_omelette_steakhouse",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear los champiñones laminados con la cebolla y el ajo picado en la mitad de la mantequilla.",
                "Cuajar los 18 huevos batidos en el resto de la mantequilla formando omelettes, rellenar con los champiñones y el queso manchego rallado, y doblar.",
            ],
        ),
        side=_course(
            title="Iced Matcha Ceremonial con Espuma Fría de Leche de Almendra y Vainilla (6°C) con 33Plus®",
            technique="iced_ceremonial_matcha_almond_foam_33plus_s47",
            serving_temp_c="6°C",
            note="Preparado Funcional Matutino 2/7 (Día 2 — 16 Nov, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): té verde matcha ceremonial japonés batido en frío con espuma de leche de almendra sin azúcar, extracto de vainilla y 33Plus® a 6°C.",
            thermo="Emulsión en frío a 6°C (0% calor).",
            flavor="Notas vegetales umami de matcha ceremonial japonés con espuma de leche de almendra y vainilla.",
            texture="Latte frío sedoso con corona de espuma ligera.",
            ccp="Disolver el matcha ceremonial y 33Plus® (30 g) en frío.",
            ingredients=[
                _ing("Té matcha", 12, "g", CAT_SPICE),
                _ing("Leche de almendra", 600, "ml", CAT_DAIRY),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 300, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Batir enérgicamente los 12 g de té matcha ceremonial en los 300 ml de agua purificada fría hasta disolver sin grumos.",
                "Espumar en frío los 600 ml de leche de almendra con el extracto de vainilla y los 30 g de 33Plus®, y verter sobre el matcha frío a 6°C.",
            ],
        ),
    )

    d1_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Verde Americana de Pepino en Rodajas, Cilantro de la Granja, Limón Real y Vinagreta al Vino Tinto",
            technique="american_cucumber_red_wine_salad_s47",
            note="Ensalada verde obligatoria para plato denso de carne molida ([R2]), libre de mantequilla y lácteos.",
            thermo="Servicio en frío a 8°C.",
            flavor="Pepino crujiente con vinagre de vino tinto, limón real y cilantro.",
            texture="Rodajas firmes y refrescantes.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar el pepino en rodajas y disponer con hojas de cilantro de la granja.",
                "Emulsionar el vinagre de vino tinto con jugo de limón real, aceite de oliva y sal de mar, y aliñar.",
            ],
        ),
        main=_course(
            title="Philly Skillet de Carne Molida de Res al Sartén de Hierro con Tiras de Pimiento Morrón Asado, Cebolla Caramelizada y Costra de Queso Manchego",
            technique="philly_ground_beef_pepper_skillet_s47",
            note="Escuela 2 (Inspiración IHOP): salteado estilo Philly en sartén de hierro con 660 g de carne molida de res (agotando los 300 g de alacena + 360 g de mercado), pimiento morrón asado, cebolla caramelizada y queso manchego fundido.",
            thermo="Dorado en sartén de hierro a 190°C y fundido de manchego a 175°C.",
            flavor="Clásico Philly americano con pimientos asados, cebolla dulce y queso manchego.",
            texture="Carne dorada y jugosa bajo capa de queso manchego fundido.",
            ccp="Descuenta exactamente los 300 g de Carne molida de alacena (0 g saldo).",
            archetype="heptagon_s47_res_philly_skillet_molida",
            ingredients=[
                _ing("Carne molida", 660, "g", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar la carne molida de res en sartén de hierro con aceite de coco neutro, ajo, orégano, sal con ajo y pimienta negra.",
                "Incorporar las julianas de pimiento morrón y cebolla caramelizada, cubrir con el queso manchego rallado y tapar 2 minutos para fundir.",
            ],
        ),
        side=_course(
            title="Ejotes Tiernos al Vapor Salteados con Ajo Dorado, Limón Real y Aceite de Coco Neutro",
            technique="steamed_garlic_green_beans_s47",
            note="Segunda guarnición de Comida ([R4-SIDE] 2/7: ejotes) libre de mantequilla y lácteos ([R2]).",
            thermo="Vapor de 4 minutos y salteado a 165°C.",
            flavor="Ejotes al ajo dorado y limón real.",
            texture="Vainas crujientes al dente.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Ejotes", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los ejotes al vapor durante 4 minutos.",
                "Saltear en aceite de coco neutro con el ajo picado, jugo de limón real y sal de mar.",
            ],
        ),
    )

    d1_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Consomé Americano de Infusión de Apio en Brunoise, Ajo Dorado, Tomillo y Limón Real en Agua Purificada",
            technique="american_celery_thyme_infusion_broth_s47",
            note="Caldo ligero nocturno elaborado en agua purificada de Granja El Herami con 260 g de apio de alacena y 3 g de tomillo (0 ml de fondo de pollo fantasma).",
            thermo="Infusión a 92°C por 8 minutos.",
            flavor="Notas herbales de apio, tomillo y ajo dorado con limón real.",
            texture="Consomé cristalino con brunoise tierna de apio.",
            ccp="Cero lácteos ([R2]) y 100% infusión vegetal en agua purificada.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Apio", 260, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Rehogar los 260 g de apio en brunoise y el ajo en el aceite de coco neutro con el tomillo durante 2 minutos.",
                "Verter los 960 ml de agua purificada de la granja con sal de mar, hervir 8 minutos y servir con jugo de limón real.",
            ],
        ),
        main=_course(
            title="Fajitas de Pechuga de Pavo al Grill a la Mantequilla de Hierbas Finas y Ajo sobre Zoodles de Calabacita y Abanico de Aguacate Hass",
            technique="herb_butter_turkey_zoodles_grill_s47",
            note="Escuela 2 (Inspiración IHOP): agotamiento exacto de los 700 g de pechuga de pavo de alacena ($0.00 MXN), asados al grill con mantequilla de hierbas finas y ajo sobre espirales de calabacita y aguacate Hass ([R5]).",
            thermo="Asado al grill a 180°C (74°C internos) y salteado corto de zoodles a 160°C.",
            flavor="Mantequilla de hierbas finas y ajo sobre pavo jugoso, zoodles y aguacate Hass.",
            texture="Tiras suaves de pavo con cintas al dente de calabacita.",
            ccp="Agota al 100% los 700 g de Pechuga de pavo en alacena (0 g saldo) y única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s47_pavo_zoodles_mantequilla_hierbas",
            ingredients=[
                _ing("Pechuga de pavo", 700, "g", CAT_PROT),
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Hierbas finas", 6, "g", CAT_SPICE),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar los 700 g de fajitas de pechuga de pavo en la mitad de la mantequilla con ajo, hierbas finas, sal de mar y pimienta negra.",
                "Saltear los zoodles de calabacita 2 minutos con el resto de la mantequilla y jugo de limón real, montar el pavo encima y coronar con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Horchata Fría Andaluza de Almendra Fileteada, Vainilla y Agua de Azahar (8°C) con 34Plus®",
            technique="andalusian_cold_almond_orange_blossom_horchata_34plus_s47",
            serving_temp_c="8°C",
            note="Preparado Funcional Nocturno 2/7 (Día 2 — 16 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): horchata blanca andaluza en frío que agota al 100% los 100 g de almendras fileteadas de alacena ($0.00 MXN), emulsionados con agua de azahar, vainilla y 34Plus® a 8°C.",
            thermo="Emulsión en frío a 8°C (0% calor).",
            flavor="Almendra blanca y vainilla con perfume floral de agua de azahar.",
            texture="Leche de almendra sedosa y refrescante a 8°C.",
            ccp="Agota al 100% los 100 g de Almendras fileteadas en alacena (0 g saldo).",
            ingredients=[
                _ing("Almendras fileteadas", 100, "g", CAT_FAT),
                _ing("Agua de azahar", 12, "ml", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Remojar previamente y licuar en frío los 100 g de almendras fileteadas de alacena con los 900 ml de agua purificada fría hasta obtener una horchata tersa.",
                "Integrar los 12 ml de agua de azahar, el extracto de vainilla y los 30 g de 34Plus®, batir 10 segundos y servir a 8°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 2: MARTES 17 NOV — 🌴 ESCUELA 3: ALTA COCINA DEL SURESTE YUCATECO-TABASQUEÑO (Inspiración El Teapaneco)
    # Veg families: Desayuno (nopales) | Comida (lechuga, morron, acelgas) | Cena (calabacitas)
    # =========================================================================
    d2_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.4,
        starter=_course(
            title="Macerado del Sureste de Rubíes de Granada de la Granja y Canela con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="teapaneco_pomegranate_cinnamon_cup_s47",
            note="Granada de la granja sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada a la canela con nuez de la India y nuez pecana.",
            texture="Arilos jugosos con crocancia de semillas.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 160, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Perfumar los arilos de granada de la granja con la canela molida en copas frías.",
                "Añadir las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Huevos Motuleños Cetogénicos sobre Pencas de Nopal de la Granja Asadas al Comal en Costra de Queso Manchego y Recado Rojo de Achiote y Cebolla",
            technique="keto_motulenos_nopal_achiote_s47",
            note="Escuela 3 (Inspiración El Teapaneco): 3 huevos por comensal al comal sobre penca de nopal de la granja con costra dorada de queso manchego y reducción yucateca de cebolla y achiote.",
            thermo="Asado de nopal y costra de manchego a 180°C y huevos al comal a 145°C.",
            flavor="Sabor yucateco de achiote suave, cebolla asada y queso manchego dorado.",
            texture="Base firme de nopal y costra de queso con yema tierna.",
            ccp="Achiote 100% libre de capsaicina ([R1]).",
            archetype="heptagon_s47_huevo_motulenos_nopal",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Nopales", 420, "g", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Achiote", 12, "g", CAT_SPICE),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar las pencas de nopal de la granja al comal, cubrir con el queso manchego para formar costra y sofreír la cebolla con el achiote en aceite de coco neutro.",
                "Cocinar los 18 huevos al comal, montar sobre los nopales con costra de manchego, bañar con el recado de achiote y decorar con cilantro de la granja.",
            ],
        ),
        side=_course(
            title="Batido Californiano de Aguacate Hass, Hojas de Albahaca, Leche de Almendra y Limón Real (6°C) con 33Plus®",
            technique="californian_avocado_basil_almond_smoothie_33plus_s47",
            serving_temp_c="6°C",
            note="Preparado Funcional Matutino 3/7 (Día 3 — 17 Nov, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): batido cremoso en frío que utiliza la única pieza diaria de aguacate Hass ([R5]) emulsionada con hojas de albahaca, leche de almendra, limón real y 33Plus® a 6°C.",
            thermo="Emulsión en frío a 6°C (0% calor).",
            flavor="Aguacate Hass sedoso con notas aromáticas de albahaca y limón real.",
            texture="Batido aterciopelado a 6°C.",
            ccp="Única presencia diaria de aguacate ([R5]) y 33Plus® (30 g) integrado en frío.",
            ingredients=[
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Albahaca", 18, "g", CAT_VEG),
                _ing("Leche de almendra", 480, "ml", CAT_DAIRY),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Agua purificada", 240, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar en frío la pulpa del aguacate Hass con las hojas de albahaca, los 480 ml de leche de almendra, el agua purificada fría y el jugo de limón real.",
                "Integrar los 30 g de 33Plus® en el último pulso y servir a 6°C.",
            ],
        ),
    )

    d2_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Costera del Sureste de Lechuga Romana, Cilantro de la Granja, Limón Real y Aceite de Oliva VEVO",
            technique="southeast_coastal_romaine_salad_s47",
            note="Ensalada verde crujiente sin lácteos ni mantequilla ([R2]) para abrir el servicio de Salmón Tikin Xic.",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga al limón real con cilantro de la granja.",
            texture="Hojas crujientes.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las hojas de lechuga troceadas con el cilantro de la granja.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Lomo de Salmón Estilo Tikin Xic Yucateco al Sartén en Adobo Suave de Achiote, Limón Real, Orégano, Mantequilla y Juliana de Pimiento Morrón",
            technique="yucatecan_tikin_xic_salmon_skillet_s47",
            note="Escuela 3 (Inspiración El Teapaneco): lomo de salmón marinado en adobo yucateco Tikin Xic de achiote, jugo de limón real, orégano y ajo, sellado en mantequilla con juliana de pimiento morrón y cebolla.",
            thermo="Sellado en sartén a 180°C hasta 62°C internos.",
            flavor="Recado rojo yucateco Tikin Xic con mantequilla, limón real y morrón dulce.",
            texture="Lomo jugoso de salmón con pimientos tiernos.",
            ccp="Sin costra de semillas para preservar firma única [R10-DNA].",
            archetype="heptagon_s47_salmon_tikin_xic_sureste",
            ingredients=[
                _ing("Lomo de salmón", 720, "g", CAT_PROT),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Achiote", 18, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Untar los lomos de salmón con el achiote disuelto en jugo de limón real, ajo, orégano y sal de mar.",
                "Sellar en sartén con los 60 g de mantequilla junto con las julianas de pimiento morrón y cebolla.",
            ],
        ),
        side=_course(
            title="Hojas de Acelga de la Granja Salteadas al Ajo Dorado, Limón Real y Aceite de Coco Neutro",
            technique="sauteed_farm_chard_garlic_s47",
            note="Tercera guarnición de Comida ([R4-SIDE] 3/7: acelgas) libre de mantequilla y lácteos ([R2]).",
            thermo="Salteado rápido a 175°C por 3 minutos.",
            flavor="Acelgas de la granja al ajo dorado y limón real.",
            texture="Hojas sedosas y tallos tiernos.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Acelgas", 480, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo en aceite de coco neutro e incorporar las acelgas de la granja troceadas.",
                "Saltear 3 minutos y terminar con jugo de limón real y sal de mar.",
            ],
        ),
    )

    d2_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Sopa de Lima Yucateca en Infusión de Agua Purificada con Ajo Dorado, Orégano, Cilantro de la Granja y Limón Real",
            technique="yucatecan_lime_herb_water_broth_s47",
            note="Sopa de lima nocturna elaborada en infusión aromática con Agua purificada de Granja El Herami (0 ml de fondo de pollo fantasma), libre de lácteos ([R2]).",
            thermo="Infusión herbal y cítrica a 92°C por 8 minutos.",
            flavor="Perfume cítrico de limón real con orégano, ajo dorado y cilantro de la granja.",
            texture="Caldo cristalino y aromático.",
            ccp="100% infusión en Agua purificada de la Granja.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Limones", 60, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar suavemente el ajo en el aceite de coco neutro con el orégano y verter los 960 ml de agua purificada con sal de mar; hervir 8 minutos.",
                "Perfumar fuera del fuego con jugo de limón real y cilantro de la granja picado.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra Tabasqueñas al Horno en Salsa Cremosa de Yogur Griego, Cilantro de la Granja y Comino sobre Medallones de Calabacita",
            technique="tabasco_baked_tilapia_yogurt_cilantro_s47",
            note="Escuela 3 (Inspiración El Teapaneco): primer servicio de fajitas de mojarra de alacena (900 g de 2,720 g = $0.00 MXN) horneadas sobre medallones de calabacita con emulsión tabasqueña de yogur griego (440 g), cilantro de la granja y comino.",
            thermo="Horneado a 180°C por 12 minutos.",
            flavor="Pescado blanco tierno en salsa verde cremosa de yogur griego y cilantro de la granja.",
            texture="Filetes suaves de mojarra sobre calabacitas asadas.",
            ccp="El aguacate de la jornada se sirve en el batido matutino ([R5]).",
            archetype="heptagon_s47_mojarra_horno_yogur_tabasco",
            ingredients=[
                _ing("Fajitas de mojarra", 900, "g", CAT_PROT),
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Yogur griego", 440, "g", CAT_DAIRY),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer los 900 g de fajitas de mojarra sobre medallones de calabacita con aceite de coco neutro, comino y sal de mar, y hornear 12 minutos a 180°C.",
                "Emulsionar los 440 g de yogur griego con el cilantro de la granja y el jugo de limón real, y napar el pescado al salir del horno.",
            ],
        ),
        side=_course(
            title="Leche Persa Tibia de Pistache, Cardamomo Verde y Vainilla (52°C) con 34Plus®",
            technique="warm_persian_pistachio_cardamom_milk_34plus_s47",
            serving_temp_c="52°C",
            note="Preparado Funcional Nocturno 3/7 (Día 3 — 17 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): leche persa tibia de pistache (120 g = 50 g de alacena + 70 g de mercado), cardamomo verde aromático, vainilla y 34Plus® a 52°C.",
            thermo="Emulsión en licuadora con agua tibia a 52°C.",
            flavor="Pistache tostado con perfume exótico de cardamomo verde y vainilla.",
            texture="Leche esmeralda tersa y reconfortante a 52°C.",
            ccp="Descuenta los 50 g de Pistaches de alacena (0 g saldo) y licúa a 52°C con 34Plus® (30 g).",
            ingredients=[
                _ing("Pistaches", 120, "g", CAT_FAT),
                _ing("Cardamomo verde", 2, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar los 120 g de pistaches con los 960 ml de agua purificada tibia (52°C), los 2 g de cardamomo verde y el extracto de vainilla hasta obtener una leche esmeralda tersa.",
                "Incorporar los 30 g de 34Plus® y batir 10 segundos.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 3: MIÉRCOLES 18 NOV — 🇪🇸 ESCUELA 4: ASADOR CASTELLANO Y TAPAS ESPAÑOLAS
    # Veg families: Desayuno (calabacitas) | Comida (pepino, champinon, espinacas) | Cena (morron)
    # =========================================================================
    d3_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Espejo Castellano de Rubíes de Granada de la Granja al Limón Real con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="castilian_pomegranate_citrus_mirror_s47",
            note="Granada de la granja al limón real sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada al limón real con nueces.",
            texture="Arilos crujientes con nuez pecana.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Disponer los arilos de granada de la granja en platos fríos con jugo de limón real.",
                "Acompañar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Frittata Castellana al Sartén de Huevos a la Mantequilla con Medallones de Calabacita Confitada, Cebolla, Orégano y Queso Manchego",
            technique="castilian_zucchini_manchego_frittata_s47",
            note="Escuela 4 (Asador Castellano): frittata española de 3 huevos por comensal cuajada en mantequilla con calabacitas confitadas, cebolla, orégano y queso manchego fundido.",
            thermo="Confitado a 135°C y cuajado en sartén a 140°C.",
            flavor="Sabor de mesón español con calabacita tierna, mantequilla y queso manchego.",
            texture="Frittata jugosa y dorada.",
            ccp="Cuajado uniforme sin resecar.",
            archetype="heptagon_s47_huevo_frittata_castellana",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Calabacitas", 320, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Confitar las calabacitas en medias lunas y la cebolla en los 60 g de mantequilla con orégano.",
                "Verter los 18 huevos batidos con sal de mar y pimienta negra, esparcir el queso manchego rallado y cuajar a fuego lento.",
            ],
        ),
        side=_course(
            title="Infusión Tónica de Rooibos Rojo Sudafricano, Anís Estrella y Limón Real (55°C) con 33Plus®",
            technique="south_african_rooibos_star_anise_tonic_33plus_s47",
            serving_temp_c="55°C",
            note="Preparado Funcional Matutino 4/7 (Día 4 — 18 Nov, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): infusión antioxidante de rooibos rojo sudafricano, anís estrella y limón real de la granja templada a 55°C con 33Plus®.",
            thermo="Infusión a 88°C por 5 minutos y templado a 55°C.",
            flavor="Rooibos rojo amaderado con perfume especiado de anís estrella y toque cítrico de limón real.",
            texture="Infusión color ámbar rojizo limpia a 55°C.",
            ccp="Templar a 55°C antes de disolver 33Plus® (30 g).",
            ingredients=[
                _ing("Rooibos rojo", 18, "g", CAT_SPICE),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Limones", 45, "g", CAT_VEG),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar los 18 g de rooibos rojo y los 3 g de anís estrella en los 1,080 ml de agua purificada caliente durante 5 minutos y colar.",
                "Templar a 55°C, añadir el jugo de limón real de la granja y disolver los 30 g de 33Plus®.",
            ],
        ),
    )

    d3_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada del Mesón Castellano de Pepino en Láminas, Orégano, Limón Real y Aceite de Oliva VEVO",
            technique="castilian_cucumber_oregano_salad_s47",
            note="Ensalada verde crujiente sin lácteos ni mantequilla ([R2]) para abrir la Comida de la Escuela 4.",
            thermo="Servicio en frío a 8°C.",
            flavor="Pepino al orégano y limón real.",
            texture="Láminas crujientes.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar el pepino en láminas delgadas y disponer en platos fríos.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Pechuga de Pollo al Ajillo Castellano Dorada en Mantequilla con Champiñones Laminados, Romero de la Granja, Limón Real y Aguacate Hass",
            technique="castilian_garlic_butter_chicken_mushrooms_s47",
            note="Escuela 4 (Asador Castellano): fajitas de pechuga de pollo doradas al sartén en mantequilla con ajo laminado, champiñones, romero de la granja y aguacate Hass ([R5]).",
            thermo="Sellado en sartén a 180°C (74°C internos).",
            flavor="Clásico pollo al ajillo español con mantequilla, champiñones y romero.",
            texture="Pechuga jugosa con champiñones dorados y aguacate cremoso.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s47_pollo_ajillo_castellano",
            ingredients=[
                _ing("Pechuga de pollo", 660, "g", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Ajo", 5, "g", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo laminado y el romero de la granja en los 60 g de mantequilla e incorporar la pechuga de pollo y los champiñones.",
                "Terminar con jugo de limón real y servir acompañado de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Hojas de Espinaca Salteadas al Ajo Dorado, Limón Real y Aceite de Coco Neutro",
            technique="garlic_coconut_oil_spinach_side_s47",
            note="Cuarta guarnición de Comida ([R4-SIDE] 4/7: espinacas) que agota exactamente los 260 g de espinacas en alacena ($0.00 MXN compra), libre de mantequilla y lácteos ([R2]).",
            thermo="Salteado corto a 165°C por 2 minutos.",
            flavor="Espinacas tiernas al ajo y limón real.",
            texture="Hojas sedosas.",
            ccp="Agota al 100% los 260 g de Espinacas de alacena (0 g saldo, $0.00 MXN).",
            ingredients=[
                _ing("Espinacas", 260, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo laminado en el aceite de coco neutro.",
                "Incorporar los 260 g de espinacas de alacena por 2 minutos y sazonar con jugo de limón real y sal de mar.",
            ],
        ),
    )

    d3_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Sopa Castellana de Cebolla Confitada, Ajo Dorado y Romero de la Granja en Infusión de Agua Purificada",
            technique="castilian_onion_rosemary_water_soup_s47",
            note="Sopa castellana nocturna elaborada en infusión lenta de cebolla confitada, ajo y romero en agua purificada de la granja (0 ml de fondo de pollo fantasma), libre de lácteos ([R2]).",
            thermo="Confitado a 130°C e infusión a 92°C por 10 minutos.",
            flavor="Dulzor de cebolla confitada con ajo dorado y romero de la granja.",
            texture="Caldo sedoso con juliana de cebolla.",
            ccp="Cero lácteos ([R2]) y 0 ml de fondo de pollo preexistente.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Confitar la cebolla fileteada con el ajo y el romero de la granja en aceite de coco neutro durante 6 minutos.",
                "Verter los 960 ml de agua purificada y sal de mar, hervir suavemente 10 minutos y servir caliente.",
            ],
        ),
        main=_course(
            title="Cazuela Murciana al Sartén de Pimientos Morrones Asados y Atún en Emulsión Cremosa de Mayonesa al Limón, Cilantro, Comino y Queso Manchego Fundido",
            technique="murcian_roasted_pepper_tuna_skillet_s47",
            note="Escuela 4 (Asador Castellano): agotamiento exacto de los 560 g de atún en agua y de los 200 g de mayonesa de alacena ($0.00 MXN), complementados para 6 comensales con 120 g de queso manchego fundido al sartén sobre pimientos morrones asados con cilantro y comino.",
            thermo="Salteado en sartén de hierro a 170°C, ligado fuera del fuego con la mayonesa y gratinado corto de manchego.",
            flavor="Tapa española de pimientos asados con atún, cilantro, comino, emulsión de mayonesa al limón real y queso manchego fundido.",
            texture="Tiras dulces de morrón con relleno cremoso sin corte térmico.",
            ccp="Agota al 100% los 560 g de Atún en agua y los 200 g de Mayonesa de alacena (0 g saldo).",
            archetype="heptagon_s47_atun_cazuela_murciana_mayonesa",
            ingredients=[
                _ing("Atún en agua", 560, "g", CAT_PROT),
                _ing("Morrón", 3, "piezas", CAT_VEG),
                _ing("Mayonesa", 200, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar y cortar en tiras los pimientos morrones y saltearlos en sartén con el ajo, el comino y el aceite de coco neutro.",
                "Retirar un instante del fuego para integrar los 560 g de atún drenado ligados con los 200 g de mayonesa de alacena, cilantro de la granja y jugo de limón real; cubrir con los 120 g de queso manchego rallado y tapar el sartén 2 minutos para fundir.",
            ],
        ),
        side=_course(
            title="Crema Helada Mediterránea Estilo Halva de Yogur Griego, Tahini de Ajonjolí y Canela (6°C) con 34Plus®",
            technique="mediterranean_halva_tahini_yogurt_cream_34plus_s47",
            serving_temp_c="6°C",
            note="Preparado Funcional Nocturno 4/7 (Día 4 — 18 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): crema helada de cuchara inspirada en el halva mediterráneo con 480 g de yogur griego de alacena, pasta de ajonjolí (tahini), canela, vainilla y 34Plus® a 6°C.",
            thermo="Emulsión en frío a 6°C (0% calor).",
            flavor="Sésamo tostado estilo halva con canela, vainilla y acidez láctica de yogur griego.",
            texture="Crema untuosa y densa de cuchara a 6°C.",
            ccp="Integrar 34Plus® (30 g) en frío en la emulsión de yogur y tahini.",
            ingredients=[
                _ing("Yogur griego", 480, "g", CAT_DAIRY),
                _ing("Tahini de ajonjolí", 60, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Batir en frío los 480 g de yogur griego con los 60 g de tahini de ajonjolí, la canela molida y el extracto de vainilla hasta formar una crema homogénea estilo halva.",
                "Incorporar los 30 g de 34Plus®, batir suavemente y servir en copas frías a 6°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 4: JUEVES 19 NOV — 🇫🇷 ESCUELA 5: BISTRÓ FRANCÉS-EUROPEO Y ALTA PANADERÍA KETO (Inspiración Alda)
    # Veg families: Desayuno (champinon) | Comida (lechuga, ejotes, brocoli) | Cena (acelgas, calabacitas)
    # =========================================================================
    d4_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Copa Bistró de Rubíes de Granada de la Granja con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="bistro_pomegranate_nut_cup_s47",
            note="Granada de la granja sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana (distinta a las fresas del Porridge en Tiempo 3 [R4]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada de la granja con nuez de la India y nuez pecana.",
            texture="Arilos jugosos con nueces crujientes.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 80, "g", CAT_FAT),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Servir los arilos de granada de la granja en copas frías.",
                "Coronar con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        main=_course(
            title="Galette Bistró sin Harina de Huevos a la Mantequilla Rellena de Duxelles de Champiñones, Cebolla, Hierbas Finas y Queso Manchego",
            technique="bistro_mushroom_duxelles_egg_galette_s47",
            note="Escuela 5 (Bistró Europeo): galette francesa al sartén con 3 huevos por comensal, mantequilla, duxelles de champiñones, hierbas finas y los últimos 120 g de queso manchego de alacena (total semanal = 1,000 g -> 0 g saldo).",
            thermo="Cocción en sartén a 140°C.",
            flavor="Bistró parisino con mantequilla, champiñones, hierbas finas y manchego.",
            texture="Galette dorada al sartén con centro fundente.",
            ccp="Agota al 100% los 1,000 g de Queso manchego en alacena (0 g saldo).",
            archetype="heptagon_s47_huevo_galette_duxelles_bistro",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Hierbas finas", 7, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear finamente los champiñones y la cebolla en la mitad de la mantequilla con las hierbas finas.",
                "Formar las galettes en sartén con los 18 huevos batidos y el resto de la mantequilla, rellenar con la duxelles y los 120 g de queso manchego, y plegar los bordes.",
            ],
        ),
        side=_course(
            title="Porridge Frío Cetogénico (No-Oats) de Corazones de Cáñamo, Linaza Dorada, Fresas y Leche de Almendra (6°C) con 33Plus®",
            technique="keto_no_oats_hemp_flax_strawberry_porridge_33plus_s47",
            serving_temp_c="6°C",
            note="Preparado Funcional Matutino 5/7 (Día 5 — 19 Nov, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): porridge cetogénico sin cereales (No-Oats) de corazones de cáñamo y linaza dorada molida hidratados en leche de almendra con vainilla y 33Plus®, coronado con los 200 g de fresas de alacena (0 g saldo).",
            thermo="Hidratación en frío a 6°C (0% calor).",
            flavor="Porridge cremoso de cáñamo, linaza dorada y vainilla con fresas en brunoise.",
            texture="Textura de avena cetogénica cremosa de cuchara con dados de fresa.",
            ccp="Agota al 100% los 200 g de Fresas en alacena (0 g saldo, $0.00 MXN).",
            ingredients=[
                _ing("Corazones de cáñamo", 90, "g", CAT_FAT),
                _ing("Linaza dorada molida", 60, "g", CAT_FAT),
                _ing("Fresas", 200, "g", CAT_FRUIT),
                _ing("Leche de almendra", 480, "ml", CAT_DAIRY),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Hidratar en frío los 90 g de corazones de cáñamo y los 60 g de linaza dorada molida en los 480 ml de leche de almendra con el extracto de vainilla y los 30 g de 33Plus® durante 10 minutos.",
                "Servir en tazones a 6°C y coronar con los 200 g de fresas de alacena cortadas en brunoise.",
            ],
        ),
    )

    d4_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Bistró de Lechuga Romana, Vinagre de Vino Tinto, Limón Real y Aceite de Oliva VEVO",
            technique="french_bistro_red_wine_romaine_salad_s47",
            note="Ensalada verde francesa sin lácteos ni mantequilla ([R2]) para abrir el servicio de Flat Steak.",
            thermo="Servicio en frío a 8°C.",
            flavor="Vinagreta bordelesa de vino tinto y limón real sobre lechuga.",
            texture="Hojas crujientes.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga en ensaladera fría.",
                "Emulsionar el vinagre de vino tinto con el jugo de limón real, el aceite de oliva y la sal de mar.",
            ],
        ),
        main=_course(
            title="Medallones de Flat Steak al Sartén Bistró con Mantequilla de Tomillo, Cebolla Caramelizada y Ejotes Franceses",
            technique="bistro_thyme_butter_flat_steak_skillet_s47",
            note="Escuela 5 (Bistró Europeo): medallones de flat steak sellados en sartén de hierro (sin parrilla) con mantequilla de tomillo (3 g de alacena), cebolla caramelizada y ejotes tiernos.",
            thermo="Sellado en sartén a 195°C (65°C internos).",
            flavor="Mantequilla francesa al tomillo y cebolla caramelizada sobre res jugosa.",
            texture="Medallones tiernos con ejotes al dente.",
            ccp="Cocción en sartén para preservar huella única [R10-DNA].",
            archetype="heptagon_s47_res_medallones_tomillo_bistro",
            ingredients=[
                _ing("Flat steak", 660, "g", CAT_PROT),
                _ing("Ejotes", 300, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar los medallones de flat steak en sartén caliente con sal de mar y pimienta negra.",
                "Bañar con los 60 g de mantequilla fundida con el ajo, el tomillo, la cebolla caramelizada y los ejotes previamente blanqueados.",
            ],
        ),
        side=_course(
            title="Floretes de Brócoli al Vapor con Limón Real, Orégano y Aceite de Oliva VEVO",
            technique="steamed_lemon_oregano_broccoli_s47",
            note="Quinta guarnición de Comida ([R4-SIDE] 5/7: brócoli) libre de mantequilla y lácteos ([R2]).",
            thermo="Vapor a 96°C por 5 minutos.",
            flavor="Brócoli al vapor con limón real y orégano.",
            texture="Floretes firmes al dente.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Brócoli", 420, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los floretes de brócoli al vapor durante 5 minutos.",
                "Aliñar con aceite de oliva extra virgen, jugo de limón real, orégano y sal de mar.",
            ],
        ),
    )

    d4_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Consomé Bistró de Infusión de Tallos de Apio, Hojas de Acelga de la Granja, Ajo Dorado y Romero en Agua Purificada",
            technique="bistro_celery_chard_rosemary_water_consomme_s47",
            note="Caldo francés nocturno que utiliza exactamente los 200 g de apio disponibles en alacena ($0.00 MXN) con acelgas y romero de la granja en agua purificada (0 ml de fondo de pollo fantasma), libre de lácteos ([R2]).",
            thermo="Infusión a 92°C por 7 minutos.",
            flavor="Apio, acelgas tiernas y romero de la granja con ajo dorado.",
            texture="Caldo limpio con brunoise de apio y cintas de acelga.",
            ccp="Cubre al 100% los 200 g de Apio desde alacena ($0.00 MXN) y 100% infusión vegetal en Agua purificada.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Apio", 200, "g", CAT_VEG),
                _ing("Acelgas", 300, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Rehogar los 200 g de apio en brunoise con el ajo y el romero de la granja en aceite de coco neutro y verter los 960 ml de agua purificada con sal de mar; hervir 5 minutos.",
                "Incorporar las cintas de acelga de la granja por 2 minutos y servir con jugo de limón real.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra a la Grenobloise Bistró Doradas en Mantequilla de Alcaparras y Limón Real sobre Cintas de Calabacita y Aguacate Hass",
            technique="french_grenobloise_caper_tilapia_s47",
            note="Escuela 5 (Bistró Europeo): segundo servicio de fajitas de mojarra de alacena (900 g = $0.00 MXN) doradas al sartén en mantequilla noisette con 24 g de alcaparras de alacena, limón real, calabacitas y aguacate Hass ([R5]).",
            thermo="Cocción en sartén a 175°C hasta 63°C internos.",
            flavor="Clásica salsa francesa Grenobloise de mantequilla, alcaparras y limón real.",
            texture="Filetes suaves de mojarra con cintas de calabacita y aguacate.",
            ccp="Única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s47_mojarra_grenobloise_bistro",
            ingredients=[
                _ing("Fajitas de mojarra", 900, "g", CAT_PROT),
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Alcaparras", 24, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar los 900 g de fajitas de mojarra y las cintas de calabacita en la mitad de la mantequilla con sal de mar y pimienta negra.",
                "Fundir el resto de la mantequilla con las 24 g de alcaparras y el jugo de limón real, bañar el pescado y acompañar con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Crema Catalana Cetogénica Tibia Bistró de Queso Philadelphia, Anís Estrella, Albahaca y Ralladura de Limón Real (52°C) con 34Plus®",
            technique="bistro_keto_crema_catalana_philadelphia_anise_basil_34plus_s47",
            serving_temp_c="52°C",
            note="Preparado Funcional Nocturno 5/7 (Día 5 — 19 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): crema catalana cetogénica tibia emulsionada a 52°C con 120 g de queso Philadelphia de alacena ($0.00 MXN), infusión de anís estrella y hojas de albahaca de alacena, ralladura de limón real de Granja El Herami y 34Plus®.",
            thermo="Infusión aromática a 88°C y emulsión sedosa a 52°C (<= 55°C).",
            flavor="Notas mediterráneas de crema catalana al anís estrella, albahaca aromática y ralladura cítrica de limón real.",
            texture="Crema aterciopelada y reconfortante a 52°C.",
            ccp="Emplea 120 g de Queso Philadelphia de alacena (consumo pendiente total = 120+80+120 = 320 g -> 580 g saldo S48) y 34Plus® (30 g) a 52°C.",
            ingredients=[
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Albahaca", 12, "g", CAT_SPICE),
                _ing("Limones", 36, "g", CAT_VEG),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar los 3 g de anís estrella y los 12 g de hojas de albahaca en los 900 ml de agua purificada caliente por 4 minutos, colar y enfriar a 52°C; licuar con los 120 g de queso Philadelphia, la ralladura de limón real y el extracto de vainilla.",
                "Incorporar los 30 g de 34Plus®, batir 10 segundos y servir tibio a 52°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 5: VIERNES 20 NOV — 🌊 ESCUELA 6: PACÍFICO & ORIENTE (Costa Mexicana, Teppanyaki & Curry Dorado)
    # Veg families: Desayuno (nopales) | Comida (pepino, brocoli, coliflor) | Cena (morron)
    # =========================================================================
    d5_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Copa del Pacífico de Rubíes de Granada de la Granja a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="pacific_pomegranate_vanilla_cup_s47",
            note="Granada de la granja sin lácteos ([R4.6]) con semillas y nueces mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada a la vainilla con nueces.",
            texture="Arilos jugosos con semillas crujientes.",
            ccp="Cero lácteos en la entrada ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Semillas y nueces mixtas", 70, "g", CAT_FAT),
                _ing("Nuez de la India", 80, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Perfumar los arilos de granada de la granja con el extracto de vainilla.",
                "Coronar con los 70 g de semillas y nueces mixtas, los 80 g de nuez de la India y los 60 g de nuez pecana.",
            ],
        ),
        main=_course(
            title="Tamagoyaki Costero al Sartén de Huevos a la Mantequilla Relleno de Juliana de Nopal de la Granja, Cilantro y Queso Philadelphia Cremoso",
            technique="coastal_nopal_philadelphia_tamagoyaki_s47",
            note="Escuela 6 (Pacífico & Oriente): rollo japonés Tamagoyaki de 3 huevos por comensal dorado al sartén en mantequilla y relleno de juliana de nopal de la granja, cilantro y 80 g de queso Philadelphia de alacena (relevo quirúrgico de queso de cabra -> $0.00 MXN).",
            thermo="Laminado en capas en sartén a 140°C.",
            flavor="Fusión Pacífico-Japón con mantequilla, nopal asado y cremosidad fundente de queso Philadelphia.",
            texture="Rollo multicapa esponjoso con centro cremoso.",
            ccp="Relevo quirúrgico EGM: 80 g de Queso Philadelphia de alacena ($0.00 MXN compra).",
            archetype="heptagon_s47_huevo_tamagoyaki_nopal_cabra",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Nopales", 360, "g", CAT_VEG),
                _ing("Queso Philadelphia", 80, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Asar la juliana de nopal de la granja con cilantro picado.",
                "Cuajar los 18 huevos batidos en capas sucesivas en el sartén con los 60 g de mantequilla, rellenar con los nopales y los 80 g de queso Philadelphia, y enrollar estilo Tamagoyaki.",
            ],
        ),
        side=(
            _build_holiday_apple_punch_33plus_course()
            if int(target_week) == 47
            else _course(
                title="Lassi Purpúreo Probiótico de Zarzamora, Yogur Griego, Anís Estrella y Vainilla (6°C) con 33Plus®",
                technique="blackberry_star_anise_probiotic_lassi_33plus_s47",
                serving_temp_c="6°C",
                note="Preparado Funcional Matutino 6/7 (100% Inédito en Ventana de 4 Semanas [R10-DNA]): bebida probiótica tipo Lassi batida en frío con yogur griego, zarzamora antioxidante, anís estrella, vainilla y 33Plus® a 6°C.",
                thermo="Emulsión en frío a 6°C (0% calor).",
                flavor="Zarzamora vibrante con eco especiado de anís estrella y vainilla en yogur griego.",
                texture="Lassi líquido aterciopelado color púrpura a 6°C.",
                ccp="100% cubierto en alacena y 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Yogur griego", 480, "g", CAT_DAIRY),
                    _ing("Zarzamora", 180, "g", CAT_FRUIT),
                    _ing("Anís estrella", 3, "g", CAT_SPICE),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 420, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar los 3 g de anís estrella en 120 ml de agua purificada caliente por 4 minutos, colar y enfriar en hielo con los 300 ml restantes de agua purificada.",
                    "Licuar en frío los 480 g de yogur griego con los 180 g de zarzamora de alacena, el extracto de vainilla, la infusión fría de anís estrella y los 30 g de 33Plus®; servir a 6°C.",
                ],
            )
        ),
    )

    d5_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada Oriental Sunomono de Pepino en Cintas, Cilantro de la Granja, Limón Real y Aceite de Oliva VEVO",
            technique="oriental_cucumber_sunomono_salad_s47",
            note="Ensalada oriental sin lácteos ni mantequilla ([R2]) para abrir la Comida de la Escuela 6.",
            thermo="Maceración en frío a 8°C.",
            flavor="Cintas de pepino al limón real y cilantro.",
            texture="Cintas crujientes.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar el pepino en cintas longitudinales con pelador.",
                "Aliñar con jugo de limón real, cilantro de la granja picado, aceite de oliva y sal de mar.",
            ],
        ),
        main=_course(
            title="Lomo de Salmón del Pacífico al Sartén en Velouté Tailandés de Leche de Coco, Cúrcuma y Cilantro con Floretes de Brócoli y Aguacate Hass",
            technique="thai_coconut_turmeric_salmon_broccoli_s47",
            note="Escuela 6 (Pacífico & Oriente): lomo de salmón sellado al sartén (720 g de 1,470 g -> 750 g saldo S48) y bañado con 240 ml de leche de coco de alacena ($0.00 MXN), cúrcuma y cilantro sobre brócoli con aguacate Hass ([R5]).",
            thermo="Sellado a 180°C y reducción de leche de coco a 85°C.",
            flavor="Salsa tailandesa de leche de coco y cúrcuma sin picante con salmón y aguacate.",
            texture="Lomo jugoso con floretes de brócoli al dente.",
            ccp="100% cubierto en alacena y única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s47_salmon_veloute_coco_brocoli",
            ingredients=[
                _ing("Lomo de salmón", 720, "g", CAT_PROT),
                _ing("Brócoli", 360, "g", CAT_VEG),
                _ing("Leche de coco", 240, "ml", CAT_FAT),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Cúrcuma", 12, "g", CAT_SPICE),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar los lomos de salmón y los floretes de brócoli en aceite de coco neutro con el ajo y la sal de mar.",
                "Bañar con los 240 ml de leche de coco emulsionados con la cúrcuma y el cilantro de la granja, y acompañar con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Floretes de Coliflor Rostizados al Wok con Cúrcuma, Limón Real y Aceite de Oliva VEVO",
            technique="wok_turmeric_roasted_cauliflower_s47",
            note="Sexta guarnición de Comida ([R4-SIDE] 6/7: coliflor) libre de mantequilla y lácteos ([R2]).",
            thermo="Rostizado al wok a 185°C por 7 minutos.",
            flavor="Coliflor dorada a la cúrcuma, aceite de oliva y limón real.",
            texture="Floretes firmes con bordes tostados.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Coliflor", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Cúrcuma", 6, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear los floretes de coliflor en el wok caliente con cúrcuma y sal de mar.",
                "Terminar fuera del fuego con aceite de oliva extra virgen y jugo de limón real.",
            ],
        ),
    )

    d5_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Caldo Claro del Pacífico en Infusión de Agua Purificada con Ajo Dorado, Cilantro de la Granja y Limón Real",
            technique="pacific_garlic_cilantro_water_broth_s47",
            note="Caldo oriental nocturno elaborado en infusión de agua purificada de Granja El Herami con ajo dorado y cilantro (0 ml de fondo de pollo fantasma).",
            thermo="Infusión a 92°C por 7 minutos.",
            flavor="Ajo dorado, cilantro de la granja y limón real.",
            texture="Caldo diáfano y reconfortante.",
            ccp="100% infusión en Agua purificada de la Granja.",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo laminado en el aceite de coco neutro y verter los 960 ml de agua purificada con sal de mar; hervir 7 minutos.",
                "Añadir al momento de servir el cilantro de la granja y el jugo de limón real.",
            ],
        ),
        main=_course(
            title="Teppanyaki Oriental al Wok de Pechuga de Pollo de Despiece con Germinado, Pimiento Morrón, Nuez de la India Tostada y Salsa de Soya",
            technique="teppanyaki_chicken_sprouts_cashews_wok_s47",
            note="Escuela 6 (Pacífico & Oriente — Despiece Anatómico Contable EGM): cubre los 660 g de pollo mediante el despiece en cocina del Pollo entero crudo de alacena (1 pieza ~1,800 g -> 500 g de pechuga limpia sin hueso + 160 g de pulpa deshuesada de los 2 muslos = 660 g exactos, $0.00 MXN compra), reservando las 2 piernas (~220 g netos) y el huacal/rabadilla/alas para elaborar 4,500–6,300 ml de Fondo claro de pollo casero ($0.00 MXN) rumbo a la Semana 48.",
            thermo="Salteado al wok a 190°C.",
            flavor="Umami japonés de salsa de soya y ajo con crocancia de nuez de la India tostada y germinado.",
            texture="Tiras jugosas de pechuga y muslo deshuesado con vegetales crujientes.",
            ccp="Despiece anatómico de Pollo entero (1 -> 0 piezas; Pechuga de pavo intacta en 1,400 g; habilita 2 piernas ~220 g y Fondo claro de pollo 4.5–6.3 L para S48).",
            archetype="heptagon_s47_pollo_teppanyaki_nuez_india",
            ingredients=[
                _ing("Pechuga de pollo" if int(target_week) == 47 else "Pechuga de pollo", 660, "g", CAT_PROT),
                _ing("Germinado", 100, "g", CAT_VEG),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Salsa de soya", 24, "ml", CAT_SPICE),
                _ing("Ajo", 4, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Despiezar en cocina el pollo entero crudo (~1,800 g): extraer la pechuga limpia sin hueso (~500 g) y deshuesar los 2 muslos (~160 g) para obtener exactamente 660 g de fajitas; reservar en refrigeración las 2 piernas (~220 g) y destinar huacal, rabadilla, huesos y las 2 alas a la olla de fondo claro casero.",
                "Saltear los 660 g de tiras de pollo y el pimiento morrón en el wok con aceite de coco neutro y ajo; incorporar los 100 g de germinado de alacena, la salsa de soya y los 120 g de nuez de la India tostada.",
            ],
        ),
        side=_build_winter_coconut_apple_punch_34plus_course(),
    )

    # =========================================================================
    # DÍA 6: SÁBADO 21 NOV — 🇮🇹 ESCUELA 7: MARE NOSTRUM (Alta Trattoria Italiana & Islas Griegas)
    # Veg families: Desayuno (acelgas) | Comida (lechuga, champinon, calabacitas) | Cena (morron)
    # =========================================================================
    d6_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.2, 6.4,
        starter=_course(
            title="Copa Mare Nostrum de Rubíes de Granada de la Granja y Canela con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique="mare_nostrum_pomegranate_nut_cup_s47",
            note="Arilos de granada de la granja con semillas y nueces mixtas, nuez de la India y nuez pecana ($0.00 MXN), sin lácteos ([R4.6]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada de la granja a la canela con nueces.",
            texture="Arilos crujientes con semillas.",
            ccp="Cero lácteos en la entrada frutal ([R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Semillas y nueces mixtas", 70, "g", CAT_FAT),
                _ing("Nuez de la India", 80, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Disponer los arilos de granada de la granja con canela molida en copas frías.",
                "Coronar con los 70 g de semillas y nueces mixtas, 80 g de nuez de la India y 60 g de nuez pecana.",
            ],
        ),
        main=_course(
            title="Uova in Purgatorio de la Trattoria (Huevos Cuajados al Sartén en Mantequilla, Jitomate Asado, Hojas de Acelga de la Granja, Orégano y Queso Parmesano)",
            technique="trattoria_chard_parmesan_eggs_skillet_s47",
            note="Escuela 7 (Mare Nostrum): 3 huevos por comensal cuajados al sartén en mantequilla con jitomate asado de alacena, acelgas de la granja, orégano y 40 g de queso parmesano de alacena.",
            thermo="Cocción suave en sartén a 140°C (sin horno).",
            flavor="Trattoria italiana con jitomate asado, mantequilla, acelgas y queso parmesano.",
            texture="Huevos tiernos sobre cama de acelgas y jitomate.",
            ccp="100% cubierto en alacena y granja.",
            archetype="heptagon_s47_huevo_purgatorio_parmesano",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Acelgas", 360, "g", CAT_VEG),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Queso parmesano", 40, "g", CAT_DAIRY),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Ajo", 5, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear en sartén el jitomate picado, el ajo y las acelgas de la granja en los 60 g de mantequilla con orégano.",
                "Cascar los 18 huevos sobre la cama caliente en el sartén, tapar 4 minutos y espolvorear los 40 g de queso parmesano.",
            ],
        ),
        side=(
            _build_holiday_apple_punch_33plus_course()
            if 47 <= int(target_week) <= 52
            else _course(
                title="Agua Botánica Espumosa de Pulpa de Maracuyá, Hierbabuena y Limón Real (4°C) con 33Plus®",
                technique="sparkling_passionfruit_mint_botanical_water_33plus_s47",
                serving_temp_c="4°C",
                note="Preparado Funcional Matutino 7/7 (100% Inédito en Ventana de 4 Semanas [R10-DNA]): agua botánica espumosa de pulpa de maracuyá, hojas de hierbabuena y limón real de la granja batida en frío con 33Plus® a 4°C.",
                thermo="Emulsión en frío a 4°C (0% calor).",
                flavor="Acidez exótica de maracuyá con hierbabuena y limón real.",
                texture="Agua botánica ligera con espuma fina a 4°C.",
                ccp="Pulpa 100% pura y 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Pulpa de maracuyá sin azúcar", 180, "g", CAT_FRUIT),
                    _ing("Hierbabuena", 12, "g", CAT_VEG),
                    _ing("Limones", 45, "g", CAT_VEG),
                    _ing("Agua purificada", 900, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Licuar brevemente en frío los 180 g de pulpa de maracuyá sin azúcar con las hojas de hierbabuena, el jugo de limón real y los 900 ml de agua purificada helada.",
                    "Integrar los 30 g de 33Plus®, batir 5 segundos para espumar y servir a 4°C.",
                ],
            )
        ),
    )

    d6_l = _meal(
        "Comida", "14:30", 65.0, 43.0, 4.3, 6.7,
        starter=_course(
            title="Ensalada de la Trattoria de Lechuga Romana, Nuez Pecana Tostada de la Granja, Limón Real, Orégano y Aceite de Oliva VEVO",
            technique="trattoria_pecan_oregano_salad_s47",
            note="Ensalada verde italiana con nuez pecana de Granja El Herami ($0.00 MXN), libre de mantequilla y lácteos ([R2]).",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga con nuez pecana tostada, orégano y limón real.",
            texture="Hojas crujientes con nuez pecana.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las hojas de lechuga troceadas con los 60 g de nuez pecana de la granja.",
                "Aliñar con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra al Limone de la Trattoria Doradas en Mantequilla con Champiñones, Alcaparras y Aguacate Hass",
            technique="trattoria_piccata_limone_tilapia_s47",
            note="Escuela 7 (Mare Nostrum): tercer y último servicio de fajitas de mojarra que agota exactamente los 2,720 g de alacena (900+900+920 g -> 0 g saldo, $0.00 MXN), los 720 g de mantequilla (60 g × 12 -> 0 g saldo) y los 44 g de alcaparras (24+20 g -> 0 g saldo), con champiñones y aguacate Hass ([R5]).",
            thermo="Dorado al sartén en mantequilla a 175°C.",
            flavor="Piccata italiana al limón real con mantequilla, alcaparras y champiñones.",
            texture="Filetes suaves de mojarra con champiñones dorados y aguacate.",
            ccp="Agota al 100% las Fajitas de mojarra (2,720 g), la Mantequilla (720 g) y las Alcaparras (44 g) en alacena.",
            archetype="heptagon_s47_mojarra_piccata_limone",
            ingredients=[
                _ing("Fajitas de mojarra", 920, "g", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Alcaparras", 20, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 5, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar los últimos 920 g de fajitas de mojarra y los champiñones laminados en los últimos 60 g de mantequilla con el ajo.",
                "Integrar los últimos 20 g de alcaparras y el jugo de limón real, y servir con abanico de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Medallones de Calabacita Asados a la Parrilla con Romero de la Granja, Limón Real y Aceite de Oliva VEVO",
            technique="grilled_rosemary_zucchini_medallions_s47",
            note="Séptima guarnición de Comida ([R4-SIDE] 7/7: calabacitas) libre de mantequilla y lácteos ([R2]).",
            thermo="Asado a la parrilla a 185°C por 5 minutos.",
            flavor="Calabacitas asadas al romero de la granja y limón real.",
            texture="Medallones tiernos con marcas de parrilla.",
            ccp="Cero mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar las calabacitas en medallones y asar en parrilla caliente.",
                "Aliñar con aceite de oliva extra virgen, jugo de limón real, romero de la granja y sal de mar.",
            ],
        ),
    )

    d6_d = _meal(
        "Cena", "20:00", 51.0, 35.0, 3.9, 6.1,
        starter=_course(
            title="Consomé Mediterráneo de Infusión de Romero de la Granja, Ajo Dorado, Orégano y Limón Real en Agua Purificada",
            technique="mediterranean_rosemary_garlic_water_broth_s47",
            note="Caldo mediterráneo nocturno elaborado en infusión con agua purificada de Granja El Herami, romero, orégano y los últimos 5 g de ajo de alacena (total semanal = 100 g -> 0 g saldo).",
            thermo="Infusión a 92°C por 8 minutos.",
            flavor="Romero de la granja, orégano, ajo dorado y limón real.",
            texture="Consomé limpio y aromático.",
            ccp="Agota al 100% los 100 g de Ajo en alacena (0 g saldo, $0.00 MXN).",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 5, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar los últimos 5 g de ajo con el romero de la granja y el orégano en el aceite de coco neutro.",
                "Verter los 960 ml de agua purificada con sal de mar, hervir 8 minutos y terminar con jugo de limón real.",
            ],
        ),
        main=_course(
            title="Cazuela Egea al Sartén de Lomos de Sardina, Pimientos Morrones Asados, Orégano, Queso Philadelphia y Queso Parmesano",
            technique="aegean_sardine_philadelphia_pepper_skillet_s47",
            note="Escuela 7 (Mare Nostrum): cazuela mediterránea al sartén (sin horno) con 660 g de lomos de sardina para 6 comensales (1,600 g en alacena -> 940 g saldo S48), 120 g de queso Philadelphia (relevo quirúrgico EGM de queso de cabra -> consumo pendiente total 320 g y 580 g saldo S48) y los últimos 60 g de queso parmesano (total pendiente = 100 g -> 0 g saldo S48) de alacena.",
            thermo="Salteado en sartén de hierro a 170°C.",
            flavor="Sabor de las Islas Griegas con lomos de sardina, pimiento morrón asado, orégano, queso Philadelphia y parmesano.",
            texture="Lomos jugosos con pimientos tiernos y medallones cremosos de queso Philadelphia.",
            ccp="Cubre al 100% desde alacena Sardinas (660 g -> 940 g saldo), Queso Philadelphia (120 g -> 580 g saldo) y Queso parmesano (60 g -> 0 g saldo).",
            archetype="heptagon_s47_sardina_egea_cabra_sarten",
            ingredients=[
                _ing("Sardinas", 660, "g", CAT_PROT),
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Queso parmesano", 60, "g", CAT_DAIRY),
                _ing("Morrón", 3, "piezas", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar y cortar en tiras los pimientos morrones y saltearlos en sartén con aceite de coco neutro, orégano y los 660 g de lomos de sardina.",
                "Coronar en el sartén caliente con los 120 g de queso Philadelphia, los 60 g de queso parmesano y jugo de limón real.",
            ],
        ),
        side=_course(
            title="Bombones Helados Mediterráneos de Coco Rallado, Nuez Pecana, Vainilla y Aceite de Coco (6°C) con 34Plus® + Infusión Limpia de Tomillo",
            technique="chilled_coconut_pecan_bonbons_thyme_34plus_s47",
            serving_temp_c="6°C / 58°C",
            note="Preparado Funcional Nocturno 7/7 (Día 7 — 21 Nov, 0% Teína, 100% Inédito en Ventana de 4 Semanas [R10-DNA]): bombones helados mediterráneos emulsionados en frío con 120 g de coco rallado de alacena, nuez pecana tostada de la granja, 30 g de aceite de coco neutro (saldo proyectado S48 = 644 g), vainilla y 34Plus®, acompañados de infusión digestiva limpia de tomillo.",
            thermo="Moldeado en frío a 6°C (0% degradación térmica) con infusión limpia de tomillo a 58°C.",
            flavor="Bombón fundente de coco tostado, nuez pecana y vainilla con eco herbal de tomillo.",
            texture="Bocado sedoso y crujiente a 6°C acompañado de infusión cálida.",
            ccp="100% cubierto en alacena (Coco rallado 120 g; Aceite de coco 30 g -> 644 g saldo S48; Tomillo 2 g) y 34Plus® (30 g) en frío.",
            ingredients=[
                _ing("Coco rallado", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Aceite de coco", 30, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Tomillo", 2, "g", CAT_SPICE),
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Tostar ligeramente los 90 g de nuez pecana de la granja picada con los 120 g de coco rallado, emulsionar con los 30 g de aceite de coco neutro, el extracto de vainilla y los 30 g de 34Plus®, formar 12 bombones y refrigerar a 6°C.",
                "Servir los bombones helados acompañados de una infusión limpia de tomillo elaborada con los 2 g de tomillo en los 900 ml de agua purificada.",
            ],
        ),
    )

    if int(target_week) >= 51:
        # En Semanas >= 51 (Ciclo C recurrente post-S47), restaurar Pollo entero = 1 pieza cruda y límite <= 2 servicios de mojarra ([R6])
        for ing_d0 in d0_d["main"]["ingredients"]:
            if ing_d0["name"] == "Pollo entero":
                ing_d0["amount"] = 1
                ing_d0["per_guest"] = round(1.0 / 6.0, 4)
        d6_l["main"] = _course(
            title="Pechuga de Pavo al Limone de la Trattoria Dorada en Mantequilla con Champiñones, Alcaparras y Aguacate Hass",
            technique="trattoria_piccata_limone_turkey_s51",
            note="Escuela 7 (Mare Nostrum): pechuga de pavo dorada en mantequilla al limón real con champiñones, alcaparras y aguacate Hass ([R5]).",
            thermo="Dorado al sartén en mantequilla a 175°C.",
            flavor="Piccata italiana al limón real con mantequilla, alcaparras y champiñones.",
            texture="Medallones jugosos con champiñones dorados y aguacate.",
            ccp="Cumple tope proteico semanal ([R6]) y única presencia diaria de aguacate ([R5]).",
            archetype="heptagon_s51_pavo_piccata_limone",
            ingredients=[
                _ing("Pechuga de pavo", 900, "g", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 60, "g", CAT_FAT),
                _ing("Alcaparras", 20, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Ajo", 5, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar los 900 g de pechuga de pavo y los champiñones laminados en los 60 g de mantequilla con el ajo.",
                "Integrar los 20 g de alcaparras y el jugo de limón real, y servir con abanico de aguacate Hass.",
            ],
        )
        d6_l["main_dish_name"] = d6_l["main"]["title"]

    base_meals_by_school = [
        [d0_b, d0_l, d0_d],  # Escuela 1: Nizú
        [d1_b, d1_l, d1_d],  # Escuela 2: IHOP
        [d2_b, d2_l, d2_d],  # Escuela 3: El Teapaneco
        [d3_b, d3_l, d3_d],  # Escuela 4: Asador Castellano
        [d4_b, d4_l, d4_d],  # Escuela 5: Alda Bistró
        [d5_b, d5_l, d5_d],  # Escuela 6: Pacífico & Oriente
        [d6_b, d6_l, d6_d],  # Escuela 7: Mare Nostrum
    ]

    school_keys = list(SEVEN_CULINARY_SCHOOLS.keys())
    for idx, d_meta in enumerate(day_entries):
        d_obj = copy.deepcopy(d_meta)
        s_key = school_keys[idx % 7]
        d_obj["culinary_school_id"] = s_key
        d_obj["culinary_school_name"] = SEVEN_CULINARY_SCHOOLS[s_key]["name"]
        d_obj["meals"] = copy.deepcopy(base_meals_by_school[idx])
        days_out.append(d_obj)

    return days_out


def export_heptagon_exchange_pool() -> Dict[str, List[Dict[str, Any]]]:
    """
    Exporta el banco de platillos del Heptágono Culinario T.I.L.O.® (7 Escuelas)
    en el formato exacto de `window.DISH_EXCHANGE_POOL` (`starters`, `mains`, `sides`)
    para los modales interactivos '✨ Negociar Platillo' y '🎲 ¡Sorpréndeme!'.
    """
    meta = compute_week_dates(45)
    heptagon_days = _build_heptagon_cycle_a_days(meta["day_entries"], 45)
    starters: List[Dict[str, Any]] = []
    mains: List[Dict[str, Any]] = []
    sides: List[Dict[str, Any]] = []

    for d_obj in heptagon_days:
        s_name = d_obj.get("culinary_school_name", "")
        for meal in d_obj.get("meals", []):
            mtype = meal.get("meal_type", "Comida")
            st = meal.get("starter") or {}
            mn = meal.get("main") or {}
            sd = meal.get("side") or {}
            if st.get("title"):
                starters.append({
                    "name": st["title"],
                    "category": "starter",
                    "meal_type": mtype,
                    "culinary_school": s_name,
                    "macros": {"kcal": 65.0, "fat_g": 4.5, "protein_g": 2.0, "net_carbs_g": 1.5},
                    "recipe": st,
                })
            if mn.get("title"):
                mains.append({
                    "name": mn["title"],
                    "category": "main",
                    "meal_type": mtype,
                    "culinary_school": s_name,
                    "archetype": mn.get("archetype", ""),
                    "macros": {"kcal": 340.0, "fat_g": 24.0, "protein_g": 28.0, "net_carbs_g": 1.8},
                    "recipe": mn,
                })
            if sd.get("title"):
                sides.append({
                    "name": sd["title"],
                    "category": "side",
                    "meal_type": mtype,
                    "culinary_school": s_name,
                    "macros": {"kcal": 55.0, "fat_g": 3.0, "protein_g": 1.0, "net_carbs_g": 0.8},
                    "recipe": sd,
                })
    return {"starters": starters, "mains": mains, "sides": sides}


def _apply_future_heptagon_cycle_adjustments(
    days_list: List[Dict[str, Any]],
    cycle_id: str,
    target_week: int,
) -> List[Dict[str, Any]]:
    """
    Aplica para Semanas >= 48:
      1. Bancos diversos de 14 preparados funcionales (7 × 33Plus® matutinos + 7 × 34Plus® nocturnos)
         en los ciclos D (48, 52, 56...) y A (49, 53, 57...), preservando intactas S44 y S45.
      2. Excepción única autorizada (Semanas 47 a 52 inclusive): entrega 1 vez por semana del
         Ponche Navideño Clarificado de Manzana Deshidratada, Clavo de Olor, Canela Molida y Pimienta Negra (54°C) con 33Plus®
         (programado exactamente el Viernes 25 de Diciembre en Semana 52 y cada Sábado en S47–S51; 0 apariciones en S53+).
    """
    tw = int(target_week)
    CAT_SUPP = "💊 Suplementación Biotecnológica (4 Tomas Diarias)"
    CAT_SPICE = "🧂 Condimentos, Especias e Infusiones"
    CAT_FAT = "🥑 Grasas, Aceites y Semillas"
    CAT_DAIRY = "🧀 Lácteos y Quesos (Sin Gluten — Keto)"
    CAT_FRUIT = "🍓 Frutas de Bajo Índice Glucémico"
    CAT_VEG = "🥬 Hortalizas y Verduras Cetogénicas"

    if cycle_id == "D" and tw >= 48:
        morning_d = [
            _course(
                title="Espuma Barista Vegetal Fría de Coco Rallado, Canela y Vainilla (8°C) con 33Plus®",
                technique="cold_coconut_barista_foam_33plus_s48",
                serving_temp_c="8°C",
                note="Preparado funcional matutino 1/7 con espuma fría de coco rallado y 33Plus®.",
                thermo="Emulsión en frío a 8°C.",
                flavor="Coco tostado, canela y vainilla.",
                texture="Espuma aterciopelada a 8°C.",
                ccp="Integrar 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Coco rallado", 90, "g", CAT_FAT),
                    _ing("Canela molida", 3, "g", CAT_SPICE),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 900, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Licuar el coco rallado con el agua purificada fría, la canela y la vainilla.",
                    "Integrar los 30 g de 33Plus®, espumar 10 segundos y servir a 8°C.",
                ],
            ),
            _course(
                title="Tónico Botánico Frío de Flor de Jamaica, Anís Estrella y Romero de la Granja (6°C) con 33Plus®",
                technique="hibiscus_star_anise_tonic_33plus_s48",
                serving_temp_c="6°C",
                note="Preparado funcional matutino 2/7 antioxidante en frío con 33Plus®.",
                thermo="Infusión previa enfriada a 6°C.",
                flavor="Jamaica rubí con anís estrella y romero.",
                texture="Tónico cristalino a 6°C.",
                ccp="Integrar 33Plus® (30 g) a 6°C.",
                ingredients=[
                    _ing("Flor de Jamaica molida en polvo", 24, "g", CAT_SPICE),
                    _ing("Anís estrella", 3, "g", CAT_SPICE),
                    _ing("Romero", 6, "g", CAT_VEG),
                    _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar la jamaica con el anís estrella y el romero, colar y enfriar a 6°C.",
                    "Disolver los 30 g de 33Plus® en frío y servir.",
                ],
            ),
            _course(
                title="Espuma Fría Frutal de Rubíes de Granada de la Granja, Albahaca y Limón Real (6°C) con 33Plus®",
                technique="pomegranate_basil_cold_foam_33plus_s48",
                serving_temp_c="6°C",
                note="Preparado funcional matutino 3/7 aireado en frío con 33Plus®.",
                thermo="Batido en frío a 6°C.",
                flavor="Granada de la granja con hojas de albahaca.",
                texture="Espuma ligera color rubí.",
                ccp="Cero lácteos y 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Granadas", 180, "g", CAT_FRUIT),
                    _ing("Albahaca", 12, "g", CAT_SPICE),
                    _ing("Limones", 36, "g", CAT_VEG),
                    _ing("Agua purificada", 720, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Licuar brevemente los arilos de granada con la albahaca, el jugo de limón real y el agua purificada helada; colar semilla.",
                    "Emulsionar los 30 g de 33Plus® hasta espumar a 6°C.",
                ],
            ),
            _course(
                title="Copa Crocante Matutina de Semillas Mixtas, Ajonjolí Tostado y Leche de Coco (8°C) con 33Plus®",
                technique="crunchy_mixed_seeds_coconut_cup_33plus_s48",
                serving_temp_c="8°C",
                note="Preparado funcional matutino 4/7 de cuchara con semillas y 33Plus®.",
                thermo="Servicio en frío a 8°C.",
                flavor="Semillas mixtas y ajonjolí tostado en leche de coco.",
                texture="Cremoso con crocancia de semillas.",
                ccp="Integrar 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                    _ing("Ajonjolí", 30, "g", CAT_FAT),
                    _ing("Leche de coco", 150, "ml", CAT_FAT),
                    _ing("Agua purificada", 450, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Batir la leche de coco con el agua purificada fría y los 30 g de 33Plus®.",
                    "Servir en copas a 8°C coronando con las semillas mixtas y el ajonjolí tostado.",
                ],
            ),
            _course(
                title="Granita Cristalina Cítrica de Limón Real de la Granja, Albahaca y Vainilla (2°C) con 33Plus®",
                technique="citrus_basil_crystalline_granita_33plus_s48",
                serving_temp_c="2°C",
                note="Preparado funcional matutino 5/7 escarchado a 2°C con 33Plus®.",
                thermo="Escarchado en frío a 2°C.",
                flavor="Limón real de la granja y albahaca.",
                texture="Cristales finos refrescantes.",
                ccp="Integrar 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Limones", 90, "g", CAT_VEG),
                    _ing("Albahaca", 12, "g", CAT_SPICE),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 900, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Licuar el jugo de limón real con las hojas de albahaca, la vainilla y el agua helada.",
                    "Incorporar los 30 g de 33Plus® y servir escarchado a 2°C.",
                ],
            ),
            _course(
                title="Infusión Matutina de Té Chai Especiado, Clavo de Olor y Canela (54°C) con 33Plus®",
                technique="morning_chai_clove_infusion_33plus_s48",
                serving_temp_c="54°C",
                note="Preparado funcional matutino 6/7 especiado a 54°C con 33Plus®.",
                thermo="Infusión a 90°C y templado a 54°C.",
                flavor="Té chai, clavo de olor y canela.",
                texture="Infusión aromática limpia.",
                ccp="Templar a 54°C antes de disolver 33Plus® (30 g).",
                ingredients=[
                    _ing("Té chai", 12, "g", CAT_SPICE),
                    _ing("Clavo de olor", 2, "g", CAT_SPICE),
                    _ing("Canela molida", 3, "g", CAT_SPICE),
                    _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar el té chai con el clavo de olor y la canela en el agua purificada por 5 minutos y colar.",
                    "Atemperar a 54°C e integrar los 30 g de 33Plus®.",
                ],
            ),
            _course(
                title="Gelatina Matutina de Frambuesas, Romero de la Granja y Limón Real (4°C) con 33Plus®",
                technique="raspberry_rosemary_gelatin_33plus_s48",
                serving_temp_c="4°C",
                note="Preparado funcional matutino 7/7 en gel de colágeno a 4°C con 33Plus®.",
                thermo="Disolución de grenetina y templado < 40°C antes de integrar 33Plus®.",
                flavor="Frambuesas con romero de la granja.",
                texture="Gel firme a 4°C.",
                ccp="Integrar 33Plus® (30 g) por debajo de 40°C y refrigerar a 4°C.",
                ingredients=[
                    _ing("Frambuesas", 180, "g", CAT_FRUIT),
                    _ing("Grenetina", 18, "g", CAT_SPICE),
                    _ing("Romero", 4, "g", CAT_VEG),
                    _ing("Agua purificada", 720, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Hidratar y fundir la grenetina en una fracción tibia de agua infusionada con romero; licuar el resto en frío con las frambuesas.",
                    "Atemperar por debajo de 40°C, disolver los 30 g de 33Plus® y cuajar en copas a 4°C.",
                ],
            ),
        ]
        evening_d = [
            _course(
                title="Flan Frío Nocturno de Colágeno, Queso Cottage, Vainilla y Canela (6°C) con 34Plus®",
                technique="cold_collagen_cottage_flan_34plus_s48",
                serving_temp_c="6°C",
                note="Preparado funcional nocturno 1/7 (0% Teína) rico en caseína lenta con 34Plus®.",
                thermo="Cuajado en frío a 6°C.",
                flavor="Queso cottage sedoso a la vainilla y canela.",
                texture="Flan cremoso de cuchara a 6°C.",
                ccp="Integrar 34Plus® (30 g) bajo 40°C.",
                ingredients=[
                    _ing("Queso cottage", 360, "g", CAT_DAIRY),
                    _ing("Grenetina", 16, "g", CAT_SPICE),
                    _ing("Canela molida", 3, "g", CAT_SPICE),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 480, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Licuar el queso cottage hasta punto de seda con el agua purificada, la vainilla, la canela y la grenetina previamente hidratada y templada.",
                    "Integrar los 30 g de 34Plus® y refrigerar en flaneras a 6°C.",
                ],
            ),
            _course(
                title="Batido Espeso Nocturno de Queso Philadelphia, Nuez de la India Tostada, Canela y Vainilla (6°C) con 34Plus®",
                technique="keto_caffeine_free_philadelphia_cashew_smoothie_34plus_s48",
                serving_temp_c="6°C",
                note="Preparado funcional nocturno 2/7 (0% Café, 0% Teína, 0% Cacao) con 34Plus®.",
                thermo="Montaje en frío a 6°C.",
                flavor="Crema sedosa de queso Philadelphia sobre nuez de la India tostada con canela y vainilla.",
                texture="Crema aireada sobre base crujiente de nuez a 6°C.",
                ccp="0% café, 0% cacao y 34Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Queso Philadelphia", 180, "g", CAT_DAIRY),
                    _ing("Nuez de la India", 90, "g", CAT_FAT),
                    _ing("Canela molida", 4, "g", CAT_SPICE),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 300, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Tostar y picar la nuez de la India como base en 6 copas.",
                    "Batir en frío el queso Philadelphia con el agua purificada, la vainilla y los 30 g de 34Plus®; montar y perfumar con canela molida.",
                ],
            ),
            _course(
                title="Emulsión de Ajonjolí Dorado, Nuez Pecana de la Granja y Anís Estrella (52°C) con 34Plus®",
                technique="warm_sesame_pecan_anise_emulsion_34plus_s48",
                serving_temp_c="52°C",
                note="Preparado funcional nocturno 3/7 (0% Teína) tibio a 52°C con 34Plus®.",
                thermo="Emulsión tibia a 52°C.",
                flavor="Ajonjolí dorado, nuez pecana y anís estrella.",
                texture="Bebida cremosa a 52°C.",
                ccp="Templar a 52°C antes de integrar 34Plus® (30 g).",
                ingredients=[
                    _ing("Ajonjolí", 90, "g", CAT_FAT),
                    _ing("Nuez pecana", 60, "g", CAT_FAT),
                    _ing("Anís estrella", 3, "g", CAT_SPICE),
                    _ing("Agua purificada", 960, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar el anís estrella en agua purificada, colar a 52°C y licuar con el ajonjolí tostado y la nuez pecana.",
                    "Integrar los 30 g de 34Plus® y servir a 52°C.",
                ],
            ),
            _course(
                title="Velouté Dulce Nocturno de Nuez de la India, Manzanilla y Vainilla (52°C) con 34Plus®",
                technique="sweet_cashew_chamomile_veloute_34plus_s48",
                serving_temp_c="52°C",
                note="Preparado funcional nocturno 4/7 (0% Teína) sedante con manzanilla y 34Plus®.",
                thermo="Infusión de manzanilla templada a 52°C.",
                flavor="Nuez de la India sedosa con flor de manzanilla.",
                texture="Velouté tibio ligero a 52°C.",
                ccp="Templar a 52°C antes de disolver 34Plus® (30 g).",
                ingredients=[
                    _ing("Nuez de la India", 120, "g", CAT_FAT),
                    _ing("Manzanilla", 12, "g", CAT_SPICE),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 960, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar la manzanilla en el agua purificada caliente por 5 minutos, colar y enfriar a 52°C.",
                    "Licuar con la nuez de la India, la vainilla y los 30 g de 34Plus®.",
                ],
            ),
            _course(
                title="Horchata Nocturna de Coco Rallado, Almendra Fileteada y Clavo de Olor (8°C) con 34Plus®",
                technique="coconut_almond_clove_horchata_34plus_s48",
                serving_temp_c="8°C",
                note="Preparado funcional nocturno 5/7 (0% Teína) refrescante a 8°C con 34Plus®.",
                thermo="Licuado en frío a 8°C.",
                flavor="Coco rallado, almendra y clavo de olor.",
                texture="Horchata sedosa a 8°C.",
                ccp="Integrar 34Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Coco rallado", 90, "g", CAT_FAT),
                    _ing("Almendras fileteadas", 60, "g", CAT_FAT),
                    _ing("Clavo de olor", 2, "g", CAT_SPICE),
                    _ing("Agua purificada", 960, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar el clavo de olor en 150 ml de agua, colar y mezclar con el resto del agua fría; licuar con coco rallado y almendras.",
                    "Incorporar los 30 g de 34Plus® y servir a 8°C.",
                ],
            ),
            _course(
                title="Tisana Sedante Nocturna de Manzanilla, Anís Estrella y Romero de la Granja (55°C) con 34Plus®",
                technique="chamomile_anise_rosemary_night_tisane_34plus_s48",
                serving_temp_c="55°C",
                note="Preparado funcional nocturno 6/7 (0% Teína) digestivo a 55°C con 34Plus®.",
                thermo="Infusión herbal y templado a 55°C.",
                flavor="Manzanilla, anís estrella y romero.",
                texture="Infusión diáfana a 55°C.",
                ccp="Templar a 55°C antes de integrar 34Plus® (30 g).",
                ingredients=[
                    _ing("Manzanilla", 12, "g", CAT_SPICE),
                    _ing("Anís estrella", 3, "g", CAT_SPICE),
                    _ing("Romero", 6, "g", CAT_VEG),
                    _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar la manzanilla, el anís estrella y el romero en agua purificada por 5 minutos y colar.",
                    "Atemperar a 55°C y disolver los 30 g de 34Plus®.",
                ],
            ),
            _course(
                title="Lassi Nocturno Sedante de Yogur Griego, Cúrcuma y Tomillo (8°C) con 34Plus®",
                technique="night_yogurt_turmeric_thyme_lassi_34plus_s48",
                serving_temp_c="8°C",
                note="Preparado funcional nocturno 7/7 (0% Teína) probiótico con 34Plus®.",
                thermo="Batido en frío a 8°C.",
                flavor="Yogur griego, cúrcuma suave y tomillo.",
                texture="Lassi cremoso a 8°C.",
                ccp="Integrar 34Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Yogur griego", 420, "g", CAT_DAIRY),
                    _ing("Cúrcuma", 6, "g", CAT_SPICE),
                    _ing("Tomillo", 2, "g", CAT_SPICE),
                    _ing("Agua purificada", 420, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar el tomillo en 120 ml de agua, colar y enfriar; licuar con el yogur griego, la cúrcuma y el agua restante.",
                    "Integrar los 30 g de 34Plus® y servir a 8°C.",
                ],
            ),
        ]
        for idx_d in range(7):
            days_list[idx_d]["meals"][0]["side"] = copy.deepcopy(morning_d[idx_d])
            days_list[idx_d]["meals"][0]["side_dish_name"] = morning_d[idx_d]["title"]
            days_list[idx_d]["meals"][2]["side"] = copy.deepcopy(evening_d[idx_d])
            days_list[idx_d]["meals"][2]["side_dish_name"] = evening_d[idx_d]["title"]

    elif cycle_id == "A" and tw >= 49:
        morning_a = [
            _course(
                title="Néctar Prensado en Frío de Fresas, Albahaca y Limón Real (6°C) con 33Plus®",
                technique="cold_pressed_strawberry_basil_nectar_33plus_s49",
                serving_temp_c="6°C",
                note="Preparado funcional matutino 1/7 en frío con fresas, albahaca y 33Plus®.",
                thermo="Prensado y licuado en frío a 6°C.",
                flavor="Fresas, albahaca y limón real.",
                texture="Néctar sedoso en frío.",
                ccp="Integrar 33Plus® (30 g) a 6°C.",
                ingredients=[
                    _ing("Fresas", 180, "g", CAT_FRUIT),
                    _ing("Albahaca", 12, "g", CAT_SPICE),
                    _ing("Limones", 36, "g", CAT_VEG),
                    _ing("Agua purificada", 780, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Licuar en frío las fresas con las hojas de albahaca, el jugo de limón real y el agua purificada helada.",
                    "Integrar los 30 g de 33Plus® y servir a 6°C.",
                ],
            ),
            _course(
                title="Batido Matutino de Nuez Pecana de la Granja, Leche de Coco y Canela (8°C) con 33Plus®",
                technique="pecan_coconut_morning_smoothie_33plus_s49",
                serving_temp_c="8°C",
                note="Preparado funcional matutino 2/7 energético cetogénico con 33Plus®.",
                thermo="Licuado en frío a 8°C.",
                flavor="Nuez pecana tostada y leche de coco a la canela.",
                texture="Batido cremoso a 8°C.",
                ccp="Integrar 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Nuez pecana", 90, "g", CAT_FAT),
                    _ing("Leche de coco", 240, "ml", CAT_FAT),
                    _ing("Canela molida", 3, "g", CAT_SPICE),
                    _ing("Agua purificada", 540, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Licuar la nuez pecana tostada con la leche de coco fría, el agua purificada y la canela.",
                    "Integrar los 30 g de 33Plus® y servir a 8°C.",
                ],
            ),
            _course(
                title="Infusión Fría Rubí de Granada de la Granja y Anís Estrella (6°C) con 33Plus®",
                technique="pomegranate_star_anise_chilled_infusion_33plus_s49",
                serving_temp_c="6°C",
                note="Preparado funcional matutino 3/7 de infusión fría antioxidante con 33Plus®.",
                thermo="Infusión previa enfriada a 6°C.",
                flavor="Granada de la granja y anís estrella.",
                texture="Infusión cristalina con rubíes de granada a 6°C.",
                ccp="Integrar 33Plus® (30 g) a 6°C.",
                ingredients=[
                    _ing("Granadas", 180, "g", CAT_FRUIT),
                    _ing("Anís estrella", 3, "g", CAT_SPICE),
                    _ing("Agua purificada", 840, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar el anís estrella en 180 ml de agua purificada, colar y enfriar con el resto del agua helada.",
                    "Integrar los 30 g de 33Plus® en frío y servir sobre los arilos de granada a 6°C.",
                ],
            ),
            _course(
                title="Lassi Matutino de Fresas, Yogur Griego y Romero de la Granja (6°C) con 33Plus®",
                technique="strawberry_rosemary_yogurt_lassi_33plus_s49",
                serving_temp_c="6°C",
                note="Preparado funcional matutino 4/7 probiótico con 33Plus®.",
                thermo="Emulsión en frío a 6°C.",
                flavor="Fresas, yogur griego y eco herbal de romero.",
                texture="Lassi cremoso a 6°C.",
                ccp="Integrar 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Yogur griego", 420, "g", CAT_DAIRY),
                    _ing("Fresas", 180, "g", CAT_FRUIT),
                    _ing("Romero", 4, "g", CAT_VEG),
                    _ing("Agua purificada", 420, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar el romero en 100 ml de agua, colar y enfriar; licuar con el yogur griego, las fresas y el agua fría restante.",
                    "Integrar los 30 g de 33Plus® y servir a 6°C.",
                ],
            ),
            _course(
                title="Cappuccino Vegetal Matutino de Nuez de la India, Té Chai y Vainilla (52°C) con 33Plus®",
                technique="cashew_chai_morning_vegetal_cappuccino_33plus_s49",
                serving_temp_c="52°C",
                note="Preparado funcional matutino 5/7 en formato cappuccino vegetal espumoso a 52°C con 33Plus®.",
                thermo="Infusión templada y espumado a 52°C.",
                flavor="Nuez de la India cremosa con infusión de té chai y vainilla.",
                texture="Espuma aterciopelada estilo barista a 52°C.",
                ccp="Templar a 52°C antes de integrar 33Plus® (30 g).",
                ingredients=[
                    _ing("Nuez de la India", 90, "g", CAT_FAT),
                    _ing("Té chai", 10, "g", CAT_SPICE),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 900, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar el té chai en agua purificada caliente, colar y atemperar a 52°C; licuar con la nuez de la India y vainilla hasta espumar.",
                    "Integrar los 30 g de 33Plus® y servir a 52°C.",
                ],
            ),
            _course(
                title="Infusión Matutina de Flor de Jamaica, Clavo de Olor y Limón Real (54°C) con 33Plus®",
                technique="hibiscus_clove_citrus_infusion_33plus_s49",
                serving_temp_c="54°C",
                note="Preparado funcional matutino 6/7 antioxidante tibio a 54°C con 33Plus®.",
                thermo="Infusión y templado a 54°C.",
                flavor="Jamaica rubí, clavo de olor y limón real.",
                texture="Infusión limpia a 54°C.",
                ccp="Templar a 54°C antes de integrar 33Plus® (30 g).",
                ingredients=[
                    _ing("Flor de Jamaica molida en polvo", 24, "g", CAT_SPICE),
                    _ing("Clavo de olor", 2, "g", CAT_SPICE),
                    _ing("Limones", 45, "g", CAT_VEG),
                    _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar la jamaica y el clavo de olor en agua purificada, colar y atemperar a 54°C.",
                    "Añadir jugo de limón real e integrar los 30 g de 33Plus®.",
                ],
            ),
            _course(
                title="Tiramisú Keto Blanco en Copa de Pistaches, Coco Rallado y Albahaca (6°C) con 33Plus®",
                technique="white_keto_pistachio_coconut_tiramisu_33plus_s49",
                serving_temp_c="6°C",
                note="Preparado funcional matutino 7/7 de cuchara en frío con pistaches y 33Plus®.",
                thermo="Montaje en frío a 6°C.",
                flavor="Pistache tostado, crema de coco y albahaca aromática.",
                texture="Capas cremosas con crocancia de pistache a 6°C.",
                ccp="Integrar 33Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Pistaches", 50, "g", CAT_FAT),
                    _ing("Coco rallado", 60, "g", CAT_FAT),
                    _ing("Albahaca", 10, "g", CAT_SPICE),
                    _ing("Agua purificada", 540, "ml", CAT_SPICE),
                    _ing("33Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Emulsionar en frío el coco rallado con el agua purificada, las hojas de albahaca y los 30 g de 33Plus® hasta textura cremosa.",
                    "Montar en copas alternando con los pistaches tostados picados y servir a 6°C.",
                ],
            ),
        ]
        evening_a = [
            _course(
                title="Gelatina Nocturna Sedante de Manzanilla, Limón Real y Vainilla (4°C) con 34Plus®",
                technique="chamomile_vanilla_night_gelatin_34plus_s49",
                serving_temp_c="4°C",
                note="Preparado funcional nocturno 1/7 (0% Teína) en gel de colágeno con 34Plus®.",
                thermo="Cuajado a 4°C tras templar bajo 40°C.",
                flavor="Flor de manzanilla, limón real y vainilla.",
                texture="Gel suave a 4°C.",
                ccp="Integrar 34Plus® (30 g) bajo 40°C.",
                ingredients=[
                    _ing("Manzanilla", 12, "g", CAT_SPICE),
                    _ing("Grenetina", 18, "g", CAT_SPICE),
                    _ing("Limones", 36, "g", CAT_VEG),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 840, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar la manzanilla, colar, fundir la grenetina hidratada y enfriar bajo 40°C con vainilla y jugo de limón.",
                    "Disolver los 30 g de 34Plus® y refrigerar a 4°C.",
                ],
            ),
            _course(
                title="Cheesecake Deconstruido Nocturno de Queso Cottage, Almendra Fileteada y Canela (6°C) con 34Plus®",
                technique="deconstructed_cottage_almond_night_cheesecake_34plus_s49",
                serving_temp_c="6°C",
                note="Preparado funcional nocturno 2/7 (0% Teína) de caseína lenta en copa con 34Plus®.",
                thermo="Procesado en frío a 6°C.",
                flavor="Queso cottage sedoso sobre crumble de almendra tostada y canela.",
                texture="Crema espesa de cuchara con base crujiente a 6°C.",
                ccp="Integrar 34Plus® (30 g) en frío.",
                ingredients=[
                    _ing("Queso cottage", 360, "g", CAT_DAIRY),
                    _ing("Almendras fileteadas", 50, "g", CAT_FAT),
                    _ing("Canela molida", 3, "g", CAT_SPICE),
                    _ing("Agua purificada", 300, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Disponer las almendras fileteadas tostadas con canela como crumble en la base de 6 copas.",
                    "Procesar en frío el queso cottage con el agua purificada y los 30 g de 34Plus® hasta punto de seda y coronar a 6°C.",
                ],
            ),
            _course(
                title="Horchata Tibia Nocturna de Semillas Mixtas, Anís Estrella y Vainilla (52°C) con 34Plus®",
                technique="warm_mixed_seeds_anise_horchata_34plus_s49",
                serving_temp_c="52°C",
                note="Preparado funcional nocturno 3/7 (0% Teína) tibio a 52°C con 34Plus®.",
                thermo="Emulsión a 52°C.",
                flavor="Semillas mixtas con anís estrella y vainilla.",
                texture="Horchata tibia reconfortante.",
                ccp="Templar a 52°C antes de integrar 34Plus® (30 g).",
                ingredients=[
                    _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                    _ing("Anís estrella", 3, "g", CAT_SPICE),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 960, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar el anís estrella, colar a 52°C y licuar con las semillas y nueces mixtas y la vainilla.",
                    "Integrar los 30 g de 34Plus® y servir a 52°C.",
                ],
            ),
            _course(
                title="Atole Cremoso Nocturno de Queso Philadelphia, Yogur Griego y Orégano Suave (52°C) con 34Plus®",
                technique="philadelphia_yogurt_herb_night_atole_34plus_s49",
                serving_temp_c="52°C",
                note="Preparado funcional nocturno 4/7 (0% Teína) tibio y reconfortante a 52°C con 34Plus®.",
                thermo="Emulsión tibia a 52°C.",
                flavor="Queso Philadelphia y yogur griego con infusión suave de orégano.",
                texture="Atole cetogénico sedoso a 52°C.",
                ccp="Templar a 52°C antes de integrar 34Plus® (30 g).",
                ingredients=[
                    _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                    _ing("Yogur griego", 240, "g", CAT_DAIRY),
                    _ing("Orégano", 2, "g", CAT_SPICE),
                    _ing("Agua purificada", 480, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar el orégano en el agua purificada, colar y atemperar a 52°C; licuar con el queso Philadelphia y el yogur griego.",
                    "Integrar los 30 g de 34Plus® y servir a 52°C.",
                ],
            ),
            _course(
                title="Tisana Nocturna de Hojas de Albahaca, Clavo de Olor y Canela (54°C) con 34Plus®",
                technique="basil_clove_cinnamon_night_tisane_34plus_s49",
                serving_temp_c="54°C",
                note="Preparado funcional nocturno 5/7 (0% Teína) relajante a 54°C con 34Plus®.",
                thermo="Infusión herbal y templado a 54°C.",
                flavor="Albahaca aromática, clavo de olor y canela.",
                texture="Tisana limpia a 54°C.",
                ccp="Templar a 54°C antes de integrar 34Plus® (30 g).",
                ingredients=[
                    _ing("Albahaca", 12, "g", CAT_SPICE),
                    _ing("Clavo de olor", 2, "g", CAT_SPICE),
                    _ing("Canela molida", 3, "g", CAT_SPICE),
                    _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar las hojas de albahaca con el clavo de olor y la canela por 5 minutos y colar.",
                    "Atemperar a 54°C y disolver los 30 g de 34Plus®.",
                ],
            ),
            _course(
                title="Tisana Nocturna del Bosque de Romero de la Granja, Tomillo y Cúrcuma (55°C) con 34Plus®",
                technique="rosemary_thyme_turmeric_night_tisane_34plus_s49",
                serving_temp_c="55°C",
                note="Preparado funcional nocturno 6/7 (0% Teína) antiinflamatorio a 55°C con 34Plus®.",
                thermo="Infusión herbal y templado a 55°C.",
                flavor="Romero, tomillo y cúrcuma dorada.",
                texture="Infusión cálida a 55°C.",
                ccp="Templar a 55°C antes de integrar 34Plus® (30 g).",
                ingredients=[
                    _ing("Cúrcuma", 6, "g", CAT_SPICE),
                    _ing("Romero", 6, "g", CAT_VEG),
                    _ing("Tomillo", 2, "g", CAT_SPICE),
                    _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar el romero y el tomillo con la cúrcuma en agua purificada por 5 minutos y colar.",
                    "Atemperar a 55°C y disolver los 30 g de 34Plus®.",
                ],
            ),
            _course(
                title="Tisana Nocturna Mediterránea de Manzanilla, Hierbas Finas y Vainilla (54°C) con 34Plus®",
                technique="chamomile_fine_herbs_vanilla_night_tisane_34plus_s49",
                serving_temp_c="54°C",
                note="Preparado funcional nocturno 7/7 (0% Teína) sedante a 54°C con 34Plus®.",
                thermo="Infusión herbal y templado a 54°C.",
                flavor="Manzanilla, hierbas finas y vainilla.",
                texture="Infusión diáfana a 54°C.",
                ccp="Templar a 54°C antes de integrar 34Plus® (30 g).",
                ingredients=[
                    _ing("Manzanilla", 12, "g", CAT_SPICE),
                    _ing("Hierbas finas", 4, "g", CAT_SPICE),
                    _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                    _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                    _ing("34Plus®", 30, "g", CAT_SUPP),
                ],
                steps=[
                    "Infusionar la manzanilla y las hierbas finas en agua purificada por 5 minutos, colar y atemperar a 54°C.",
                    "Incorporar el extracto de vainilla y los 30 g de 34Plus®.",
                ],
            ),
        ]
        for idx_a in range(7):
            days_list[idx_a]["meals"][0]["side"] = copy.deepcopy(morning_a[idx_a])
            days_list[idx_a]["meals"][0]["side_dish_name"] = morning_a[idx_a]["title"]
            days_list[idx_a]["meals"][2]["side"] = copy.deepcopy(evening_a[idx_a])
            days_list[idx_a]["meals"][2]["side_dish_name"] = evening_a[idx_a]["title"]

    # Programación semanal del Ponche Navideño 33Plus® (1x/semana de Semana 47 a Semana 52 inclusive)
    if 48 <= tw <= 52:
        # En Semana 52 (20 al 26 de Diciembre de 2026), d_idx=5 es Viernes 25 de Diciembre (Día de Navidad)
        punch_day_idx = 5 if tw == 52 else 6
        punch_course = _build_holiday_apple_punch_33plus_course()
        days_list[punch_day_idx]["meals"][0]["side"] = punch_course
        days_list[punch_day_idx]["meals"][0]["side_dish_name"] = punch_course["title"]

    return days_list


def build_cook_mode_typed_recipe(dish_obj: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Compila cualquier `dish_obj` (`starter`, `main`, `side`) al esquema unificado de comanda
    para `👩‍🍳 Modo Cocinero` (`starter_recipe`, `main_recipe`, `side_recipe`).
    """
    if not dish_obj or not isinstance(dish_obj, dict):
        return None
    cat_map: Dict[str, List[Dict[str, Any]]] = {}
    for ing in dish_obj.get("ingredients", []):
        cat = ing.get("category", "Ingredientes")
        cat_map.setdefault(cat, [])
        amt = float(ing.get("amount", 0.0) or 0.0)
        per_person = round(amt / 6.0, 6)
        cat_map[cat].append({
            "name": ing.get("name"),
            "base_qty_per_person": per_person,
            "qty": ing.get("amount"),
            "total_qty": ing.get("amount"),
            "unit": ing.get("unit"),
            "source": "Granja El Herami" if "granja" in str(ing.get("name", "")).lower() else "Mercado Canónico",
        })
    groups = [{"category": c, "items": items} for c, items in cat_map.items()]
    return {
        "title": dish_obj.get("title"),
        "name": dish_obj.get("title"),
        "cooking_technique": dish_obj.get("technique"),
        "sensory_description": dish_obj.get("note", ""),
        "coct_reasoning": dish_obj.get("coct_reasoning", {}),
        "ingredient_groups": groups,
        "steps": dish_obj.get("steps", []),
    }


def _build_heptagon_cycle_d_days(day_entries: List[Dict[str, Any]], target_week: int) -> List[Dict[str, Any]]:
    """
    Construye los 7 días del Ciclo D bajo el Heptágono Culinario T.I.L.O.® V17.0 (Semanas 48, 52, 56+):
      - 7 Escuelas Culinarias (1 por día), 0% colisión de ADN Estructural ni Jaccard contra S45, S46, S47.
      - Calibrado al Saldo Proyectado de Cierre (`compute_projected_week_closing_stock()`):
        prioriza perecederos reales en alacena y cosecha activa de Granja El Herami ($0.00 MXN).
      - Cumple 100/100 [R1], [R2] (0% lácteos/mantequilla en entradas y guarniciones de comida; 0% aceite de oliva caliente),
        [R4/R4.6/R4-SIDE/R4-AROMA], [R5 & R12] (126 huevos exactos; >= 700 g proteína en fuertes), [R8], [R9] y [R10-DNA].
    """
    tw = int(target_week)
    days_out: List[Dict[str, Any]] = []

    # DÍA 0 (DOMINGO) — 🇲🇽 ESCUELA 1: Nizú (Mexicano de Autor)
    d0_b = _meal(
        "Desayuno", "08:30", 48.0, 34.0, 4.1, 6.2,
        starter=_course(
            title="Copa Nizú de Fresas con Nuez Pecana de la Granja, Semillas de Chía Orgánicas y Coco Rallado",
            technique=f"nizu_strawberry_pecan_chia_cup_s{tw}",
            note="Entrada matutina 100% libre de lácteos ([R2/R4.6]) con fresas de alacena, nuez pecana de la granja y semillas de chía.",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresas jugosas con nuez pecana tostada y coco rallado.",
            texture="Fruta firme con crocancia oleaginosa.",
            ccp="0% lácteos ni mantequilla en entrada ([R2/R4.6]).",
            ingredients=[
                _ing("Fresas", 240, "g", CAT_FRUIT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Semillas de chía orgánicas", 36, "g", CAT_FAT),
                _ing("Coco rallado", 36, "g", CAT_FAT),
            ],
            steps=[
                "Cortar las fresas desinfectadas en cuartos y disponerlas en copas frías.",
                "Coronar con la nuez pecana de la granja, las semillas de chía orgánicas y el coco rallado.",
            ],
        ),
        main=_course(
            title="Huevos en Cazuela Verde de Tomate Asado, Queso Cottage y Gratinado de Queso Mozzarella al Sartén",
            technique=f"nizu_roasted_tomatillo_cottage_egg_skillet_s{tw}",
            note="Escuela 1 (Mexicano de Autor): 3 huevos enteros por comensal cuajados en cazuela de tomate verde asado con queso cottage y queso mozzarella de alacena.",
            thermo="Cocción al sartén en aceite de coco neutro a 155°C.",
            flavor="Acidez suave de tomate asado fundida con queso cottage y mozzarella.",
            texture="Claras sedosas y cubierta gratinada.",
            ccp="Exactamente 18 huevos para 6 comensales ([R12]).",
            archetype=f"heptagon_s{tw}_huevo_cazuela_verde_cottage_nizu",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Tomate", 360, "g", CAT_VEG),
                _ing("Queso cottage", 360, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 180, "g", CAT_DAIRY),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Asar y triturar los tomates verdes; rehogar 3 minutos en sartén con el aceite de coco neutro y sal de mar.",
                "Incorporar el queso cottage, cascar encima los 18 huevos, cubrir con el queso mozzarella rallado y tapar hasta cuajar y fundir.",
            ],
        ),
        side=_course(
            title="Espuma Barista Vegetal Fría de Coco Rallado, Canela y Vainilla (8°C) con 33Plus®",
            technique=f"cold_coconut_barista_foam_33plus_s{tw}",
            serving_temp_c="8°C",
            note="Preparado funcional matutino 1/7 con 33Plus®.",
            thermo="Emulsión en frío a 8°C.",
            flavor="Coco rallado, canela y vainilla.",
            texture="Espuma aterciopelada a 8°C.",
            ccp="Integrar 33Plus® (30 g) en frío.",
            ingredients=[
                _ing("Coco rallado", 90, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar el coco rallado con el agua purificada fría, la canela y la vainilla.",
                "Integrar los 30 g de 33Plus® y servir a 8°C.",
            ],
        ),
    )

    d0_l = _meal(
        "Comida", "14:30", 64.0, 44.0, 4.2, 6.5,
        starter=_course(
            title="Ensalada Verde Nizú de Lechuga, Láminas de Pepino, Vinagre de Vino Tinto y Aceite de Oliva VEVO",
            technique=f"nizu_crisp_lettuce_cucumber_salad_s{tw}",
            note="Ensalada verde obligatoria para corte de res ([R2]), 100% libre de lácteos y aderezada en frío.",
            thermo="Servicio en frío a 8°C (Aceite de oliva crudo).",
            flavor="Lechuga y pepino con vinagreta de vino tinto.",
            texture="Crujiente y refrescante.",
            ccp="Aceite de oliva exclusivamente en frío ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Pepino", 300, "g", CAT_VEG),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga desinfectada y laminar el pepino en ensaladera fría.",
                "Emulsionar en frío el vinagre de vino tinto con el aceite de oliva extra virgen y sal de mar al momento de servir.",
            ],
        ),
        main=_course(
            title="Fajitas de Flat Steak Asadas al Comal Estilo Nizú con Cebolla Fileteada, Cilantro de la Granja, Limón Real y Aguacate Hass",
            technique=f"nizu_comal_seared_flat_steak_cilantro_s{tw}",
            note="Escuela 1 (Mexicano de Autor): 720 g de flat steak de alacena sellados al comal en aceite de coco neutro con cebolla, cilantro de la granja y aguacate Hass ([R5]).",
            thermo="Sellado al comal a 195°C con aceite de coco neutro ([R2]).",
            flavor="Res jugosa al comal con cilantro de la granja, limón real y aguacate.",
            texture="Tiras tiernas de corte fino con aguacate cremoso.",
            ccp="Única presencia diaria de aguacate ([R5]) y >= 120 g/comensal.",
            archetype=f"heptagon_s{tw}_res_comal_cilantro_nizu",
            ingredients=[
                _ing("Flat steak", 720, "g", CAT_PROT),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Asar las tiras de flat steak y la cebolla fileteada en comal caliente con el aceite de coco neutro, sal de mar y pimienta negra.",
                "Retirar del fuego, perfumar con el cilantro de la granja y el jugo de limón real, y emplatar con abanico de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Láminas de Calabacita al Vapor Aliñadas en Frío con Aceite de Oliva VEVO y Ajonjolí Tostado",
            technique=f"steamed_zucchini_ribbons_cold_olive_sesame_s{tw}",
            note="Guarnición vegetal 1/7 ([R4-SIDE]: calabacitas), 0% lácteos y aceite de oliva aplicado fuera del fuego ([R2]).",
            thermo="Vapor a 96°C y aliño en frío fuera del fuego.",
            flavor="Calabacitas tiernas con aceite de oliva crudo y ajonjolí.",
            texture="Al dente con sésamo crujiente.",
            ccp="0% mantequilla ni calor sobre el aceite de oliva ([R2]).",
            ingredients=[
                _ing("Calabacitas", 420, "g", CAT_VEG),
                _ing("Ajonjolí", 30, "g", CAT_FAT),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer las láminas de calabacita al vapor durante 4 minutos.",
                "Retirar fuera del fuego y aliñar en frío con el aceite de oliva extra virgen, el ajonjolí tostado y sal de mar.",
            ],
        ),
    )

    d0_d = _meal(
        "Cena", "20:00", 50.0, 36.0, 3.8, 6.0,
        starter=_course(
            title="Consomé Claro de Acelgas de la Granja y Ajo Dorado en Agua Purificada",
            technique=f"clear_chard_garlic_broth_coconut_oil_s{tw}",
            note="Entrada nocturna ligera 100% libre de lácteos y elaborada con aceite de coco neutro ([R2]).",
            thermo="Infusión a 92°C con aceite de coco neutro.",
            flavor="Acelgas tiernas de la granja y ajo dorado.",
            texture="Caldo diáfano reconfortante.",
            ccp="0% aceite de oliva en caldo hervido ([R2]).",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Acelgas", 240, "g", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar suavemente el ajo laminado en el aceite de coco neutro y verter el agua purificada con sal de mar.",
                "Incorporar las cintas de acelga de la granja y hervir 4 minutos antes de servir.",
            ],
        ),
        main=_course(
            title="Medallones de Pechuga de Pavo en Salsa Blanca de Nuez de la India, Champiñones y Queso Cottage al Sartén",
            technique=f"nizu_white_cashew_cottage_turkey_skillet_s{tw}",
            note="Escuela 1 (Mexicano de Autor): 700 g de pechuga de pavo de alacena en salsa sedosa estilo pipián blanco de nuez de la India y queso cottage con champiñones.",
            thermo="Sellado suave a 165°C en aceite de coco neutro.",
            flavor="Nuez de la India tostada, queso cottage cremoso y champiñones.",
            texture="Pavo jugoso bañado en emulsión blanca.",
            ccp="Proteína circadiana nocturna >= 116 g/comensal ([R6/R12]).",
            archetype=f"heptagon_s{tw}_pavo_pipian_blanco_cottage_nizu",
            ingredients=[
                _ing("Pechuga de pavo", 700, "g", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Queso cottage", 300, "g", CAT_DAIRY),
                _ing("Nuez de la India", 90, "g", CAT_FAT),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar los medallones de pechuga de pavo y los champiñones laminados en sartén con el aceite de coco neutro, sal con ajo y pimienta negra.",
                "Licuar el queso cottage con la nuez de la India y 120 ml de agua tibia; verter sobre el pavo para napar 2 minutos a fuego suave.",
            ],
        ),
        side=_course(
            title="Flan Frío Nocturno de Colágeno, Queso Cottage, Vainilla y Canela (6°C) con 34Plus®",
            technique=f"cold_collagen_cottage_flan_34plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional nocturno 1/7 (0% Teína, 0% Cacao) con 34Plus®.",
            thermo="Cuajado en frío a 6°C.",
            flavor="Queso cottage a la vainilla y canela.",
            texture="Flan sedoso a 6°C.",
            ccp="Integrar 34Plus® (30 g) bajo 40°C.",
            ingredients=[
                _ing("Queso cottage", 360, "g", CAT_DAIRY),
                _ing("Grenetina", 16, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 480, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar el queso cottage con el agua purificada, la vainilla, la canela y la grenetina hidratada y templada.",
                "Integrar los 30 g de 34Plus® y refrigerar a 6°C.",
            ],
        ),
    )

    # DÍA 1 (LUNES) — 🇺🇸 ESCUELA 2: IHOP (Brunch & Grill Americano)
    d1_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.0, 6.1,
        starter=_course(
            title="Copa Americana de Rubíes de Granada de la Granja con Nuez Pecana, Semillas Mixtas y Almendras Fileteadas",
            technique=f"american_pomegranate_pecan_seed_cup_s{tw}",
            note="Segunda fruta matutina distinta ([R4.6]: granadas), 100% libre de lácteos.",
            thermo="Servicio en frío a 6°C.",
            flavor="Arilos de granada de la granja con nuez pecana y almendra.",
            texture="Jugoso y crujiente.",
            ccp="0% lácteos en entrada ([R2/R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Semillas y nueces mixtas", 60, "g", CAT_FAT),
                _ing("Almendras fileteadas", 36, "g", CAT_FAT),
            ],
            steps=[
                "Disponer los arilos de granada de la granja en tazones fríos.",
                "Acompañar con la nuez pecana, las semillas y nueces mixtas y las almendras fileteadas.",
            ],
        ),
        main=_course(
            title="Skillet Brunch Americano de Huevos Cremosísimos a la Mantequilla con Pimiento Morrón, Queso Cottage y Queso Mozzarella",
            technique=f"american_bell_pepper_mozzarella_egg_skillet_s{tw}",
            note="Escuela 2 (Brunch Americano): 18 huevos al skillet de hierro con pimiento morrón de alacena, queso cottage y queso mozzarella fundido.",
            thermo="Cocción suave en skillet a 145°C.",
            flavor="Mantequilla dorada, pimiento morrón dulce y doble queso suave.",
            texture="Huevos tiernos con hebras de mozzarella.",
            ccp="Exactamente 18 huevos para 6 comensales ([R12]).",
            archetype=f"heptagon_s{tw}_huevo_skillet_morron_mozzarella_ihop",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Morrón", 1, "piezas", CAT_VEG),
                _ing("Queso cottage", 360, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 180, "g", CAT_DAIRY),
                _ing("Mantequilla", 45, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear el pimiento morrón en brunoise en el skillet con la mantequilla.",
                "Incorporar los 18 huevos batidos con el queso cottage, sal y pimienta; coronar con el queso mozzarella hasta fundir.",
            ],
        ),
        side=_course(
            title="Tónico Botánico Frío de Flor de Jamaica, Anís Estrella y Romero de la Granja (6°C) con 33Plus®",
            technique=f"hibiscus_star_anise_tonic_33plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional matutino 2/7 con 33Plus®.",
            thermo="Infusión enfriada a 6°C.",
            flavor="Jamaica, anís estrella y romero.",
            texture="Tónico frío a 6°C.",
            ccp="Integrar 33Plus® (30 g) a 6°C.",
            ingredients=[
                _ing("Flor de Jamaica molida en polvo", 24, "g", CAT_SPICE),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar la jamaica con el anís estrella y el romero, colar y enfriar a 6°C.",
                "Disolver los 30 g de 33Plus® en frío.",
            ],
        ),
    )

    d1_l = _meal(
        "Comida", "14:30", 65.0, 44.0, 4.1, 6.3,
        starter=_course(
            title="Ensalada Verde House Grill de Lechuga, Germinado, Limón Real y Aceite de Oliva VEVO",
            technique=f"house_grill_lettuce_sprouts_salad_s{tw}",
            note="Ensalada verde obligatoria para res molida ([R2]), 0% lácteos y aderezo en frío.",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga crujiente y germinado al limón real.",
            texture="Hojas ligeras y brotes tiernos.",
            ccp="0% mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Germinado", 180, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las hojas de lechuga troceadas y el germinado desinfectado en ensaladera fría.",
                "Aliñar en frío con jugo de limón real, aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Chopped Steakhouse Medallions de Carne Molida de Res a la Plancha con Cebolla Dorada, Crema Ácida y Queso Manchego",
            technique=f"steakhouse_chopped_beef_sour_cream_manchego_s{tw}",
            note="Escuela 2 (Grill Americano): 720 g de carne molida de res sellada a la plancha en aceite de coco neutro con cebolla dorada, crema ácida y queso manchego de alacena.",
            thermo="Sellado a la plancha a 190°C con aceite de coco neutro.",
            flavor="Res dorada estilo steakhouse con crema ácida y manchego fundido.",
            texture="Medallones jugosos con cobertura cremosa.",
            ccp=">= 120 g de res por comensal y 0% aceite de oliva caliente ([R2/R12]).",
            archetype=f"heptagon_s{tw}_res_chopped_steak_crema_ihop",
            ingredients=[
                _ing("Carne molida", 720, "g", CAT_PROT),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Crema ácida", 180, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Formar 6 medallones gruesos con los 720 g de carne molida y sal con ajo; sellar en plancha caliente con el aceite de coco neutro junto con la cebolla en aros.",
                "Cubrir con el queso manchego rallado para fundir 1 minuto y servir coronando con la crema ácida.",
            ],
        ),
        side=_course(
            title="Floretes de Brócoli al Vapor Aliñados en Frío con Aceite de Oliva VEVO y Nuez Pecana de la Granja",
            technique=f"steamed_broccoli_cold_olive_pecan_s{tw}",
            note="Guarnición vegetal 2/7 ([R4-SIDE]: brócoli), 0% lácteos y aceite de oliva crudo fuera del fuego ([R2]).",
            thermo="Vapor a 96°C y aliño en frío.",
            flavor="Brócoli tierno con nuez pecana de la granja y aceite de oliva.",
            texture="Floretes al dente con nuez tostada.",
            ccp="0% calor sobre el aceite de oliva ([R2]).",
            ingredients=[
                _ing("Brócoli", 360, "g", CAT_VEG),
                _ing("Nuez pecana", 48, "g", CAT_FAT),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los floretes de brócoli al vapor durante 5 minutos.",
                "Retirar fuera del fuego y aliñar en frío con aceite de oliva extra virgen, nuez pecana troceada y sal de mar.",
            ],
        ),
    )

    d1_d = _meal(
        "Cena", "20:00", 50.0, 37.0, 3.7, 5.9,
        starter=_course(
            title="Consomé Americano de Calabacitas en Dados Tiernos y Orégano en Agua Purificada",
            technique=f"american_zucchini_oregano_clear_broth_s{tw}",
            note="Consomé nocturno sin lácteos cocinado con aceite de coco neutro ([R2]).",
            thermo="Hervor suave a 92°C con aceite de coco.",
            flavor="Calabacitas tiernas y toque único diario de orégano ([R4-AROMA]).",
            texture="Caldo ligero con dados suaves de calabacita.",
            ccp="Orégano 1/1 en el día ([R4-AROMA]).",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Calabacitas", 240, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear brevemente las calabacitas en dados en el aceite de coco neutro con el orégano.",
                "Verter el agua purificada con sal de mar y hervir 5 minutos.",
            ],
        ),
        main=_course(
            title="Tuna Melt Cetogénico al Horno de Atún Drenado con Apio, Mayonesa, Queso Cottage y Gratinado de Queso Mozzarella",
            technique=f"keto_baked_tuna_melt_celery_mozzarella_s{tw}",
            note="Escuela 2 (Diner Americano): 700 g de atún en agua de alacena ligados con apio crujiente, mayonesa y queso cottage bajo capa dorada de queso mozzarella.",
            thermo="Gratinado al horno a 185°C por 8 minutos.",
            flavor="Clásico tuna melt americano sin pan, rico en proteína magra y lácteos suaves.",
            texture="Base cremosa con tallos de apio y costra fundente.",
            ccp="Aprovecha alacena viva de Atún en agua, Apio, Cottage y Mozzarella.",
            archetype=f"heptagon_s{tw}_atun_melt_apio_mozzarella_ihop",
            ingredients=[
                _ing("Atún en agua", 700, "g", CAT_PROT),
                _ing("Apio", 180, "g", CAT_VEG),
                _ing("Mayonesa", 120, "g", CAT_FAT),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 180, "g", CAT_DAIRY),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Mezclar los 700 g de atún perfectamente drenado con el apio en brunoise, la mayonesa, el queso cottage y la pimienta negra.",
                "Disponer en cazuelas individuales, cubrir con el queso mozzarella rallado y gratinar 8 minutos a 185°C.",
            ],
        ),
        side=_course(
            title="Batido Espeso Nocturno de Queso Philadelphia, Nuez de la India Tostada, Canela y Vainilla (6°C) con 34Plus®",
            technique=f"keto_caffeine_free_philadelphia_cashew_smoothie_34plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional nocturno 2/7 (0% Café, 0% Teína, 0% Cacao) con 34Plus®.",
            thermo="Montaje en frío a 6°C.",
            flavor="Queso Philadelphia con nuez de la India tostada, canela y vainilla.",
            texture="Crema aireada sobre base de nuez.",
            ccp="0% cacao y 34Plus® (30 g) en frío ([R8]).",
            ingredients=[
                _ing("Queso Philadelphia", 180, "g", CAT_DAIRY),
                _ing("Nuez de la India", 90, "g", CAT_FAT),
                _ing("Canela molida", 4, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 300, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Tostar y picar la nuez de la India como base en 6 copas.",
                "Batir en frío el queso Philadelphia con el agua purificada, la vainilla y los 30 g de 34Plus®; servir perfumando con canela molida.",
            ],
        ),
    )

    # DÍA 2 (MARTES) — 🌴 ESCUELA 3: El Teapaneco (Sureste Yucateco-Tabasqueño)
    d2_b = _meal(
        "Desayuno", "08:30", 48.5, 34.0, 4.1, 6.3,
        starter=_course(
            title="Copa del Sureste de Zarzamoras con Nuez Pecana de la Granja, Semillas de Chía Orgánicas y Nuez de la India",
            technique=f"southeast_blackberry_pecan_chia_cup_s{tw}",
            note="Tercera fruta matutina distinta ([R4.6]: zarzamora), 0% lácteos y distinta a la granada del Tiempo 3 ([R4]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Zarzamoras de alacena con nuez pecana de la granja.",
            texture="Fruta entera con semillas y nueces.",
            ccp="0% lácteos en entrada ([R2/R4.6]).",
            ingredients=[
                _ing("Zarzamora", 240, "g", CAT_FRUIT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Semillas de chía orgánicas", 36, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
            ],
            steps=[
                "Servir las zarzamoras desinfectadas en copas frías.",
                "Coronar con la nuez pecana de la granja, las semillas de chía orgánicas y la nuez de la India.",
            ],
        ),
        main=_course(
            title="Huevos Tabasqueños al Sartén sobre Hojas de Acelga de la Granja, Crema Ácida y Queso Mozzarella",
            technique=f"tabasco_chard_sour_cream_egg_skillet_s{tw}",
            note="Escuela 3 (Sureste): 18 huevos cuajados al sartén sobre cama de acelgas de la granja salteadas en aceite de coco con crema ácida y queso mozzarella.",
            thermo="Cocción al sartén a 150°C con aceite de coco neutro.",
            flavor="Acelgas de la granja con crema ácida y queso fundido.",
            texture="Yemas tiernas sobre hojas sedosas.",
            ccp="Exactamente 18 huevos para 6 comensales ([R12]).",
            archetype=f"heptagon_s{tw}_huevo_sarten_acelga_sureste",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Acelgas", 240, "g", CAT_VEG),
                _ing("Crema ácida", 180, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 180, "g", CAT_DAIRY),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear las acelgas de la granja troceadas en el aceite de coco neutro con sal de mar y pimienta negra.",
                "Cascar los 18 huevos en el sartén sobre la cama verde, distribuir la crema ácida y el queso mozzarella, y tapar hasta fundir.",
            ],
        ),
        side=_course(
            title="Espuma Fría Frutal de Rubíes de Granada de la Granja, Albahaca y Limón Real (6°C) con 33Plus®",
            technique=f"pomegranate_basil_cold_foam_33plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional matutino 3/7 con 33Plus®.",
            thermo="Batido en frío a 6°C.",
            flavor="Granada de la granja, albahaca y limón real.",
            texture="Espuma ligera color rubí.",
            ccp="Integrar 33Plus® (30 g) en frío.",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Albahaca", 12, "g", CAT_SPICE),
                _ing("Limones", 36, "g", CAT_VEG),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar brevemente los arilos de granada con la albahaca, el jugo de limón real y el agua helada; colar semilla.",
                "Emulsionar los 30 g de 33Plus® hasta espumar a 6°C.",
            ],
        ),
    )

    d2_l = _meal(
        "Comida", "14:30", 63.0, 44.0, 4.2, 6.6,
        starter=_course(
            title="Caldo Claro del Sureste de Jitomate Asado y Ajo Dorado en Agua Purificada",
            technique=f"southeast_roasted_tomato_garlic_broth_s{tw}",
            note="Caldo claro de apertura elaborado con aceite de coco neutro y 0% lácteos ([R2]).",
            thermo="Infusión a 92°C con aceite de coco neutro.",
            flavor="Jitomate asado y ajo dorado.",
            texture="Caldo limpio reconfortante.",
            ccp="0% aceite de oliva en caldo caliente ([R2]).",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Jitomate", 2, "piezas", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar los jitomates y el ajo, licuar y sofreír 2 minutos en el aceite de coco neutro.",
                "Verter el agua purificada con sal de mar y hervir 5 minutos.",
            ],
        ),
        main=_course(
            title="Lomo de Salmón Sellado en Aceite de Coco sobre Cama de Calabacitas Tiernas en Velouté de Queso Philadelphia y Romero",
            technique=f"seared_salmon_philadelphia_rosemary_zucchini_s{tw}",
            note="Escuela 3 (Sureste Costero): agota los 750 g de lomo de salmón de alacena en horario diurno circadiano (125 g/comensal) con queso Philadelphia y calabacitas.",
            thermo="Sellado en sartén a 175°C con aceite de coco neutro.",
            flavor="Salmón rico en omega-3 con crema suave de Philadelphia y romero de la granja.",
            texture="Piel crujiente y centro jugoso sobre cintas de calabacita.",
            ccp="750 g de Lomo de salmón cubiertos al 100% por saldo proyectado S47.",
            archetype=f"heptagon_s{tw}_salmon_veloute_philadelphia_romero",
            ingredients=[
                _ing("Lomo de salmón", 750, "g", CAT_PROT),
                _ing("Calabacitas", 300, "g", CAT_VEG),
                _ing("Queso Philadelphia", 150, "g", CAT_DAIRY),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar los 750 g de lomo de salmón y las cintas de calabacita en sartén con el aceite de coco neutro, romero de la granja, sal y pimienta.",
                "Fundir el queso Philadelphia con 90 ml de agua caliente para formar una velouté ligera y servir bajo el salmón.",
            ],
        ),
        side=_course(
            title="Pencas de Nopal de la Granja Asadas al Comal en Aceite de Coco Neutro y Cilantro",
            technique=f"comal_grilled_cactus_cilantro_coconut_s{tw}",
            note="Guarnición vegetal 3/7 ([R4-SIDE]: nopales) a costo $0.00 MXN desde Granja El Herami, 0% lácteos ([R2]).",
            thermo="Asado al comal a 185°C con aceite de coco neutro.",
            flavor="Nopal tierno asado con cilantro de la granja.",
            texture="Firme y jugoso sin baba.",
            ccp="Cocción caliente con aceite de coco neutro ([R2]).",
            ingredients=[
                _ing("Nopales", 420, "g", CAT_VEG),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar las pencas de nopal de la granja en comal caliente con el aceite de coco neutro y sal de mar.",
                "Cortar en bastones y espolvorear cilantro de la granja picado.",
            ],
        ),
    )

    d2_d = _meal(
        "Cena", "20:00", 52.0, 38.0, 3.8, 5.8,
        starter=_course(
            title="Carpaccio Frío de Pepino en Medias Lunas con Ajonjolí Tostado, Vinagre de Vino Tinto y Aceite de Oliva VEVO",
            technique=f"cold_cucumber_sesame_vinaigrette_starter_s{tw}",
            note="Entrada fría sin lácteos con aceite de oliva crudo ([R2]).",
            thermo="Servicio en frío a 8°C.",
            flavor="Pepino refrescante con sésamo tostado y vinagre de vino tinto.",
            texture="Láminas crujientes.",
            ccp="0% lácteos y aceite de oliva en frío ([R2]).",
            ingredients=[
                _ing("Pepino", 300, "g", CAT_VEG),
                _ing("Ajonjolí", 30, "g", CAT_FAT),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar el pepino en medias lunas finas y enfriar.",
                "Aliñar en frío con el vinagre de vino tinto, el aceite de oliva extra virgen, el ajonjolí tostado y sal de mar.",
            ],
        ),
        main=_course(
            title="Piernas de Pollo Braseadas al Achiote Yucateco Suave, Orégano y Limón Real con Cebolla Asada y Aguacate Hass",
            technique=f"yucatecan_achiote_braised_chicken_legs_s{tw}",
            note="Escuela 3 (Sureste): proteína blanca nocturna circadiana ([R6]) que aprovecha las piernas de pollo del despiece anatómico EGM completando 720 g totales con achiote suave y aguacate Hass ([R5]).",
            thermo="Braseado tapado a 170°C en aceite de coco neutro.",
            flavor="Achiote yucateco suave, limón real y orégano sin irritantes.",
            texture="Carne melosa con cebolla asada y aguacate.",
            ccp="Aprovecha los 220 g de Piernas de pollo del despiece EGM + diferencial limpio en #v-shop.",
            archetype=f"heptagon_s{tw}_pollo_pibil_achiote_teapaneco",
            ingredients=[
                _ing("Piernas de pollo", 720, "g", CAT_PROT),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Achiote", 18, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Marinar las piernas de pollo con el achiote disuelto en jugo de limón real, orégano y sal de mar.",
                "Sellar con la cebolla fileteada en el aceite de coco neutro, brasear tapado hasta suavizar y emplatar con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Emulsión de Ajonjolí Dorado, Nuez Pecana de la Granja y Anís Estrella (52°C) con 34Plus®",
            technique=f"warm_sesame_pecan_anise_emulsion_34plus_s{tw}",
            serving_temp_c="52°C",
            note="Preparado funcional nocturno 3/7 (0% Teína, 0% Cacao) a 52°C con 34Plus®.",
            thermo="Emulsión tibia a 52°C.",
            flavor="Ajonjolí dorado, nuez pecana y anís estrella.",
            texture="Bebida cremosa a 52°C.",
            ccp="Templar a 52°C antes de integrar 34Plus® (30 g).",
            ingredients=[
                _ing("Ajonjolí", 90, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar el anís estrella en agua purificada, colar a 52°C y licuar con el ajonjolí y la nuez pecana.",
                "Integrar los 30 g de 34Plus® y servir a 52°C.",
            ],
        ),
    )

    # DÍA 3 (MIÉRCOLES) — 🇪🇸 ESCUELA 4: Asador Castellano (Tapas y Cazuelas)
    d3_b = _meal(
        "Desayuno", "08:30", 48.0, 34.0, 4.0, 6.0,
        starter=_course(
            title="Copa Castellana de Fresas con Nuez Pecana de la Granja, Semillas Mixtas y Ajonjolí Tostado",
            technique=f"castilian_strawberry_pecan_sesame_cup_s{tw}",
            note="Entrada matutina de fresas sin lácteos ([R2/R4.6]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresas con nuez pecana y ajonjolí.",
            texture="Jugoso y crocante.",
            ccp="0% lácteos en entrada ([R2/R4.6]).",
            ingredients=[
                _ing("Fresas", 240, "g", CAT_FRUIT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Semillas y nueces mixtas", 60, "g", CAT_FAT),
                _ing("Ajonjolí", 30, "g", CAT_FAT),
            ],
            steps=[
                "Disponer las fresas cortadas en copas frías.",
                "Espolvorear la nuez pecana de la granja, las semillas mixtas y el ajonjolí tostado.",
            ],
        ),
        main=_course(
            title="Tortilla Abierta Castellana de Huevos al Comal con Tiras de Pimiento Morrón Asado, Queso Cottage y Hierbas Finas",
            technique=f"castilian_open_omelette_pepper_cottage_s{tw}",
            note="Escuela 4 (Asador Español): 18 huevos cuajados en tortilla abierta al comal con aceite de coco neutro, pimiento morrón asado, queso cottage y hierbas finas.",
            thermo="Cocción suave al comal a 145°C en aceite de coco neutro.",
            flavor="Pimiento morrón asado, hierbas finas y cremosidad de cottage.",
            texture="Tortilla jugosa estilo taberna madrileña.",
            ccp="Exactamente 18 huevos para 6 comensales ([R12]).",
            archetype=f"heptagon_s{tw}_huevo_tortilla_abierta_morron_castellano",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Morrón", 1, "piezas", CAT_VEG),
                _ing("Queso cottage", 360, "g", CAT_DAIRY),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Hierbas finas", 4, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Asar y cortar en tiras el pimiento morrón; saltear 2 minutos en el aceite de coco neutro con las hierbas finas.",
                "Verter los 18 huevos batidos con el queso cottage, sal y pimienta en comal amplio hasta cuajar jugoso.",
            ],
        ),
        side=_course(
            title="Copa Crocante Matutina de Semillas Mixtas, Ajonjolí Tostado y Leche de Coco (8°C) con 33Plus®",
            technique=f"crunchy_mixed_seeds_coconut_cup_33plus_s{tw}",
            serving_temp_c="8°C",
            note="Preparado funcional matutino 4/7 con 150 ml de leche de coco de alacena y 33Plus®.",
            thermo="Servicio en frío a 8°C.",
            flavor="Semillas mixtas y leche de coco.",
            texture="Cremoso con crocancia.",
            ccp="Integrar 33Plus® (30 g) en frío.",
            ingredients=[
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Ajonjolí", 30, "g", CAT_FAT),
                _ing("Leche de coco", 150, "ml", CAT_FAT),
                _ing("Agua purificada", 450, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Batir los 150 ml de leche de coco con el agua purificada fría y los 30 g de 33Plus®.",
                "Servir a 8°C coronando con las semillas mixtas y el ajonjolí.",
            ],
        ),
    )

    d3_l = _meal(
        "Comida", "14:30", 65.0, 44.0, 4.1, 6.4,
        starter=_course(
            title="Ensalada Castellana de Lechuga, Tomate en Gajos, Cilantro de la Granja y Aceite de Oliva VEVO",
            technique=f"castilian_lettuce_tomatillo_cilantro_salad_s{tw}",
            note="Ensalada verde obligatoria para corte de res ([R2]), 0% lácteos ni mantequilla.",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga, tomate y cilantro de la granja con aceite de oliva crudo.",
            texture="Crujiente.",
            ccp="0% mantequilla ni calor sobre el aceite de oliva ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Tomate", 240, "g", CAT_VEG),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga con el tomate en gajos y el cilantro de la granja.",
                "Aliñar en frío con aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Émincé Castellano de Flat Steak al Sartén en Salsa Cremosa de Crema Ácida, Hierbas Finas y Champiñones",
            technique=f"castilian_herb_cream_flat_steak_mushroom_s{tw}",
            note="Escuela 4 (Asador Español): segundo servicio de flat steak (720 g) sellado en mantequilla con champiñones, hierbas finas y crema ácida de alacena.",
            thermo="Sellado en sartén a 190°C con mantequilla.",
            flavor="Res jugosa con champiñones dorados, hierbas finas y crema ácida.",
            texture="Tiras tiernas en salsa aterciopelada.",
            ccp=">= 120 g de res por comensal ([R12]).",
            archetype=f"heptagon_s{tw}_res_emince_crema_champinon_castellano",
            ingredients=[
                _ing("Flat steak", 720, "g", CAT_PROT),
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Crema ácida", 180, "g", CAT_DAIRY),
                _ing("Hierbas finas", 4, "g", CAT_SPICE),
                _ing("Mantequilla", 45, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sellar las tiras de flat steak y los champiñones laminados en sartén caliente con la mantequilla, sal de mar y pimienta negra.",
                "Bajar el fuego e integrar las hierbas finas y la crema ácida por 1 minuto sin hervir.",
            ],
        ),
        side=_course(
            title="Grano Rústico de Coliflor Salteado en Aceite de Coco con Ajo Dorado y Romero de la Granja",
            technique=f"sauteed_rosemary_cauliflower_grain_coconut_s{tw}",
            note="Guarnición vegetal 4/7 ([R4-SIDE]: coliflor), 0% lácteos y cocción caliente en aceite de coco neutro ([R2]).",
            thermo="Salteado en sartén a 165°C con aceite de coco neutro.",
            flavor="Coliflor tostada al romero de la granja.",
            texture="Grano suelto al dente.",
            ccp="0% mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Coliflor", 360, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Rallar la coliflor en grano fino.",
                "Saltear 5 minutos en sartén con el aceite de coco neutro, el ajo picado, el romero de la granja y sal de mar.",
            ],
        ),
    )

    d3_d = _meal(
        "Cena", "20:00", 53.0, 36.0, 4.0, 6.1,
        starter=_course(
            title="Consomé del Asador de Calabacitas en Dados y Limón Real en Agua Purificada",
            technique=f"castilian_diced_zucchini_lemon_broth_s{tw}",
            note="Consomé nocturno sin lácteos cocinado con aceite de coco neutro ([R2]).",
            thermo="Hervor suave a 92°C con aceite de coco.",
            flavor="Calabacitas tiernas y toque cítrico de limón real.",
            texture="Caldo diáfano.",
            ccp="0% aceite de oliva en caldo caliente ([R2]).",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Calabacitas", 240, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los dados de calabacita en el agua purificada con el aceite de coco neutro y sal de mar por 5 minutos.",
                "Terminar fuera del fuego con el jugo de limón real.",
            ],
        ),
        main=_course(
            title="Cazuela Castellana Gratinada al Horno de Queso Cottage, Queso Mozzarella y Queso Manchego con Cebolla Asada, Aceitunas Manzanilla y Aguacate Hass",
            technique=f"castilian_three_cheese_olive_gratin_s{tw}",
            note="Escuela 4 (Cazuela Española): plato fuerte nocturno lacto-proteico de alto valor biológico (840 g de quesos de alacena = 140 g/comensal) con aceitunas manzanilla (60 g) y aguacate Hass ([R5]).",
            thermo="Horneado a 190°C por 12 minutos.",
            flavor="Triple queso fundido con orégano, aceitunas manzanilla y aguacate Hass ([R5]).",
            texture="Gratinado dorado con interior cremoso.",
            ccp="840 g proteicos reales (>= 660 g) y única presencia diaria de aguacate ([R5]).",
            archetype=f"heptagon_s{tw}_lacteo_cazuela_castellana_tres_quesos",
            ingredients=[
                _ing("Queso cottage", 480, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 240, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aceitunas manzanilla", 60, "g", CAT_SPICE),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Asar la cebolla fileteada con las aceitunas manzanilla en cazuela con el aceite de coco neutro, sal de mar y orégano.",
                "Cubrir con la mezcla de queso cottage, queso mozzarella y queso manchego; gratinar 12 minutos a 190°C y servir con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Velouté Dulce Nocturno de Nuez de la India, Manzanilla y Vainilla (52°C) con 34Plus®",
            technique=f"sweet_cashew_chamomile_veloute_34plus_s{tw}",
            serving_temp_c="52°C",
            note="Preparado funcional nocturno 4/7 (0% Teína, 0% Cacao) con manzanilla y 34Plus®.",
            thermo="Infusión templada a 52°C.",
            flavor="Nuez de la India y flor de manzanilla.",
            texture="Velouté tibio a 52°C.",
            ccp="Templar a 52°C antes de disolver 34Plus® (30 g).",
            ingredients=[
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Manzanilla", 12, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar la manzanilla en agua caliente, colar y enfriar a 52°C.",
                "Licuar con la nuez de la India, la vainilla y los 30 g de 34Plus®.",
            ],
        ),
    )

    # DÍA 4 (JUEVES) — 🇫🇷 ESCUELA 5: Alda Bistró (Francés-Europeo)
    d4_b = _meal(
        "Desayuno", "08:30", 49.0, 34.0, 4.1, 6.2,
        starter=_course(
            title="Copa Bistró de Zarzamoras con Nuez Pecana de la Granja, Semillas de Chía Orgánicas y Nuez de la India",
            technique=f"bistro_blackberry_pecan_chia_cup_s{tw}",
            note="Entrada matutina de zarzamoras 100% libre de lácteos ([R2/R4.6]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Zarzamoras de alacena con nuez pecana y nuez de la India.",
            texture="Bayas jugosas y nueces crujientes.",
            ccp="0% lácteos en entrada ([R2/R4.6]).",
            ingredients=[
                _ing("Zarzamora", 240, "g", CAT_FRUIT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Semillas de chía orgánicas", 36, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
            ],
            steps=[
                "Servir las zarzamoras en copas frías.",
                "Coronar con la nuez pecana de la granja, las semillas de chía orgánicas y la nuez de la India.",
            ],
        ),
        main=_course(
            title="Brouillade Francesa de Huevos a la Mantequilla con Jitomate Confitado, Crema Ácida y Queso Mozzarella",
            technique=f"french_brouillade_tomato_sour_cream_eggs_s{tw}",
            note="Escuela 5 (Bistró Europeo): clásica brouillade francesa de 18 huevos montados a fuego bajo con mantequilla, jitomate confitado, crema ácida y queso mozzarella.",
            thermo="Emulsión térmica suave a 130°C.",
            flavor="Mantequilla francesa, crema ácida y jitomate dulce.",
            texture="Cremosidad aterciopelada de bistró.",
            ccp="Exactamente 18 huevos para 6 comensales ([R12]).",
            archetype=f"heptagon_s{tw}_huevo_brouillade_jitomate_bistro",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Jitomate", 2, "piezas", CAT_VEG),
                _ing("Crema ácida", 180, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 180, "g", CAT_DAIRY),
                _ing("Mantequilla", 45, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Confitar el jitomate en dados sin semillas en la mitad de la mantequilla.",
                "Incorporar los 18 huevos batidos con el resto de la mantequilla a fuego lento, plegando al final la crema ácida y el queso mozzarella.",
            ],
        ),
        side=_course(
            title="Granita Cristalina Cítrica de Limón Real de la Granja, Albahaca y Vainilla (2°C) con 33Plus®",
            technique=f"citrus_basil_crystalline_granita_33plus_s{tw}",
            serving_temp_c="2°C",
            note="Preparado funcional matutino 5/7 escarchado a 2°C con 33Plus®.",
            thermo="Escarchado a 2°C.",
            flavor="Limón real, albahaca y vainilla.",
            texture="Cristales finos refrescantes.",
            ccp="Integrar 33Plus® (30 g) en frío.",
            ingredients=[
                _ing("Limones", 90, "g", CAT_VEG),
                _ing("Albahaca", 12, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 900, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar el jugo de limón real con la albahaca, la vainilla y el agua helada.",
                "Incorporar los 30 g de 33Plus® y servir escarchado a 2°C.",
            ],
        ),
    )

    d4_l = _meal(
        "Comida", "14:30", 65.0, 44.0, 4.0, 6.2,
        starter=_course(
            title="Ensalada Verde Bistró de Lechuga, Vinagre de Vino Tinto y Aceite de Oliva VEVO",
            technique=f"bistro_green_lettuce_red_wine_salad_s{tw}",
            note="Ensalada verde ligera 0% lácteos ni mantequilla ([R2]).",
            thermo="Servicio en frío a 8°C.",
            flavor="Vinagreta francesa clásica en frío.",
            texture="Hojas crujientes.",
            ccp="Aceite de oliva exclusivamente en crudo ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear las hojas de lechuga en ensaladera fría.",
                "Emulsionar en frío el vinagre de vino tinto con el aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Lomos de Sardina a la Provenzal Salteados en Aceite de Coco con Cebolla Confitada, Alcaparras, Limón Real y Queso Manchego",
            technique=f"provencal_sardines_capers_onion_skillet_s{tw}",
            note="Escuela 5 (Provenza Francesa): 720 g de sardinas de alacena en horario diurno circadiano ([R6]) salteadas en aceite de coco neutro con cebolla, alcaparras, limón real y queso manchego de alacena.",
            thermo="Salteado suave a 165°C en aceite de coco neutro.",
            flavor="Notas provenzales de alcaparra, limón real y manchego.",
            texture="Lomos suaves con cebolla confitada.",
            ccp="Cubierto al 100% desde los 940 g de Sardinas y 400 g de Queso manchego en alacena.",
            archetype=f"heptagon_s{tw}_sardina_provenzal_alcaparras_bistro",
            ingredients=[
                _ing("Sardinas", 720, "g", CAT_PROT),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Alcaparras", 24, "g", CAT_SPICE),
                _ing("Queso manchego", 60, "g", CAT_DAIRY),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Confitar la cebolla fileteada en el aceite de coco neutro por 4 minutos.",
                "Incorporar los 720 g de lomos de sardina y las alcaparras para calentar suavemente; terminar con jugo de limón real y queso manchego rallado.",
            ],
        ),
        side=_course(
            title="Ejotes Tiernos al Vapor con Almendras Fileteadas Tostadas y Aceite de Oliva VEVO en Frío",
            technique=f"steamed_green_beans_almonds_cold_olive_s{tw}",
            note="Guarnición vegetal 5/7 ([R4-SIDE]: ejotes), 0% lácteos y aceite de oliva añadido en frío ([R2]).",
            thermo="Vapor a 96°C y aliño fuera del fuego.",
            flavor="Ejotes estilo amandine sin mantequilla con aceite de oliva crudo.",
            texture="Ejotes al dente con almendras crujientes.",
            ccp="0% mantequilla ni lácteos en guarnición de comida ([R2]).",
            ingredients=[
                _ing("Ejotes", 360, "g", CAT_VEG),
                _ing("Almendras fileteadas", 36, "g", CAT_FAT),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cocer los ejotes al vapor durante 6 minutos.",
                "Retirar fuera del fuego y terminar en frío con el aceite de oliva extra virgen, las almendras fileteadas tostadas y sal de mar.",
            ],
        ),
    )

    d4_d = _meal(
        "Cena", "20:00", 51.0, 36.0, 3.8, 5.9,
        starter=_course(
            title="Consomé Bistró de Acelgas de la Granja y Romero en Agua Purificada",
            technique=f"bistro_chard_rosemary_clear_broth_s{tw}",
            note="Caldo nocturno libre de lácteos cocinado con aceite de coco neutro ([R2]).",
            thermo="Infusión a 92°C con aceite de coco.",
            flavor="Acelgas y romero de Granja El Herami.",
            texture="Caldo limpio.",
            ccp="0% aceite de oliva en caldo caliente ([R2]).",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Acelgas", 240, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Infusionar el romero de la granja en el aceite de coco neutro tibio y verter el agua purificada con sal de mar.",
                "Incorporar las acelgas troceadas y hervir 4 minutos.",
            ],
        ),
        main=_course(
            title="Fajitas de Mojarra a la Meunière Ligera en Aceite de Coco con Calabacitas Tiernas, Ajo Dorado y Vinagre de Vino Tinto",
            technique=f"bistro_meuniere_tilapia_zucchini_skillet_s{tw}",
            note="Escuela 5 (Bistró Europeo): pescado blanco nocturno circadiano (720 g de fajitas de mojarra) dorado en aceite de coco neutro con calabacitas y ajo laminado.",
            thermo="Dorado al sartén a 175°C en aceite de coco neutro.",
            flavor="Pescado blanco suave con ajo dorado y toque ácido de vino tinto.",
            texture="Filetes tiernos sobre cintas de calabacita.",
            ccp="Proteína blanca nocturna de alta digestibilidad ([R6]).",
            archetype=f"heptagon_s{tw}_mojarra_meuniere_calabacita_bistro",
            ingredients=[
                _ing("Fajitas de mojarra", 720, "g", CAT_PROT),
                _ing("Calabacitas", 300, "g", CAT_VEG),
                _ing("Ajo", 8, "g", CAT_SPICE),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de coco", 30, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar el ajo laminado y las cintas de calabacita en la mitad del aceite de coco neutro.",
                "Sellar los 720 g de fajitas de mojarra en el resto del aceite de coco con sal y pimienta, y desglasar con el vinagre de vino tinto.",
            ],
        ),
        side=_course(
            title="Horchata Nocturna de Coco Rallado, Almendra Fileteada y Clavo de Olor (8°C) con 34Plus®",
            technique=f"coconut_almond_clove_horchata_34plus_s{tw}",
            serving_temp_c="8°C",
            note="Preparado funcional nocturno 5/7 (0% Teína, 0% Cacao) a 8°C con 34Plus®.",
            thermo="Licuado en frío a 8°C.",
            flavor="Coco rallado, almendra y clavo de olor.",
            texture="Horchata sedosa a 8°C.",
            ccp="Integrar 34Plus® (30 g) en frío.",
            ingredients=[
                _ing("Coco rallado", 90, "g", CAT_FAT),
                _ing("Almendras fileteadas", 60, "g", CAT_FAT),
                _ing("Clavo de olor", 2, "g", CAT_SPICE),
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar el clavo de olor en 150 ml de agua, colar y mezclar con el resto del agua fría; licuar con coco rallado y almendras.",
                "Incorporar los 30 g de 34Plus® y servir a 8°C.",
            ],
        ),
    )

    # DÍA 5 (VIERNES) — 🇯🇵 ESCUELA 6: Pacífico & Oriente
    d5_b = _meal(
        "Desayuno", "08:30", 48.0, 34.5, 4.0, 6.1,
        starter=_course(
            title="Copa Oriental de Fresas con Nuez Pecana de la Granja, Semillas Mixtas y Coco Rallado",
            technique=f"oriental_strawberry_pecan_coconut_cup_s{tw}",
            note="Entrada matutina de fresas de alacena sin lácteos ([R2/R4.6]).",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresas con nuez pecana y coco rallado.",
            texture="Fruta jugosa con semillas.",
            ccp="0% lácteos en entrada ([R2/R4.6]).",
            ingredients=[
                _ing("Fresas", 240, "g", CAT_FRUIT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Semillas y nueces mixtas", 60, "g", CAT_FAT),
                _ing("Coco rallado", 36, "g", CAT_FAT),
            ],
            steps=[
                "Disponer las fresas cortadas en tazones fríos.",
                "Coronar con la nuez pecana de la granja, las semillas mixtas y el coco rallado.",
            ],
        ),
        main=_course(
            title="Tamagoyaki Cetogénico Enrollado al Sartén con Calabacitas Ralladas, Queso Cottage y Ajonjolí Tostado",
            technique=f"japanese_zucchini_cottage_tamagoyaki_roll_s{tw}",
            note="Escuela 6 (Pacífico & Oriente): rollo japonés multicapa de 18 huevos cocinado en aceite de coco neutro con calabacitas finas, queso cottage y ajonjolí.",
            thermo="Capas sucesivas en sartén a 145°C.",
            flavor="Sésamo tostado y huevo sedoso con centro de cottage.",
            texture="Rollo laminado tierno.",
            ccp="Exactamente 18 huevos para 6 comensales ([R12]).",
            archetype=f"heptagon_s{tw}_huevo_tamagoyaki_calabacita_oriental",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Calabacitas", 240, "g", CAT_VEG),
                _ing("Queso cottage", 360, "g", CAT_DAIRY),
                _ing("Ajonjolí", 30, "g", CAT_FAT),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Batir los 18 huevos con sal de mar y las calabacitas finamente ralladas y exprimidas.",
                "Formar rollos estilo tamagoyaki en sartén con el aceite de coco neutro rellenando con el queso cottage y espolvoreando el ajonjolí tostado.",
            ],
        ),
        side=_course(
            title="Infusión Matutina de Té Chai Especiado, Clavo de Olor y Canela (54°C) con 33Plus®",
            technique=f"morning_chai_clove_infusion_33plus_s{tw}",
            serving_temp_c="54°C",
            note="Preparado funcional matutino 6/7 a 54°C con 33Plus®.",
            thermo="Infusión y templado a 54°C.",
            flavor="Té chai, clavo de olor y canela.",
            texture="Infusión aromática limpia.",
            ccp="Templar a 54°C antes de disolver 33Plus® (30 g).",
            ingredients=[
                _ing("Té chai", 12, "g", CAT_SPICE),
                _ing("Clavo de olor", 2, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar el té chai con el clavo de olor y la canela por 5 minutos y colar.",
                "Atemperar a 54°C e integrar los 30 g de 33Plus®.",
            ],
        ),
    )

    d5_l = _meal(
        "Comida", "14:30", 63.0, 44.0, 4.1, 6.4,
        starter=_course(
            title="Caldo Oriental Claro de Champiñones Laminados y Cilantro de la Granja en Agua Purificada",
            technique=f"oriental_mushroom_cilantro_clear_soup_s{tw}",
            note="Caldo claro oriental elaborado con aceite de coco neutro y 0% lácteos ([R2]).",
            thermo="Infusión a 92°C con aceite de coco neutro.",
            flavor="Umami limpio de champiñón con cilantro de la granja.",
            texture="Láminas tiernas en caldo claro.",
            ccp="0% aceite de oliva en caldo caliente ([R2]).",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Champiñón", 240, "g", CAT_VEG),
                _ing("Cilantro", 30, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear los champiñones laminados 2 minutos en el aceite de coco neutro y verter el agua purificada con sal de mar.",
                "Hervir 4 minutos y terminar con el cilantro de la granja.",
            ],
        ),
        main=_course(
            title="Fajitas de Pechuga de Pavo Salteadas al Wok en Aceite de Coco y Salsa de Soya con Floretes de Brócoli, Cebolla y Aguacate Hass",
            technique=f"oriental_wok_turkey_soy_broccoli_s{tw}",
            note="Escuela 6 (Pacífico & Oriente): segundo servicio de 700 g que agota exactamente los 1,400 g de Pechuga de pavo en alacena (700 + 700 g -> 0 g saldo) al wok con brócoli y aguacate Hass ([R5]).",
            thermo="Salteado rápido al wok a 195°C con aceite de coco neutro.",
            flavor="Glaseado umami de salsa de soya sobre pavo y brócoli al dente.",
            texture="Tiras jugosas con vegetales crujientes y aguacate.",
            ccp="Agota al 100% los 1,400 g de Pechuga de pavo de alacena y única presencia diaria de aguacate ([R5]).",
            archetype=f"heptagon_s{tw}_pavo_wok_soya_brocoli_oriental",
            ingredients=[
                _ing("Pechuga de pavo", 700, "g", CAT_PROT),
                _ing("Brócoli", 300, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Salsa de soya", 24, "ml", CAT_SPICE),
                _ing("Aceite de coco", 30, "g", CAT_FAT),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear a fuego vivo en wok con el aceite de coco neutro las fajitas de pechuga de pavo, los floretes de brócoli y la cebolla.",
                "Desglasar con la salsa de soya y pimienta negra, y servir con abanico de aguacate Hass.",
            ],
        ),
        side=_course(
            title="Salteado Oriental de Cintas de Acelga de la Granja y Germinado al Wok en Aceite de Coco, Salsa de Soya y Ajonjolí",
            technique=f"wok_chard_sprouts_soy_sesame_s{tw}",
            note="Guarnición vegetal 6/7 ([R4-SIDE]: acelgas) con germinado crujiente de alacena, 0% lácteos y salteado en aceite de coco neutro ([R2]).",
            thermo="Wok rápido a 185°C por 2 minutos con aceite de coco.",
            flavor="Acelgas de la granja y germinado tostado al sésamo y soya.",
            texture="Crujiente.",
            ccp="Aprovecha el Germinado proyectado en alacena y Acelgas de la Granja ($0.00 MXN).",
            ingredients=[
                _ing("Acelgas", 300, "g", CAT_VEG),
                _ing("Germinado", 200, "g", CAT_VEG),
                _ing("Salsa de soya", 18, "ml", CAT_SPICE),
                _ing("Ajonjolí", 30, "g", CAT_FAT),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
            ],
            steps=[
                "Saltear las cintas de acelga de la granja y el germinado en wok bien caliente con el aceite de coco neutro durante 2 minutos.",
                "Integrar la salsa de soya y el ajonjolí tostado antes de servir.",
            ],
        ),
    )

    d5_d = _meal(
        "Cena", "20:00", 51.0, 37.0, 3.7, 5.8,
        starter=_course(
            title="Consomé Templado de Nopales de la Granja, Ajo y Comino en Agua Purificada",
            technique=f"warm_cactus_cumin_clear_broth_s{tw}",
            note="Consomé nocturno sin lácteos elaborado con nopales de Granja El Herami ($0.00 MXN) y aceite de coco neutro ([R2]).",
            thermo="Hervor suave a 92°C con aceite de coco.",
            flavor="Nopales tiernos con eco cálido de comino y ajo.",
            texture="Caldo limpio.",
            ccp="0% aceite de oliva en caldo caliente ([R2]).",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Nopales", 240, "g", CAT_VEG),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Rehogar los dados de nopal de la granja con el ajo y el comino en el aceite de coco neutro.",
                "Verter el agua purificada con sal de mar y hervir 5 minutos.",
            ],
        ),
        main=_course(
            title="Timbal Pacífico en Frío de Atún Drenado Emulsionado con Mayonesa, Limón Real, Dados de Pepino y Semillas Mixtas",
            technique=f"pacific_cold_tuna_cucumber_mayo_timbale_s{tw}",
            note="Escuela 6 (Pacífico): segundo servicio de 700 g que agota exactamente los 1,400 g de Atún en agua en alacena (700 + 700 g -> 0 g saldo) con pepino y mayonesa de alacena.",
            thermo="Ensamblaje en frío a 8°C.",
            flavor="Atún limpio al paladar con limón real, pepino crujiente y semillas mixtas.",
            texture="Timbal cremoso con dados crujientes de pepino.",
            ccp="Agota al 100% los 1,400 g de Atún en agua en alacena.",
            archetype=f"heptagon_s{tw}_atun_timbal_pacifico_pepino",
            ingredients=[
                _ing("Atún en agua", 700, "g", CAT_PROT),
                _ing("Pepino", 300, "g", CAT_VEG),
                _ing("Mayonesa", 150, "g", CAT_FAT),
                _ing("Semillas y nueces mixtas", 60, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Emulsionar los 700 g de atún drenado con la mayonesa, el jugo de limón real, los dados de pepino sin semilla, sal de mar y pimienta negra.",
                "Moldear en aros individuales y coronar con las semillas y nueces mixtas.",
            ],
        ),
        side=_course(
            title="Tisana Sedante Nocturna de Manzanilla, Anís Estrella y Romero de la Granja (55°C) con 34Plus®",
            technique=f"chamomile_anise_rosemary_night_tisane_34plus_s{tw}",
            serving_temp_c="55°C",
            note="Preparado funcional nocturno 6/7 (0% Teína, 0% Cacao) a 55°C con 34Plus®.",
            thermo="Infusión y templado a 55°C.",
            flavor="Manzanilla, anís estrella y romero.",
            texture="Infusión diáfana a 55°C.",
            ccp="Templar a 55°C antes de integrar 34Plus® (30 g).",
            ingredients=[
                _ing("Manzanilla", 12, "g", CAT_SPICE),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar la manzanilla, el anís estrella y el romero por 5 minutos y colar.",
                "Atemperar a 55°C y disolver los 30 g de 34Plus®.",
            ],
        ),
    )

    # DÍA 6 (SÁBADO) — 🇮🇹 ESCUELA 7: Mare Nostrum (Trattoria & Mediterráneo)
    d6_b = _meal(
        "Desayuno", "08:30", 49.0, 34.5, 4.1, 6.2,
        starter=_course(
            title="Copa Mare Nostrum de Rubíes de Granada de la Granja con Nuez Pecana, Semillas de Chía Orgánicas y Pistaches",
            technique=f"mediterranean_pomegranate_pistachio_chia_cup_s{tw}",
            note="Entrada matutina mediterránea sin lácteos ([R2/R4.6]) con pistaches de alacena y granada de la granja.",
            thermo="Servicio en frío a 6°C.",
            flavor="Granada de la granja con pistaches y nuez pecana.",
            texture="Arilos rubí con crocancia noble.",
            ccp="0% lácteos en entrada ([R2/R4.6]).",
            ingredients=[
                _ing("Granadas", 180, "g", CAT_FRUIT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Semillas de chía orgánicas", 36, "g", CAT_FAT),
                _ing("Pistaches", 40, "g", CAT_FAT),
            ],
            steps=[
                "Servir los arilos de granada de la granja en copas frías.",
                "Coronar con la nuez pecana, las semillas de chía orgánicas y los pistaches.",
            ],
        ),
        main=_course(
            title="Frittata Caprese de la Trattoria al Sartén con Jitomate, Albahaca, Queso Cottage y Queso Mozzarella",
            technique=f"trattoria_caprese_mozzarella_frittata_s{tw}",
            note="Escuela 7 (Mare Nostrum): frittata italiana de 18 huevos cuajada en aceite de coco neutro con jitomate, hojas de albahaca de alacena, queso cottage y queso mozzarella.",
            thermo="Cocción suave en sartén tapado a 150°C.",
            flavor="Clásico perfil caprese de jitomate, albahaca y mozzarella fundida.",
            texture="Frittata esponjosa y gratinada.",
            ccp="Exactamente 18 huevos para 6 comensales ([R12]).",
            archetype=f"heptagon_s{tw}_huevo_frittata_caprese_trattoria",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Jitomate", 2, "piezas", CAT_VEG),
                _ing("Queso cottage", 360, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 240, "g", CAT_DAIRY),
                _ing("Albahaca", 18, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear rodajas de jitomate en sartén con el aceite de coco neutro.",
                "Verter los 18 huevos batidos con el queso cottage, sal y pimienta; coronar con el queso mozzarella y hojas de albahaca al fundir.",
            ],
        ),
        side=_course(
            title="Gelatina Matutina de Frambuesas, Romero de la Granja y Limón Real (4°C) con 33Plus®",
            technique=f"raspberry_rosemary_gelatin_33plus_s{tw}",
            serving_temp_c="4°C",
            note="Preparado funcional matutino 7/7 a 4°C con 33Plus® (reemplazado automáticamente en S48–S52 por el Ponche Navideño Rubí 33Plus® autorizado).",
            thermo="Templado < 40°C y cuajado a 4°C.",
            flavor="Frambuesas y romero.",
            texture="Gel firme a 4°C.",
            ccp="Integrar 33Plus® (30 g) bajo 40°C.",
            ingredients=[
                _ing("Frambuesas", 180, "g", CAT_FRUIT),
                _ing("Grenetina", 18, "g", CAT_SPICE),
                _ing("Romero", 4, "g", CAT_VEG),
                _ing("Agua purificada", 720, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Hidratar y fundir la grenetina, templar bajo 40°C y licuar con las frambuesas.",
                "Disolver los 30 g de 33Plus® y cuajar a 4°C.",
            ],
        ),
    )

    d6_l = _meal(
        "Comida", "14:30", 65.0, 44.0, 4.2, 6.5,
        starter=_course(
            title="Ensalada Mediterránea de Lechuga, Nuez Pecana de la Granja, Limón Real y Aceite de Oliva VEVO",
            technique=f"mediterranean_lettuce_pecan_lemon_salad_s{tw}",
            note="Ensalada verde obligatoria para res molida ([R2]), 0% lácteos y aceite de oliva crudo.",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga, nuez pecana y limón real.",
            texture="Crujiente.",
            ccp="0% mantequilla ni calor sobre el aceite de oliva ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las hojas de lechuga con la nuez pecana de la granja.",
                "Aliñar en frío con jugo de limón real, aceite de oliva extra virgen y sal de mar.",
            ],
        ),
        main=_course(
            title="Polpette de la Trattoria de Carne Molida de Res en Salsa de Tomate Asado, Cebolla, Orégano y Gratinado de Queso Mozzarella",
            technique=f"trattoria_beef_polpette_tomatillo_mozzarella_s{tw}",
            note="Escuela 7 (Mare Nostrum): albóndigas italianas (720 g de carne molida) selladas en aceite de coco neutro y horneadas en salsa de tomate asado con orégano y queso mozzarella.",
            thermo="Sellado y gratinado a 185°C con aceite de coco neutro.",
            flavor="Hierbas italianas con orégano único diario ([R4-AROMA]) y mozzarella fundida.",
            texture="Polpette jugosas bajo capa gratinada.",
            ccp=">= 120 g de res por comensal y Orégano 1/1 en el día ([R4-AROMA]).",
            archetype=f"heptagon_s{tw}_res_polpette_mozzarella_trattoria",
            ingredients=[
                _ing("Carne molida", 720, "g", CAT_PROT),
                _ing("Tomate", 360, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Queso mozzarella", 240, "g", CAT_DAIRY),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Formar las polpette con los 720 g de carne molida, sal y pimienta; sellar en sartén con el aceite de coco neutro.",
                "Bañar con la salsa de tomate asado, cebolla, ajo y orégano; cubrir con el queso mozzarella y gratinar 10 minutos.",
            ],
        ),
        side=_course(
            title="Carpaccio Mediterráneo de Pepino en Frío con Aceitunas Manzanilla, Vinagre de Vino Tinto y Aceite de Oliva VEVO",
            technique=f"mediterranean_cucumber_olive_carpaccio_side_s{tw}",
            note="Guarnición vegetal 7/7 ([R4-SIDE]: pepino), 0% lácteos y servicio 100% en frío con aceite de oliva crudo ([R2]).",
            thermo="Servicio en frío a 8°C.",
            flavor="Pepino laminado con aceitunas manzanilla y aceite de oliva extra virgen.",
            texture="Crujiente y refrescante.",
            ccp="7/7 vegetales de guarnición distintos en la semana ([R4-SIDE]).",
            ingredients=[
                _ing("Pepino", 420, "g", CAT_VEG),
                _ing("Aceitunas manzanilla", 60, "g", CAT_SPICE),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Laminar finamente el pepino en plato frío y distribuir los 60 g de aceitunas manzanilla.",
                "Aderezar en frío con el vinagre de vino tinto, el aceite de oliva extra virgen y sal de mar.",
            ],
        ),
    )

    d6_d = _meal(
        "Cena", "20:00", 52.0, 38.0, 3.8, 5.9,
        starter=_course(
            title="Consomé Egeo de Floretes de Coliflor y Romero de la Granja en Agua Purificada",
            technique=f"aegean_cauliflower_rosemary_broth_s{tw}",
            note="Consomé nocturno sin lácteos cocinado con aceite de coco neutro ([R2]).",
            thermo="Hervor suave a 92°C con aceite de coco.",
            flavor="Coliflor tierna y romero de la granja.",
            texture="Caldo limpio con pequeños floretes.",
            ccp="0% aceite de oliva en caldo caliente ([R2]).",
            ingredients=[
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("Coliflor", 240, "g", CAT_VEG),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Aceite de coco", 18, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltear los floretes pequeños de coliflor con el romero en el aceite de coco neutro por 2 minutos.",
                "Verter el agua purificada con sal de mar y hervir 5 minutos.",
            ],
        ),
        main=_course(
            title="Piernas de Pollo a la Cacciatora Blanca Egea al Horno con Yogur Griego, Alcaparras y Calabacitas con Aguacate Hass",
            technique=f"aegean_baked_yogurt_caper_chicken_legs_s{tw}",
            note="Escuela 7 (Mare Nostrum): proteína blanca nocturna circadiana ([R6]) con 720 g de piernas de pollo horneadas suaves en glaseado de yogur griego de alacena, alcaparras, calabacitas y aguacate Hass ([R5]).",
            thermo="Horneado suave a 180°C con aceite de coco neutro.",
            flavor="Ave jugosa estilo mediterráneo con yogur griego y alcaparras.",
            texture="Carne tierna con calabacitas y aguacate.",
            ccp="Única presencia diaria de aguacate ([R5]) y >= 120 g/comensal.",
            archetype=f"heptagon_s{tw}_pollo_egeo_glaseado_yogur_alcaparras",
            ingredients=[
                _ing("Piernas de pollo", 720, "g", CAT_PROT),
                _ing("Calabacitas", 300, "g", CAT_VEG),
                _ing("Yogur griego", 180, "g", CAT_DAIRY),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Alcaparras", 24, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Disponer las láminas de calabacita y los 720 g de piernas de pollo en fuente engrasada con el aceite de coco neutro, sal y pimienta; hornear 22 minutos a 180°C.",
                "Napar al salir con el yogur griego mezclado con las alcaparras y acompañar con aguacate Hass.",
            ],
        ),
        side=_course(
            title="Lassi Nocturno Sedante de Yogur Griego, Cúrcuma y Tomillo (8°C) con 34Plus®",
            technique=f"night_yogurt_turmeric_thyme_lassi_34plus_s{tw}",
            serving_temp_c="8°C",
            note="Preparado funcional nocturno 7/7 (0% Teína, 0% Cacao) con 34Plus®.",
            thermo="Batido en frío a 8°C.",
            flavor="Yogur griego, cúrcuma y tomillo.",
            texture="Lassi cremoso a 8°C.",
            ccp="Integrar 34Plus® (30 g) en frío.",
            ingredients=[
                _ing("Yogur griego", 420, "g", CAT_DAIRY),
                _ing("Cúrcuma", 6, "g", CAT_SPICE),
                _ing("Tomillo", 2, "g", CAT_SPICE),
                _ing("Agua purificada", 420, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusionar el tomillo en 120 ml de agua, colar y enfriar; licuar con el yogur griego, la cúrcuma y el agua restante.",
                "Integrar los 30 g de 34Plus® y servir a 8°C.",
            ],
        ),
    )

    base_meals_by_school = [
        [d0_b, d0_l, d0_d],
        [d1_b, d1_l, d1_d],
        [d2_b, d2_l, d2_d],
        [d3_b, d3_l, d3_d],
        [d4_b, d4_l, d4_d],
        [d5_b, d5_l, d5_d],
        [d6_b, d6_l, d6_d],
    ]

    school_keys = list(SEVEN_CULINARY_SCHOOLS.keys())
    for idx, d_meta in enumerate(day_entries):
        d_obj = copy.deepcopy(d_meta)
        s_key = school_keys[idx % 7]
        d_obj["culinary_school_id"] = s_key
        d_obj["culinary_school_name"] = SEVEN_CULINARY_SCHOOLS[s_key]["name"]
        d_obj["meals"] = copy.deepcopy(base_meals_by_school[idx])
        days_out.append(d_obj)

    return days_out


def _enforce_egm_v18_future_week_compliance(
    days_list: List[Dict[str, Any]],
    cycle_id: str,
    target_week: int,
    quarantine_items: Optional[List[str]] = None,
    deleted_pantry_items: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Sanitizador determinístico EGM 100/100 para cualquier Semana futura `target_week >= 48` (Ciclos D, A, B, C):
      1. [R8] Reemplaza cualquier preparado nocturno con cacao/teobromina heredado de ciclos previos (ej. S50 Ciclo B)
         por preparados botánicos sedantes 0% cacao / 0% teína con 34Plus®.
      2. [R2] Convierte cualquier uso de Aceite de oliva en caldos hervidos o pasos de cocción caliente
         a Aceite de coco neutro, y garantiza 0% lácteos fantasma (`Queso doble crema` -> `Queso mozzarella`).
      3. [R5/R12] Escala cualquier porción proteica principal < 660 g en Comida/Cena a >= 700 g y limpia referencias
         históricas de `6 Piezas de Pollo Cocido` en S51+.
      4. [R4-AROMA] Elimina muletillas intra-servicio (> 1 aparición del mismo ácido/hierba dominante en el mismo servicio)
         y respeta topes diarios (`Orégano <= 1/día`, `Limones <= 2/día`).
      5. [R1] Sustituye dinámicamente cualquier ingrediente que el usuario haya movido a `quarantineItems` o `deletedPantryItems`.
      6. [R11-EGM] Compila `starter_recipe`, `main_recipe` y `side_recipe` para `👩‍🍳 Modo Cocinero`.
    """
    import re as _re
    from app.services.menu_hard_gate_auditor import (
        DOMINANT_AROMATIC_TOKENS,
        HOT_COOKING_OLIVE_OIL_REGEX,
        _strip_accents,
        is_holiday_christmas_punch_exempt,
    )

    tw = int(target_week)
    q_set = {_strip_accents(x) for x in (quarantine_items or []) if str(x).strip()}
    del_p_set = {_strip_accents(x) for x in (deleted_pantry_items or []) if str(x).strip()}

    # 0. En Ciclo A futuro (S49, S53, S57...), garantizar 7/7 vegetales únicos individuales en guarnición de Comida ([R4-SIDE]: pepino en Jueves)
    if cycle_id == "A" and tw >= 49:
        days_list[4]["meals"][1]["starter"] = _course(
            title="Ensalada Bistró de Lechuga Romana y Pistaches Tostados con Vinagreta Francesa de Mostaza, Limón Real, Orégano y Aceite de Oliva",
            technique=f"european_bistro_romaine_pistachio_salad_s{tw}",
            note="Ensalada verde obligatoria para plato denso de carne molida ([R2]), 100% libre de lácteos y mantequilla.",
            thermo="Emplatado en frío a 8°C.",
            flavor="Vinagreta francesa de mostaza, limón real, orégano y aceite de oliva con pistaches sobre lechuga romana.",
            texture="Hojas crujientes y pistaches tostados.",
            ccp="Cero lácteos ni mantequilla en la entrada ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Pistaches", 50, "g", CAT_FAT),
                _ing("Mostaza", 60, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cortar la lechuga romana en trozos regulares y disponer con los pistaches tostados.",
                "Emulsionar la mostaza con jugo de limón real, aceite de oliva extra virgen, orégano y sal de mar, y aderezar en frío al servir.",
            ],
        )
        days_list[4]["meals"][1]["starter_name"] = days_list[4]["meals"][1]["starter"]["title"]

        days_list[4]["meals"][1]["side"] = _course(
            title="Carpaccio Bistró de Pepino en Láminas Finas con Ajonjolí Tostado, Vinagre de Vino Tinto y Aceite de Oliva Extra Virgen",
            technique=f"bistro_chilled_cucumber_sesame_carpaccio_s{tw}",
            note="Quinta guarnición de Comida 100% distinta ([R4-SIDE] 5/7: pepino), 0% lácteos y aceite de oliva aplicado estrictamente en frío ([R2]).",
            thermo="Servicio en frío a 8°C.",
            flavor="Pepino laminado con ajonjolí tostado, vinagre de vino tinto y aceite de oliva extra virgen.",
            texture="Láminas crujientes y ligeras.",
            ccp="7/7 vegetales individuales distintos en guarniciones de Comida ([R4-SIDE]) y 0% lácteos ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Ajonjolí", 24, "g", CAT_FAT),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 18, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Laminar finamente el pepino en plato frío y espolvorear el ajonjolí tostado.",
                "Aliñar en frío fuera del fuego con el vinagre de vino tinto, el aceite de oliva extra virgen y sal de mar.",
            ],
        )
        days_list[4]["meals"][1]["side_dish_name"] = days_list[4]["meals"][1]["side"]["title"]

    # 1. En Ciclo B futuro (S50, S54...), actualizar Domingo Comida (disyunción Jaccard < 0.60 contra S47) y reemplazar preparados nocturnos con cacao (Martes y Sábado)
    if cycle_id == "B" and tw >= 50:
        days_list[0]["meals"][1]["main"] = _course(
            title="Pechuga de Pavo Asada Estilo Nizú en Salsa de Nuez Pecana de la Granja, Crema Ácida, Calabacitas y Comino",
            technique=f"nizu_pecan_sour_cream_turkey_skillet_s{tw}",
            note="Escuela 1 (Mexicano de Autor): 720 g de pechuga de pavo dorada al sartén en salsa cremosa de nuez pecana de la granja y crema ácida sobre calabacitas.",
            thermo="Sellado suave a 170°C con aceite de coco neutro.",
            flavor="Nuez pecana tostada, crema ácida y toque cálido de comino.",
            texture="Pavo tierno en salsa sedosa.",
            ccp="Huella estructural 100% disjunta en ventana de 4 semanas ([R10-DNA]).",
            archetype=f"heptagon_s{tw}_pavo_encacahuatado_pecana_nizu",
            ingredients=[
                _ing("Pechuga de pavo", 720, "g", CAT_PROT),
                _ing("Calabacitas", 300, "g", CAT_VEG),
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Crema ácida", 180, "g", CAT_DAIRY),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dorar la pechuga de pavo, la cebolla y las calabacitas en el aceite de coco neutro con sal de mar y comino.",
                "Licuar la nuez pecana tostada con la crema ácida y 120 ml de agua caliente, y napar el pavo 3 minutos.",
            ],
        )
        days_list[0]["meals"][1]["main_dish_name"] = days_list[0]["meals"][1]["main"]["title"]
        days_list[0]["meals"][1]["dish_name"] = days_list[0]["meals"][1]["main"]["title"]

        days_list[2]["meals"][2]["side"] = _course(
            title="Crema Aterciopelada Tibia de Nuez de la India, Coco Rallado y Canela (52°C) con 34Plus®",
            technique=f"warm_cashew_coconut_velvet_cream_34plus_s{tw}",
            serving_temp_c="52°C",
            note="Preparado funcional nocturno 0% Teína y 0% Cacao a 52°C con 34Plus®.",
            thermo="Emulsión tibia a 52°C.",
            flavor="Nuez de la India, coco rallado y canela.",
            texture="Crema sedosa a 52°C.",
            ccp="0% cacao y 34Plus® (30 g) a 52°C ([R8]).",
            ingredients=[
                _ing("Nuez de la India", 90, "g", CAT_FAT),
                _ing("Coco rallado", 60, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 840, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licuar la nuez de la India y el coco rallado con el agua purificada tibia a 52°C, canela y vainilla.",
                "Integrar los 30 g de 34Plus® y servir a 52°C.",
            ],
        )
        days_list[2]["meals"][2]["side_dish_name"] = days_list[2]["meals"][2]["side"]["title"]

        days_list[6]["meals"][2]["side"] = _course(
            title="Trufas Doradas Nocturnas (Fat Bombs) de Almendras Fileteadas, Ajonjolí Tostado y Anís Estrella (6°C) con 34Plus®",
            technique=f"golden_almond_sesame_night_truffles_34plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional nocturno 0% Teína y 0% Cacao refrigerado a 6°C con 34Plus®.",
            thermo="Moldeado en frío a 6°C.",
            flavor="Almendra tostada, ajonjolí y anís estrella.",
            texture="Bocado fundente a 6°C.",
            ccp="0% cacao y 34Plus® (30 g) en frío ([R8]).",
            ingredients=[
                _ing("Almendras fileteadas", 90, "g", CAT_FAT),
                _ing("Ajonjolí", 60, "g", CAT_FAT),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Procesar las almendras fileteadas con el aceite de coco, el anís estrella molido y los 30 g de 34Plus® hasta formar pasta.",
                "Bolear, rebozar en el ajonjolí tostado y refrigerar a 6°C.",
            ],
        )
        days_list[6]["meals"][2]["side_dish_name"] = days_list[6]["meals"][2]["side"]["title"]

    # En Ciclo C futuro (S51+), diversificar frutas matutinas [R4.6], evitar 3x pollo [R6] y desacoplar entrada Sábado Comida [R10-DNA]
    if cycle_id == "C" and tw >= 51:
        # Diversificar frutas en Lunes y Miércoles Desayuno (sus preparados funcionales no llevan fruta)
        days_list[1]["meals"][0]["starter"] = _course(
            title="Copa Americana de Fresas con Nuez Pecana de la Granja, Semillas Mixtas y Nuez de la India",
            technique=f"american_strawberry_pecan_seed_cup_s{tw}",
            note="Diversidad frutal matutina ([R4.6]: fresas), 0% lácteos.",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresas con nuez pecana y nuez de la India.",
            texture="Jugoso y crujiente.",
            ccp="0% lácteos ([R2/R4.6]).",
            ingredients=[
                _ing("Fresas", 240, "g", CAT_FRUIT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Semillas y nueces mixtas", 60, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
            ],
            steps=[
                "Disponer las fresas cortadas en copas frías.",
                "Coronar con la nuez pecana de la granja, las semillas mixtas y la nuez de la India.",
            ],
        )
        days_list[1]["meals"][0]["starter_name"] = days_list[1]["meals"][0]["starter"]["title"]

        days_list[3]["meals"][0]["starter"] = _course(
            title="Copa Castellana de Zarzamoras con Nuez Pecana de la Granja, Semillas Mixtas y Almendras Fileteadas",
            technique=f"castilian_blackberry_pecan_almond_cup_s{tw}",
            note="Tercera fruta matutina distinta ([R4.6]: zarzamoras), 0% lácteos.",
            thermo="Servicio en frío a 6°C.",
            flavor="Zarzamoras con nuez pecana y almendra.",
            texture="Bayas enteras y crocancia noble.",
            ccp="0% lácteos ([R2/R4.6]).",
            ingredients=[
                _ing("Zarzamora", 240, "g", CAT_FRUIT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Semillas y nueces mixtas", 60, "g", CAT_FAT),
                _ing("Almendras fileteadas", 36, "g", CAT_FAT),
            ],
            steps=[
                "Disponer las zarzamoras en copas frías.",
                "Coronar con la nuez pecana de la granja, las semillas mixtas y las almendras fileteadas.",
            ],
        )
        days_list[3]["meals"][0]["starter_name"] = days_list[3]["meals"][0]["starter"]["title"]

        # Domingo Cena: Cazuela Suiza Lacto-Proteica (evita 3x pollo en la semana y elimina referencia histórica a 6 piezas cocidas)
        days_list[0]["meals"][2]["main"] = _course(
            title="Cazuela Suiza Gratinada de Queso Cottage, Queso Mozzarella y Queso Manchego sobre Láminas de Calabacita en Salsa Verde de Tomate y Yogur Griego",
            technique=f"swiss_green_tomatillo_three_cheese_zucchini_gratin_s{tw}",
            note="Escuela 1 (Mexicano de Autor): cazuela nocturna lacto-proteica (840 g de quesos de alto valor biológico) en salsa verde de tomate y yogur griego.",
            thermo="Gratinado al horno a 185°C por 12 minutos.",
            flavor="Salsa suiza de tomate verde y triple queso fundido.",
            texture="Capas tiernas de calabacita con costra dorada.",
            ccp="840 g proteicos reales (>= 660 g) y rotación limpia de lácteos.",
            archetype=f"heptagon_s{tw}_lacteo_cazuela_suiza_calabacita_nizu",
            ingredients=[
                _ing("Queso cottage", 480, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 240, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Tomate", 300, "g", CAT_VEG),
                _ing("Yogur griego", 120, "g", CAT_DAIRY),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Licuar el tomate verde cocido con el yogur griego y sal de mar.",
                "Alternar láminas de calabacita con el queso cottage en cazuela engrasada con aceite de coco, bañar con la salsa suiza, cubrir con mozzarella y manchego y gratinar.",
            ],
        )
        days_list[0]["meals"][2]["main_dish_name"] = days_list[0]["meals"][2]["main"]["title"]
        days_list[0]["meals"][2]["dish_name"] = days_list[0]["meals"][2]["main"]["title"]

        # Sábado Comida Starter: Ensalada de la Trattoria con Aceitunas Manzanilla y Ajonjolí (J < 0.60 contra S48)
        days_list[6]["meals"][1]["starter"] = _course(
            title="Ensalada de la Trattoria de Lechuga Romana, Aceitunas Manzanilla, Ajonjolí Tostado yVinagre de Vino Tinto".replace("yVinagre", "y Vinagre"),
            technique=f"trattoria_olive_sesame_romaine_salad_s{tw}",
            note="Ensalada mediterránea 0% lácteos con aceitunas manzanilla y aceite de oliva crudo ([R2]).",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga, aceitunas manzanilla y vinagre de vino tinto.",
            texture="Crujiente.",
            ccp="0% mantequilla ni lácteos ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Aceitunas manzanilla", 60, "g", CAT_SPICE),
                _ing("Ajonjolí", 30, "g", CAT_FAT),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocear la lechuga romana e incorporar los 60 g de aceitunas manzanilla y el ajonjolí.",
                "Aliñar en frío con el vinagre de vino tinto, el aceite de oliva extra virgen y sal de mar.",
            ],
        )
        # Sábado Cena (S51+): Reemplazar Sardinas nocturnas por Lomo de Atún en Agua (720 g) para cumplir regla circadiana [R6] (0 pescado azul en Cena)
        days_list[6]["meals"][2]["main"] = _course(
            title="Cazuela Siciliana de la Trattoria al Sartén de Lomo de Atún en Agua con Jitomate Asado, Aceitunas Manzanilla, Alcaparras y Queso Mozzarella",
            technique=f"sicilian_trattoria_tuna_olive_caper_skillet_s{tw}",
            note="Escuela 7 (Mare Nostrum): 720 g de lomo de atún en agua de digestión nocturna ligera al sartén con jitomate asado, aceitunas manzanilla, alcaparras y queso mozzarella (0% pescado azul en Cena [R6]).",
            thermo="Salteado suave a 165°C y fundido tapado por 4 minutos.",
            flavor="Mediterráneo siciliano de jitomate, aceitunas manzanilla, alcaparras y mozzarella.",
            texture="Lomo firme y jugoso con cubierta fundente.",
            ccp="720 g reales de Atún en agua (>= 660 g) y 0% pescado azul nocturno ([R6]).",
            archetype=f"heptagon_s{tw}_atun_siciliana_aceitunas_trattoria",
            ingredients=[
                _ing("Atún en agua", 720, "g", CAT_PROT),
                _ing("Queso mozzarella", 150, "g", CAT_DAIRY),
                _ing("Jitomate", 2, "piezas", CAT_VEG),
                _ing("Aceitunas manzanilla", 60, "g", CAT_SPICE),
                _ing("Alcaparras", 36, "g", CAT_SPICE),
                _ing("Aceite de coco", 30, "g", CAT_FAT),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Sofreír el ajo y el jitomate troceado en el aceite de coco neutro con las aceitunas manzanilla, las alcaparras y sal de mar.",
                "Incorporar el atún en agua drenado, cubrir con el queso mozzarella rallado y tapar 4 minutos a fuego suave.",
            ],
        )
        days_list[6]["meals"][2]["main_dish_name"] = days_list[6]["meals"][2]["main"]["title"]
        days_list[6]["meals"][2]["dish_name"] = days_list[6]["meals"][2]["main"]["title"]

    def _replace_word_ci(text: str, pattern: str, repl: str) -> str:
        return _re.sub(pattern, repl, text, flags=_re.IGNORECASE)

    def _strip_aroma_label_from_dish(dish: Dict[str, Any], ak: str) -> None:
        label_patterns = {
            "limones": [
                r",?\s*y\s+lim[oó]n\s+real(?:\s+de\s+la\s+granja)?",
                r",?\s*con\s+lim[oó]n\s+real(?:\s+de\s+la\s+granja)?",
                r"\s+al\s+lim[oó]n\s+real(?:\s+de\s+la\s+granja)?",
                r",?\s*lim[oó]n\s+real(?:\s+de\s+la\s+granja)?",
            ],
            "oregano": [
                r",?\s*y\s+or[eé]gano(?:\s+suave)?",
                r",?\s*al\s+or[eé]gano",
                r",?\s*or[eé]gano",
            ],
            "cilantro": [
                r",?\s*y\s+cilantro(?:\s+de\s+la\s+granja)?",
                r",?\s*con\s+cilantro(?:\s+de\s+la\s+granja)?",
                r",?\s*cilantro(?:\s+de\s+la\s+granja)?",
            ],
            "romero": [
                r",?\s*y\s+romero(?:\s+de\s+la\s+granja)?",
                r",?\s*al\s+romero(?:\s+de\s+la\s+granja)?",
                r",?\s*romero(?:\s+de\s+la\s+granja)?",
            ],
            "tomillo": [
                r",?\s*y\s+tomillo",
                r",?\s*al\s+tomillo",
                r",?\s*tomillo",
            ],
            "albahaca": [
                r",?\s*y\s+albahaca",
                r",?\s*albahaca",
            ],
            "achiote": [r",?\s*y\s+achiote", r",?\s*achiote"],
            "curcuma": [r",?\s*y\s+c[uú]rcuma", r",?\s*c[uú]rcuma"],
            "comino": [r",?\s*y\s+comino", r",?\s*comino"],
        }
        for pat in label_patterns.get(ak, []):
            dish["title"] = _re.sub(pat, "", dish.get("title", ""), flags=_re.IGNORECASE).strip()
            dish["note"] = _re.sub(pat, "", dish.get("note", ""), flags=_re.IGNORECASE).strip()
        dish["title"] = _re.sub(r"\s{2,}", " ", dish["title"]).strip(" ,")

    for day in days_list:
        day_aroma_used = {ak: 0 for ak in DOMINANT_AROMATIC_TOKENS}
        meals = day.get("meals", [])

        # 2 & 3 & 5. Sanitización térmica [R2], piso proteico [R5/R12], micro-dosis y cuarentena dinámica [R1]
        for m_idx, meal in enumerate(meals):
            for r_key, name_key in [("starter", "starter_name"), ("main", "main_dish_name"), ("side", "side_dish_name")]:
                dish = meal.get(r_key) or {}
                ings = dish.get("ingredients", [])
                # Reemplazar Queso doble crema fantasma y Fondo de res sin hueso; curar cuarentena/eliminados dinámicos
                for ing in ings:
                    inm = _strip_accents(ing.get("name", ""))
                    if "fondo de res" in inm and tw >= 49:
                        ing["name"] = "Fondo claro de pollo"
                        dish["title"] = _replace_word_ci(dish.get("title", ""), r"fondo\s+de\s+res(?:\s+casero)?", "Fondo Claro de Pollo")
                        dish["note"] = _replace_word_ci(dish.get("note", ""), r"fondo\s+de\s+res(?:\s+casero)?", "fondo claro de pollo")
                        dish["steps"] = [_replace_word_ci(s, r"fondo\s+de\s+res(?:\s+casero)?", "fondo claro de pollo") for s in dish.get("steps", [])]
                        inm = "fondo claro de pollo"
                    if "doble crema" in inm:
                        ing["name"] = "Queso mozzarella"
                        dish["title"] = _replace_word_ci(dish.get("title", ""), r"queso\s+doble\s+crema", "Queso Mozzarella")
                        dish["note"] = _replace_word_ci(dish.get("note", ""), r"queso\s+doble\s+crema", "queso mozzarella")
                        dish["steps"] = [_replace_word_ci(s, r"queso\s+doble\s+crema", "queso mozzarella") for s in dish.get("steps", [])]
                    elif inm in q_set or inm in del_p_set:
                        # Sustitución segura ante cuarentena/eliminación dinámica del usuario
                        if ing.get("category") == CAT_PROT:
                            ing["name"] = "Pechuga de pavo"
                        elif ing.get("category") == CAT_DAIRY:
                            ing["name"] = "Queso cottage"
                        elif ing.get("category") == CAT_FRUIT:
                            ing["name"] = "Fresas"
                        elif ing.get("category") == CAT_VEG:
                            ing["name"] = "Calabacitas"
                        else:
                            ing["name"] = "Sal de mar"
                            ing["amount"] = 6
                            ing["per_guest"] = 1
                            ing["unit"] = "g"

                # [R2] Convertir Aceite de oliva caliente (caldos o pasos de cocción) a Aceite de coco neutro
                has_olive = any("aceite de oliva" in _strip_accents(i.get("name", "")) for i in ings)
                if has_olive:
                    t_norm = _strip_accents(dish.get("title", ""))
                    is_hot_broth = any(hw in t_norm for hw in ("caldo", "consome", "sopa", "potaje", "veloute", "infusion", "tisana", "ponche"))
                    has_hot_step = False
                    for st_line in dish.get("steps", []):
                        st_s = _re.sub(
                            r"\b(fuera\s+del\s+fuego|retirar\s+del\s+fuego|apagar\s+el\s+fuego|en\s+frio|al\s+emplatar)\b",
                            "",
                            _strip_accents(st_line),
                        )
                        if "aceite de oliva" in st_s and HOT_COOKING_OLIVE_OIL_REGEX.search(st_s):
                            has_hot_step = True
                            break
                    if is_hot_broth or has_hot_step:
                        if r_key == "side" and m_idx == 1 and not is_hot_broth:
                            # En guarnición de comida al vapor/parrilla, aplicar el Aceite de oliva estrictamente en frío fuera del fuego
                            new_steps = []
                            for st_line in dish.get("steps", []):
                                st_n = _strip_accents(st_line)
                                if "aceite de oliva" in st_n and HOT_COOKING_OLIVE_OIL_REGEX.search(st_n):
                                    st_clean = _replace_word_ci(st_line, r"\b(saltear|brasear|dorar|sofre[ií]r|rehogar)\b", "Aliñar en frío fuera del fuego")
                                    new_steps.append(st_clean)
                                else:
                                    new_steps.append(st_line)
                            dish["steps"] = new_steps
                        else:
                            # Fusionar o convertir Aceite de oliva -> Aceite de coco neutro
                            existing_coco = next((i for i in ings if "aceite de coco" in _strip_accents(i.get("name", ""))), None)
                            new_ings = []
                            for i in ings:
                                if "aceite de oliva" in _strip_accents(i.get("name", "")):
                                    if existing_coco is not None and existing_coco is not i:
                                        existing_coco["amount"] = round(float(existing_coco["amount"]) + float(i.get("amount", 18)), 2)
                                        existing_coco["per_guest"] = round(float(existing_coco["amount"]) / 6.0, 4)
                                        continue
                                    i["name"] = "Aceite de coco"
                                    i["unit"] = "g"
                                new_ings.append(i)
                            dish["ingredients"] = new_ings
                            dish["title"] = _replace_word_ci(dish.get("title", ""), r"aceite\s+de\s+oliva(?:\s+extra\s+virgen|\s+vevo)?", "Aceite de Coco")
                            dish["note"] = _replace_word_ci(dish.get("note", ""), r"aceite\s+de\s+oliva(?:\s+extra\s+virgen|\s+vevo)?", "aceite de coco neutro")
                            dish["steps"] = [
                                _replace_word_ci(s, r"aceite\s+de\s+oliva(?:\s+extra\s+virgen|\s+vevo)?", "aceite de coco neutro")
                                for s in dish.get("steps", [])
                            ]

                # [R5/R12] Piso proteico >= 660 g en fuertes de Comida/Cena
                if r_key == "main" and m_idx in (1, 2):
                    animal_ings = []
                    dairy_ings = []
                    tot_animal = 0.0
                    tot_dairy = 0.0
                    for i in dish.get("ingredients", []):
                        inm = _strip_accents(i.get("name", ""))
                        iu = _strip_accents(i.get("unit", "g"))
                        amt = float(i.get("amount", 0.0) or 0.0)
                        if "pollo entero" in inm and "piez" in iu:
                            tot_animal += amt * 1800.0
                        elif any(
                            pk in inm
                            for pk in (
                                "flat steak", "carne molida", "salmon", "mojarra", "pavo",
                                "pollo", "atun", "sardina",
                            )
                        ):
                            tot_animal += amt
                            animal_ings.append(i)
                        elif any(
                            dk in inm
                            for dk in ("queso cottage", "queso mozzarella", "queso manchego", "queso ricotta")
                        ):
                            tot_dairy += amt
                            dairy_ings.append(i)
                    eff_tot_p = tot_animal if (tw >= 49 and tot_animal > 0) else (tot_animal + tot_dairy)
                    cand_ings = animal_ings if (tw >= 49 and animal_ings) else (animal_ings + dairy_ings)
                    if eff_tot_p < 660.0 and cand_ings:
                        deficit = 720.0 - eff_tot_p
                        primary_p = max(cand_ings, key=lambda x: float(x.get("amount", 0.0) or 0.0))
                        primary_p["amount"] = int(round(float(primary_p["amount"]) + deficit))
                        primary_p["per_guest"] = round(float(primary_p["amount"]) / 6.0, 4)

                meal[name_key] = dish.get("title", "")
                if r_key == "main":
                    meal["dish_name"] = dish.get("title", "")

        # 4. [R4-AROMA] Desduplicación determinística intra-servicio e intra-día (prioridad: Ponche Navideño / Funcional > Main > Side > Starter)
        for m_idx, meal in enumerate(meals):
            role_priority = ["side", "main", "starter"] if m_idx in (0, 2) else ["main", "starter", "side"]
            for ak, a_toks in DOMINANT_AROMATIC_TOKENS.items():
                present_roles = []
                for r_key in role_priority:
                    d_obj = meal.get(r_key) or {}
                    if any(any(tk in _strip_accents(i.get("name", "")) for tk in a_toks) for i in d_obj.get("ingredients", [])):
                        present_roles.append(r_key)
                if not present_roles:
                    continue
                # Verificar tope diario para oregano (<=1) y limones (<=2)
                daily_cap = 1 if ak == "oregano" else (2 if ak == "limones" else 99)
                keep_role = None
                if day_aroma_used[ak] < daily_cap:
                    keep_role = present_roles[0]
                    day_aroma_used[ak] += 1
                else:
                    # Si el Ponche Navideño exento lleva limón, preservarlo y liberar de otro tiempo previo si hiciera falta
                    if m_idx == 0 and "side" in present_roles and is_holiday_christmas_punch_exempt(meal.get("side") or {}, tw):
                        keep_role = "side"

                for r_key in present_roles:
                    if r_key == keep_role:
                        continue
                    d_obj = meal.get(r_key) or {}
                    if m_idx == 0 and r_key == "side" and is_holiday_christmas_punch_exempt(d_obj, tw):
                        continue
                    filtered_ings = [
                        i for i in d_obj.get("ingredients", [])
                        if not any(tk in _strip_accents(i.get("name", "")) for tk in a_toks)
                    ]
                    if ak == "limones" and r_key in ("starter", "side") and m_idx in (1, 2):
                        if not any("vinagre" in _strip_accents(i.get("name", "")) for i in filtered_ings) and "ensalada" in _strip_accents(d_obj.get("title", "")):
                            filtered_ings.append(_ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE))
                    if not filtered_ings:
                        filtered_ings.append(_ing("Sal de mar", 6, "g", CAT_SPICE))
                    d_obj["ingredients"] = filtered_ings
                    _strip_aroma_label_from_dish(d_obj, ak)
                    name_field = {"starter": "starter_name", "main": "main_dish_name", "side": "side_dish_name"}[r_key]
                    meal[name_field] = d_obj["title"]
                    if r_key == "main":
                        meal["dish_name"] = d_obj["title"]

        # 6. [R11-EGM] Adjuntar comandas unificadas para 👩‍🍳 Modo Cocinero y macros bromatológicos reales (Ciclo A S49+)
        for meal in meals:
            if tw >= 49 and cycle_id == "A":
                from app.services.nutrition_engine import compute_meal_bromatological_macros
                macros_real = compute_meal_bromatological_macros(meal, diners=6)
                meal["fat_g"] = macros_real["fat_g"]
                meal["protein_g"] = macros_real["protein_g"]
                meal["net_carbs_g"] = macros_real["net_carbs_g"]
                meal["fiber_g"] = macros_real["fiber_g"]
            meal["starter_recipe"] = build_cook_mode_typed_recipe(meal.get("starter"))
            meal["main_recipe"] = build_cook_mode_typed_recipe(meal.get("main"))
            meal["side_recipe"] = build_cook_mode_typed_recipe(meal.get("side"))

    return days_list


def _build_heptagon_cycle_a_s49_surgical_days(
    day_entries: List[Dict[str, Any]],
    target_week: int = 49,
) -> List[Dict[str, Any]]:
    """
    Arquitectura Quirúrgica Certificada para Semana 49 (29 Nov al 05 Dic 2026) y Ciclo A futuro (S53+):
      1. Preserva 100% intacto `pantry_live_state.json` (`seq=297010`): 0 `Fondo de res`, 0 `Hojas de laurel`,
         `Tomillo <= 8 g`, `Alcaparras <= 110 g`, `Hierbas finas <= 13 g`, `Pistaches <= 50 g`, `Leche de coco <= 500 ml`,
         `Almendras fileteadas <= 100 g`, `Atún en agua = 1,400 g` (100% rotado a $0), `Sardinas = 800 g` ($0) y
         0 micro-compras `< 15 g/ml` en `#v-shop`.
      2. Reemplaza al 100% los platos clonados de S46–S48 (`Jaccard < 0.50` y 0 colisiones nominales) y elimina la doble Focaccia.
      3. Reemplaza los 4 preparados funcionales infractores (`0` Té Chai, `0` Manzanilla, `Jamaica` exclusiva en `R#57` Ponche Navideño).
      4. `Sardinas` exclusivamente en Comida (`14:30 hrs`), 7 Cenas ligeras (`0` pescado azul / `0` carne roja),
         piso proteico animal real `>= 660 g/6p` en los 14 fuertes de Comida y Cena, topes diarios estrictos
         (`Romero <= 1`, `Orégano <= 1`, `Cúrcuma <= 1`, `Cilantro <= 1`, `Limones <= 2`) y 0 ingredientes fantasma en `steps[]`.
      5. Macros bromatológicos calculados dinámicamente por ingrediente real (`compute_meal_bromatological_macros`).
    """
    from app.services.nutrition_engine import compute_meal_bromatological_macros

    tw = int(target_week)
    schools_ordered = sorted(SEVEN_CULINARY_SCHOOLS.values(), key=lambda x: x["school_index"])

    def _dyn_meal(m_type: str, t_str: str, st: Dict[str, Any], mn: Dict[str, Any], sd: Dict[str, Any]) -> Dict[str, Any]:
        tmp = {"starter": st, "main": mn, "side": sd}
        mac = compute_meal_bromatological_macros(tmp, diners=6)
        m_obj = _meal(m_type, t_str, mac["fat_g"], mac["protein_g"], mac["net_carbs_g"], mac["fiber_g"], starter=st, main=mn, side=sd)
        m_obj["starter_recipe"] = build_cook_mode_typed_recipe(st)
        m_obj["main_recipe"] = build_cook_mode_typed_recipe(mn)
        m_obj["side_recipe"] = build_cook_mode_typed_recipe(sd)
        return m_obj

    cottage_step = (
        "🥣 Preparación del Queso Cottage (Textura Pasta Tipo Ricotta): Coloque el Queso cottage en un colador fino "
        "durante 2 minutos para escurrir el exceso de suero líquido y después licúelo o procéselo durante 10 a 15 segundos; "
        "obtendrá una pasta tersa y sin grumos para su platillo."
    )

    # =========================================================================
    # DÍA 0 (DOMINGO 29 NOV) — 🇲🇽 ESCUELA 1: MEXICANO DE AUTOR (Nizú)
    # Vegs: Des(nopales) | Com(ejotes) | Cen(lechuga, pepino, champinon, espinacas)
    # Aromas: Des(albahaca, limones) | Com(cilantro, limones, oregano) | Cen(romero)
    # =========================================================================
    d0_b = _dyn_meal(
        "Desayuno", "08:30",
        st=_course(
            title="Espejo Nizú de Zarzamora a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique=f"nizu_vanilla_blackberry_nut_mirror_s{tw}",
            note="Entrada matutina libre de lácteos ([R4.6]) con zarzamora perfumada a la vainilla, semillas y nueces mixtas, nuez de la India y nuez pecana de la granja.",
            thermo="Servicio en frío a 6°C para preservar antocianinas.",
            flavor="Zarzamora a la vainilla con semillas mixtas, nuez pecana y nuez de la India.",
            texture="Bayas firmes con crocancia oleaginosa.",
            ccp="Cero lácteos en la entrada frutal ([R4.6]) y cero ingredientes no declarados.",
            ingredients=[
                _ing("Zarzamora", 150, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Disponga la zarzamora desinfectada en copas frías y perfúmela con el extracto de vainilla.",
                "Corone con las semillas y nueces mixtas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        mn=_course(
            title="Huevos al Comal Estilo Nizú sobre Medallones de Calabacita Dorados en Mantequilla con Salsa Cremosa de Crema Ácida, Queso Manchego y Ajonjolí Tostado",
            technique=f"nizu_comal_eggs_zucchini_sour_cream_manchego_s{tw}",
            note="Escuela 1 (Mexicano de Autor): 18 huevos al comal sobre medallones de calabacita dorados en mantequilla, bañados en salsa cremosa de crema ácida, queso manchego y ajonjolí tostado.",
            thermo="Dorado de calabacitas a 175°C y fusión suave de crema ácida y manchego a 78°C con huevos tiernos en mantequilla.",
            flavor="Calabacitas a la mantequilla con riqueza láctea de crema ácida, queso manchego y ajonjolí tostado.",
            texture="Yemas cremosas y claras tiernas bajo emulsión aterciopelada con toque de ajonjolí.",
            ccp="Exactamente 3 huevos por comensal ([R5/R12]) y huella 100% inédita en ventana S46–S49 ([R10-DNA]).",
            archetype=f"heptagon_s{tw}_huevo_comal_calabacita_ajonjoli_nizu",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Calabacitas", 240, "g", CAT_VEG),
                _ing("Crema ácida", 150, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Mantequilla", 54, "g", CAT_FAT),
                _ing("Ajonjolí", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Dore los medallones de calabacita en la mitad de la mantequilla con sal de mar y dispóngalos como base.",
                "Caliente suavemente la crema ácida con el queso manchego rallado hasta integrar una salsa tersa.",
                "Cocine los 18 huevos al comal con el resto de la mantequilla y pimienta negra, móntelos sobre las calabacitas, bañe con la salsa y espolvoree el ajonjolí tostado.",
            ],
        ),
        sd=_course(
            title="Néctar Prensado de Fresas, Albahaca y Limón Real (6°C) con 33Plus®",
            technique=f"pressed_strawberry_basil_nectar_33plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional matutino 1/7 en frío con fresas, hojas de albahaca, limón real y 33Plus®.",
            thermo="Licuado en frío a 6°C (<= 55°C).",
            flavor="Fresas con albahaca y limón real de la granja.",
            texture="Néctar sedoso a 6°C.",
            ccp="Integrar 33Plus® (30 g) a 6°C fuera de calor.",
            ingredients=[
                _ing("Fresas", 150, "g", CAT_FRUIT),
                _ing("Albahaca", 12, "g", CAT_SPICE),
                _ing("Limones", 36, "g", CAT_VEG),
                _ing("Agua purificada", 780, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licúe en frío las fresas con las hojas de albahaca, el jugo de limón real y el agua purificada helada.",
                "Integre los 30 g de 33Plus® en pulso corto y sirva de inmediato a 6°C.",
            ],
        ),
    )

    d0_l = _dyn_meal(
        "Comida", "14:30",
        st=_course(
            title="Consomé Tatemado de Jitomate, Cebolla y Ajo en Fondo Claro de Pollo al Aceite de Coco",
            technique=f"charred_tomato_garlic_chicken_consomme_s{tw}",
            note="Consomé limpio sin lácteos ([R2]) elaborado con fondo claro de pollo casero, jitomate, cebolla y ajo tatemados en aceite de coco neutro.",
            thermo="Asado de jitomate, cebolla y ajo e infusión a 90°C por 8 minutos.",
            flavor="Notas tatemadas de jitomate y ajo en fondo claro de pollo.",
            texture="Caldo diáfano y reconfortante.",
            ccp="Cero lácteos ni aceite de oliva en cocción caliente ([R2]).",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Tateme el jitomate, la cebolla y los dientes de ajo en el aceite de coco neutro.",
                "Vierta el fondo claro de pollo con la sal de mar, hierva suavemente durante 8 minutos y sirva caliente.",
            ],
        ),
        mn=_course(
            title="Medallones de Pechuga de Pavo Asados al Comal Estilo Nizú en Mole Blanco de Nuez Pecana, Semillas Mixtas, Tomate, Cilantro y Aguacate Hass",
            technique=f"nizu_pecan_seed_green_tomatillo_turkey_medallions_s{tw}",
            note="Escuela 1 (Mexicano de Autor): 720 g de medallones de pechuga de pavo sellados en aceite de coco, bañados en mole terso de nuez pecana de la granja, semillas mixtas, tomate verde y cilantro con aguacate Hass.",
            thermo="Sellado al comal a 175°C (centro a 74°C) y napado suave a 82°C.",
            flavor="Mole mexicano de nuez pecana, semillas mixtas, tomate asado y cilantro con aguacate Hass.",
            texture="Pavo jugoso cubierto por emulsión espesa de frutos secos.",
            ccp="Piso proteico real de 720 g (>= 660 g) y única presencia diaria de aguacate ([R5]).",
            archetype=f"heptagon_s{tw}_pavo_mole_pecana_tomate_nizu",
            ingredients=[
                _ing("Pechuga de pavo", 720, "g", CAT_PROT),
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Tomate", 240, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Aceite de coco", 48, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Selle los medallones de pechuga de pavo en la mitad del aceite de coco neutro con sal de mar hasta alcanzar 74°C internos.",
                "Tueste ligeramente la nuez pecana y las semillas y nueces mixtas en el resto del aceite de coco y licúelas con el tomate cocido y el cilantro de la granja.",
                "Bañe los medallones calientes con la salsa tersa y acompañe con láminas de aguacate Hass.",
            ],
        ),
        sd=_course(
            title="Ejotes Tiernos al Vapor Aliñados en Frío con Limón Real, Orégano y Aceite de Oliva Extra Virgen",
            technique=f"steamed_green_beans_cold_evoo_oregano_s{tw}",
            note="Primera guarnición vegetal única de Comida ([R4-SIDE] 1/7: ejotes), 0% lácteos y aceite de oliva aplicado estrictamente en frío ([R2]).",
            thermo="Cocción al vapor a 96°C por 5 minutos y aliño fuera del fuego.",
            flavor="Ejotes al dente con limón real, orégano y aceite de oliva extra virgen.",
            texture="Crujientes y jugosos.",
            ccp="Aplicar el aceite de oliva estrictamente fuera del fuego ([R2]).",
            ingredients=[
                _ing("Ejotes", 300, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 48, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cueza los ejotes al vapor durante 5 minutos manteniendo su firmeza.",
                "Retire del fuego y aliñe en frío con el jugo de limón real, el orégano, el aceite de oliva extra virgen y la sal de mar.",
            ],
        ),
    )

    d0_d = _dyn_meal(
        "Cena", "20:00",
        st=_course(
            title="Ensalada Nocturna de Lechuga Romana y Pepino en Rodajas Finas al Vinagre de Vino Tinto y Aceite de Oliva",
            technique=f"romaine_cucumber_red_wine_vinaigrette_s{tw}",
            note="Entrada ligera nocturna 0% lácteos ([R2]) de lechuga romana y pepino aliñada en frío con vinagre de vino tinto y aceite de oliva extra virgen.",
            thermo="Emplatado en frío a 8°C.",
            flavor="Lechuga romana y pepino con vinagreta de vino tinto y aceite de oliva.",
            texture="Crujiente y ligera.",
            ccp="Cero lácteos y aceite de oliva en crudo ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 48, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocee las hojas de lechuga romana y corte el pepino en rodajas finas.",
                "Aderece en frío al momento de servir con el vinagre de vino tinto, el aceite de oliva extra virgen y la sal de mar.",
            ],
        ),
        mn=_course(
            title="Dobladitas Keto en Costra Dorada de Queso Manchego al Comal Rellenas de Pollo Entero Deshebrado, Champiñones al Ajo, Espinacas, Queso Cottage, Queso Mozzarella y Nuez Pecana",
            technique=f"keto_manchego_dobladitas_whole_chicken_mushroom_s{tw}",
            note="Escuela 1 (Mexicano de Autor): cocción del pollo entero (1 pieza ~1,800 g -> carne limpia deshebrada >= 900 g para las dobladitas + habilitación real del Fondo claro de pollo casero a $0 para la semana) con champiñones, espinacas, queso cottage, mozzarella y nuez pecana en costra de queso manchego.",
            thermo="Cocción limpia del ave en agua purificada para obtener fondo claro casero y dorado de costra de manchego en comal a 175°C.",
            flavor="Pollo deshebrado jugoso con champiñones al ajo, espinacas y quesos fundidos.",
            texture="Exterior dorado crujiente de queso manchego e interior cremoso.",
            ccp="1 pieza entera de Pollo entero (>= 660 g reales de ave) y reserva del fondo claro casero filtrado.",
            archetype="dobladitas_ines_champinon",
            ingredients=[
                _ing("Pollo entero", 1, "piezas", CAT_PROT),
                _ing("Champiñón", 250, "g", CAT_VEG),
                _ing("Espinacas", 300, "g", CAT_VEG),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso manchego", 180, "g", CAT_DAIRY),
                _ing("Queso mozzarella", 120, "g", CAT_DAIRY),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Aceite de coco", 42, "g", CAT_FAT),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                cottage_step,
                "Cueza el pollo entero en agua purificada, deshebre la totalidad de su carne noble (pechuga, muslos y piernas) y cuele el caldo limpio reservándolo como Fondo claro de pollo casero para la semana.",
                "Saltee el pollo deshebrado con el ajo picado, los champiñones fileteados y las espinacas en el aceite de coco neutro con sal de mar y pimienta negra; integre la pasta tersa de queso cottage, el queso mozzarella y la nuez pecana picada.",
                "Forme discos de queso manchego rallado sobre el comal caliente hasta dorar ligeramente, rellene con el guiso y doble en media luna.",
            ],
        ),
        sd=_course(
            title="Gelatina Nocturna Cristalina de Anís Estrella, Romero de la Granja y Vainilla (4°C) con 34Plus®",
            technique=f"star_anise_rosemary_crystal_night_gelatin_34plus_s{tw}",
            serving_temp_c="4°C",
            note="Preparado funcional nocturno 1/7 (0% Teína, 0% Manzanilla) en gel de colágeno con anís estrella, romero de la granja y 34Plus®.",
            thermo="Infusión previa, disolución de grenetina y templado bajo 40°C antes de integrar 34Plus®.",
            flavor="Notas balsámicas suaves de anís estrella, romero y vainilla.",
            texture="Gel cristalino firme a 4°C.",
            ccp="Integrar 34Plus® (30 g) por debajo de 40°C y refrigerar a 4°C ([R8]).",
            ingredients=[
                _ing("Grenetina", 18, "g", CAT_SPICE),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Romero", 4, "g", CAT_VEG),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 840, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione el anís estrella y el romero de la granja en una fracción caliente del agua purificada, cuele, disuelva la grenetina previamente hidratada y mezcle con el resto del agua fría y el extracto de vainilla.",
                "Verifique temperatura inferior a 40°C, disuelva los 30 g de 34Plus® y refrigere en copas hasta cuajar a 4°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 1 (LUNES 30 NOV) — 🇺🇸 ESCUELA 2: BRUNCH & GRILL AMERICANO CLÁSICO
    # Vegs: Des(espinacas) | Com(lechuga, brocoli) | Cen(calabacitas, champinon)
    # Aromas: Com(limones, oregano)
    # =========================================================================
    d1_b = _dyn_meal(
        "Desayuno", "08:30",
        st=_course(
            title="Copa de Granadas de la Granja a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique=f"american_vanilla_pomegranate_pecan_cup_s{tw}",
            note="Entrada matutina 0% lácteos ([R4.6]) de rubíes de granada de la granja a la vainilla con semillas mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Arilos de granada con vainilla y mezcla crujiente de nueces.",
            texture="Jugoso y crocante.",
            ccp="Cero lácteos en la entrada frutal ([R4.6]).",
            ingredients=[
                _ing("Granadas", 150, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Desgrane las granadas de la granja y perfume los arilos con el extracto de vainilla en tazones fríos.",
                "Añada las semillas y nueces mixtas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        mn=_course(
            title="Tortitas Americanas de Huevo y Queso Philadelphia a la Plancha sobre Espinacas Salteadas a la Mantequilla con Queso Parmesano y Nuez Pecana",
            technique=f"american_griddle_philadelphia_egg_patties_spinach_s{tw}",
            note="Escuela 2 (Brunch Americano): medallones esponjosos de 18 huevos batidos con queso Philadelphia dorados a la plancha sobre espinacas a la mantequilla, queso parmesano y nuez pecana tostada.",
            thermo="Salteado previo de espinacas y cocción en plancha a 165°C.",
            flavor="Mantequilla de pastoreo, espinacas al ajo, queso Philadelphia y queso parmesano madurado.",
            texture="Tortitas suaves de huevo y Philadelphia con espinacas tiernas y toque crujiente de nuez pecana.",
            ccp="18 huevos exactos ([R5/R12]) y huella 100% disjunta en ventana de 4 semanas ([R10-DNA]).",
            archetype=f"heptagon_s{tw}_huevo_plancha_espinaca_parmesano_ihop",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Espinacas", 300, "g", CAT_VEG),
                _ing("Queso Philadelphia", 180, "g", CAT_DAIRY),
                _ing("Queso parmesano", 50, "g", CAT_DAIRY),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltee las espinacas con el ajo picado en la mitad de la mantequilla y dispóngalas calientes en los platos.",
                "Bata los 18 huevos con el queso Philadelphia, la sal de mar y la pimienta negra, dore las tortitas en la plancha con el resto de la mantequilla y corone con el queso parmesano y la nuez pecana picada.",
            ],
        ),
        sd=_course(
            title="Batido Matutino de Nuez Pecana de la Granja, Leche de Coco y Canela (8°C) con 33Plus®",
            technique=f"pecan_coconut_morning_smoothie_33plus_s{tw}",
            serving_temp_c="8°C",
            note="Preparado funcional matutino 2/7 energético cetogénico en frío con nuez pecana de la granja, leche de coco de alacena y 33Plus®.",
            thermo="Licuado en frío a 8°C (<= 55°C).",
            flavor="Nuez pecana tostada y leche de coco a la canela.",
            texture="Batido cremoso a 8°C.",
            ccp="Integrar 33Plus® (30 g) en frío.",
            ingredients=[
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Leche de coco", 180, "ml", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Agua purificada", 540, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Licúe la nuez pecana tostada con la leche de coco fría, el agua purificada y la canela molida.",
                "Integre los 30 g de 33Plus® y sirva a 8°C.",
            ],
        ),
    )

    d1_l = _dyn_meal(
        "Comida", "14:30",
        st=_course(
            title="Ensalada House Grill de Lechuga Romana con Jitomate, Alcaparras, Limón Real y Aceite de Oliva Extra Virgen",
            technique=f"house_grill_romaine_caper_salad_s{tw}",
            note="Ensalada verde americana 0% lácteos ([R2]) con alcaparras de alacena, limón real y aceite de oliva crudo.",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga romana y jitomate con alcaparras y limón real.",
            texture="Hojas enteras y crujientes.",
            ccp="Cero lácteos ni mantequilla en la entrada ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Alcaparras", 26, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 36, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocee la lechuga romana y corte el jitomate en gajos regulares.",
                "Aliñe en frío con las alcaparras, el jugo de limón real, el aceite de oliva extra virgen y la sal de mar.",
            ],
        ),
        mn=_course(
            title="Medallones Grill Steakhouse de Flat Steak a la Plancha con Mantequilla Maître d'Hôtel a la Mostaza y Hierbas Finas, Cebolla Dorada y Aguacate Hass",
            technique=f"steakhouse_grill_flat_steak_mustard_herb_butter_s{tw}",
            note="Escuela 2 (Grill Americano): 720 g de medallones de flat steak sellados a la plancha con mantequilla compuesta de mostaza y hierbas finas, cebolla dorada y abanico de aguacate Hass (100% inédito en ventana S46–S49).",
            thermo="Sellado en plancha de hierro a 200°C y reposo con mantequilla compuesta.",
            flavor="Corte de res jugoso con mantequilla a la mostaza, hierbas finas y aguacate Hass.",
            texture="Exterior caramelizado e interior tierno.",
            ccp="720 g reales de Flat steak (>= 660 g) y única presencia diaria de aguacate ([R5]).",
            archetype=f"heptagon_s{tw}_res_medallones_mostaza_maitre_ihop",
            ingredients=[
                _ing("Flat steak", 720, "g", CAT_PROT),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mantequilla", 54, "g", CAT_FAT),
                _ing("Mostaza", 60, "g", CAT_SPICE),
                _ing("Hierbas finas", 4, "g", CAT_SPICE),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Acreme la mitad de la mantequilla con la mostaza y las hierbas finas; dore la cebolla fileteada y el ajo picado en la plancha con el resto de la mantequilla.",
                "Selle los medallones de flat steak sazonados con sal con ajo y pimienta negra a fuego alto, corone fuera del fuego con la mantequilla a la mostaza y acompañe con láminas de aguacate Hass.",
            ],
        ),
        sd=_course(
            title="Floretes de Brócoli al Vapor Aliñados en Frío con Orégano y Aceite de Oliva Extra Virgen",
            technique=f"steamed_broccoli_cold_evoo_oregano_s{tw}",
            note="Segunda guarnición vegetal única de Comida ([R4-SIDE] 2/7: brócoli), 0% lácteos y aceite de oliva crudo ([R2]).",
            thermo="Vapor por 4 minutos y aliño en frío.",
            flavor="Brócoli tierno con orégano y aceite de oliva extra virgen.",
            texture="Floretes firmes al dente.",
            ccp="Cero cocción del aceite de oliva ([R2]).",
            ingredients=[
                _ing("Brócoli", 540, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 36, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cueza los floretes de brócoli al vapor durante 4 minutos.",
                "Retire del fuego y aderece en frío con el aceite de oliva extra virgen, el orégano y la sal de mar.",
            ],
        ),
    )

    d1_d = _dyn_meal(
        "Cena", "20:00",
        st=_course(
            title="Caldo Claro Americano de Fondo de Pollo con Dados Tiernos de Calabacita al Aceite de Coco",
            technique=f"american_clear_chicken_zucchini_broth_s{tw}",
            note="Consomé nocturno reconfortante 0% lácteos ([R2]) con calabacitas tiernas en fondo claro de pollo casero.",
            thermo="Hervor suave a 90°C por 6 minutos.",
            flavor="Fondo claro de pollo limpio con dados de calabacita.",
            texture="Caldo ligero de fácil digestión nocturna.",
            ccp="Cero lácteos ni ingredientes no declarados ([R2/R7]).",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Calabacitas", 240, "g", CAT_VEG),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Hierva suavemente el fondo claro de pollo con los dados de calabacita y la sal de mar durante 6 minutos.",
                "Integre el aceite de coco neutro al apagar el fuego y sirva caliente.",
            ],
        ),
        mn=_course(
            title="Fricasé Country Americano al Sartén de Fajitas de Pechuga de Pavo con Champiñones Laminados en Velouté Blanca de Queso Cottage, Crema Ácida y Queso Manchego Fundido",
            technique=f"american_skillet_turkey_mushroom_cream_fricassee_s{tw}",
            note="Escuela 2 (Comfort Americano): 720 g de fajitas de pechuga de pavo salteadas al sartén con champiñones al ajo en velouté blanca de queso cottage procesado, crema ácida y queso manchego fundido (0% zoodles).",
            thermo="Salteado en mantequilla a 175°C y fundido suave tapado al sartén a 150°C por 4 minutos.",
            flavor="Pavo jugoso y champiñones en salsa cremosa de cottage, crema ácida y manchego.",
            texture="Interior aterciopelado con cubierta fundente.",
            ccp="720 g reales de Pechuga de pavo (>= 660 g) y digestión nocturna sin carne roja ni pescado azul ([R6]).",
            archetype=f"heptagon_s{tw}_pavo_fricase_country_champinon_ihop",
            ingredients=[
                _ing("Pechuga de pavo", 720, "g", CAT_PROT),
                _ing("Champiñón", 280, "g", CAT_VEG),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Crema ácida", 180, "g", CAT_DAIRY),
                _ing("Queso manchego", 150, "g", CAT_DAIRY),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                cottage_step,
                "Dore las fajitas de pechuga de pavo y los champiñones laminados en la mantequilla con el ajo picado, la sal con ajo y la pimienta negra.",
                "Incorpore la pasta tersa de queso cottage y la crema ácida a fuego bajo, cubra con el queso manchego rallado y tape la sartén 4 minutos hasta fundir.",
            ],
        ),
        sd=_course(
            title="Cheesecake Deconstruido Nocturno de Queso Cottage, Almendra Fileteada y Canela (6°C) con 34Plus®",
            technique=f"deconstructed_cottage_almond_night_cheesecake_34plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional nocturno 2/7 (0% Teína) de caseína lenta sobre almendra fileteada de alacena con 34Plus®.",
            thermo="Procesado en frío a 6°C (<= 58°C).",
            flavor="Queso cottage sedoso con almendra tostada y canela.",
            texture="Crema espesa de cuchara con base crujiente a 6°C.",
            ccp="Integrar 34Plus® (30 g) en frío.",
            ingredients=[
                _ing("Queso cottage", 360, "g", CAT_DAIRY),
                _ing("Almendras fileteadas", 50, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Agua purificada", 300, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Disponga las almendras fileteadas tostadas con la canela molida en la base de 6 copas frías.",
                "Procese en frío el queso cottage con el agua purificada y los 30 g de 34Plus® hasta punto de seda y corone las copas a 6°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 2 (MARTES 01 DIC) — 🌴 ESCUELA 3: SURESTE YUCATECO-TABASQUEÑO
    # Vegs: Des(none: jitomate) | Com(lechuga, pepino, nopales) | Cen(brocoli, espinacas)
    # Aromas: Des(cilantro, anis) | Com(limones, oregano) | Cen(limones, anis)
    # =========================================================================
    d2_b = _dyn_meal(
        "Desayuno", "08:30",
        st=_course(
            title="Carpaccio de Fresas a la Canela con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique=f"southeast_cinnamon_strawberry_carpaccio_s{tw}",
            note="Entrada matutina 0% lácteos ([R4.6]) de fresas laminadas a la canela con nueces y semillas.",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresas con canela molida, nuez pecana y nuez de la India.",
            texture="Láminas jugosas con crocancia noble.",
            ccp="Cero lácteos en entrada frutal ([R4.6]).",
            ingredients=[
                _ing("Fresas", 180, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Filetee las fresas en láminas tipo carpaccio y espolvoree la canela molida.",
                "Distribuya encima las semillas y nueces mixtas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        mn=_course(
            title="Huevos de Hacienda Yucateca al Comal sobre Espejo de Sikil Pak Cetogénico de Ajonjolí Tostado, Nuez Pecana, Jitomate Asado y Cilantro con Queso Mozzarella",
            technique=f"yucatecan_sikil_pak_sesame_pecan_eggs_s{tw}",
            note="Escuela 3 (Alta Cocina del Sureste): 18 huevos al comal en mantequilla servidos sobre espejo tibio de Sikil Pak cetogénico (emulsión maya de ajonjolí tostado, nuez pecana de la granja, jitomate asado y cilantro) coronados con queso mozzarella.",
            thermo="Tostado aromático de ajonjolí y nuez pecana a 160°C y cocción de huevos en mantequilla a 145°C.",
            flavor="Recado maya aterciopelado de ajonjolí tostado, nuez pecana, jitomate asado y cilantro.",
            texture="Espejo denso de semillas con huevos tiernos y mozzarella fundente.",
            ccp="100% inédito en ventana S46–S49 (0% Motuleños) y rotación exacta de ajonjolí de alacena.",
            archetype=f"heptagon_s{tw}_huevo_sikil_pak_ajonjoli_sureste",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Ajonjolí", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Jitomate", 2, "piezas", CAT_VEG),
                _ing("Queso mozzarella", 150, "g", CAT_DAIRY),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Tueste en seco el ajonjolí y la nuez pecana de la granja, y muélalos con los jitomates asados, el cilantro y la sal de mar hasta obtener un espejo terso de Sikil Pak.",
                "Cocine los 18 huevos al comal con la mantequilla, móntelos sobre el espejo caliente de Sikil Pak y corone con el queso mozzarella.",
            ],
        ),
        sd=_course(
            title="Infusión Fría Rubí de Granada de la Granja y Anís Estrella (6°C) con 33Plus®",
            technique=f"pomegranate_star_anise_chilled_infusion_33plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional matutino 3/7 antioxidante en frío con granada de la granja y 33Plus®.",
            thermo="Infusión previa enfriada a 6°C (<= 55°C).",
            flavor="Granada de la granja y anís estrella.",
            texture="Infusión cristalina con arilos rubí a 6°C.",
            ccp="Integrar 33Plus® (30 g) a 6°C.",
            ingredients=[
                _ing("Granadas", 150, "g", CAT_FRUIT),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Agua purificada", 840, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione el anís estrella en 180 ml de agua purificada caliente, cuele y enfríe con el resto del agua helada.",
                "Disuelva los 30 g de 33Plus® en frío y sirva sobre los arilos de granada a 6°C.",
            ],
        ),
    )

    d2_l = _dyn_meal(
        "Comida", "14:30",
        st=_course(
            title="Ensalada Costera del Sureste de Lechuga Romana y Pepino en Medias Lunas al Vinagre de Vino Tinto y Aceite de Oliva",
            technique=f"southeast_romaine_cucumber_vinaigrette_s{tw}",
            note="Entrada ligera 0% lácteos ([R2]) para abrir el servicio diurno de salmón.",
            thermo="Emplatado en frío a 8°C.",
            flavor="Lechuga romana y pepino con vinagre de vino tinto y aceite de oliva extra virgen.",
            texture="Crujiente y refrescante.",
            ccp="Cero lácteos y aceite de oliva en frío ([R2]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 36, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocee la lechuga romana y corte el pepino en medias lunas.",
                "Aliñe en frío con el vinagre de vino tinto, el aceite de oliva extra virgen y la sal de mar.",
            ],
        ),
        mn=_course(
            title="Lomo de Salmón Estilo Alda al Sartén sobre Espejo de Queso Philadelphia, Láminas de Aguacate Hass, Alcaparras, Limón Real y Hierbas Finas en Mantequilla",
            technique=f"alda_style_salmon_philadelphia_capers_s{tw}",
            note="Escuela 3 / Fusión Costera: 720 g de lomo de salmón en horario diurno (14:30 hrs) sellado en mantequilla sobre espejo de queso Philadelphia, alcaparras de alacena, hierbas finas y aguacate Hass.",
            thermo="Sellado en sartén a 175°C por 4 minutos por lado.",
            flavor="Omega-3 marino con queso Philadelphia al limón real, alcaparras y aguacate Hass.",
            texture="Piel dorada y centro jugoso sobre espejo cremoso.",
            ccp="720 g reales de Lomo de salmón en Comida diurna ([R6]) y única presencia diaria de aguacate ([R5]).",
            archetype="salmon_estilo_alda_philadelphia_alcaparras",
            ingredients=[
                _ing("Lomo de salmón", 720, "g", CAT_PROT),
                _ing("Queso Philadelphia", 180, "g", CAT_DAIRY),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Alcaparras", 28, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Hierbas finas", 4, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Acreme el queso Philadelphia tibio con el jugo de limón real y las hierbas finas para formar el espejo en los platos.",
                "Selle el lomo de salmón en sartén con la mantequilla, la sal de mar y la pimienta negra; móntelo sobre el espejo y corone con las alcaparras y láminas de aguacate Hass.",
            ],
        ),
        sd=_course(
            title="Pencas de Nopal de la Granja Asadas al Comal con Orégano y Aceite de Oliva Extra Virgen en Frío",
            technique=f"comal_grilled_nopales_cold_evoo_s{tw}",
            note="Tercera guarnición vegetal única de Comida ([R4-SIDE] 3/7: nopales), 0% lácteos y aceite de oliva aplicado fuera del fuego ([R2]).",
            thermo="Asado en seco al comal a 190°C y aliño final en frío.",
            flavor="Nopales de la granja al orégano y aceite de oliva extra virgen.",
            texture="Firmes y jugosos.",
            ccp="Aplicar el aceite de oliva estrictamente fuera del fuego ([R2]).",
            ingredients=[
                _ing("Nopales", 480, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 30, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Ase las pencas de nopal de la granja en el comal caliente en seco con la sal de mar y el orégano.",
                "Retire del fuego, corte en tiras y aliñe en frío con el aceite de oliva extra virgen.",
            ],
        ),
    )

    d2_d = _dyn_meal(
        "Cena", "20:00",
        st=_course(
            title="Caldo Claro Tabasqueño de Fondo de Pollo con Jitomate Asado, Ajo Dorado y Limón Real al Aceite de Coco",
            technique=f"tabascan_roasted_tomato_chicken_broth_s{tw}",
            note="Caldo claro nocturno del Sureste sin lácteos ni hojas de laurel ([R2]) en fondo claro de pollo casero.",
            thermo="Infusión a 90°C por 8 minutos.",
            flavor="Jitomate asado, ajo dorado y toque cítrico de limón real.",
            texture="Consomé ligero y limpio.",
            ccp="Cero lácteos y 0 g de hojas de laurel sin stock ([R2/R8]).",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Jitomate", 1, "piezas", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dore el ajo y el jitomate asado en el aceite de coco neutro, vierta el fondo claro de pollo con la sal de mar y hierva suavemente 8 minutos.",
                "Perfume fuera del fuego con el jugo de limón real y sirva caliente.",
            ],
        ),
        mn=_course(
            title="Milanesa de Pechuga de Pollo en Costra Crujiente de Nuez Pecana, Nuez de la India y Semillas Mixtas al Horno sobre Espinacas y Floretes de Brócoli al Aceite de Coco",
            technique=f"pecan_cashew_crusted_baked_chicken_broccoli_s{tw}",
            note="Escuela 3 (Sureste): 720 g de milanesa de pechuga de pollo horneada en costra de nuez pecana de la granja, nuez de la India y semillas mixtas sobre cama de espinacas y brócoli.",
            thermo="Horneado a 190°C durante 14 minutos.",
            flavor="Costra tostada de nueces con pollo jugoso, espinacas y brócoli.",
            texture="Crujiente por fuera y tierno al centro.",
            ccp="720 g reales de Pechuga de pollo (>= 660 g) y 0 ingredientes fantasma en pasos ([R7-STEPS]).",
            archetype="pollo_milanesa_costra_nuez",
            ingredients=[
                _ing("Pechuga de pollo", 720, "g", CAT_PROT),
                _ing("Semillas y nueces mixtas", 120, "g", CAT_FAT),
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 90, "g", CAT_FAT),
                _ing("Brócoli", 450, "g", CAT_VEG),
                _ing("Espinacas", 300, "g", CAT_VEG),
                _ing("Aceite de coco", 48, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Triture las semillas y nueces mixtas, la nuez pecana y la nuez de la India con la sal con ajo y la pimienta negra, y adhiera la costra a las milanesas de pechuga de pollo barnizadas con la mitad del aceite de coco.",
                "Hornee a 190°C durante 14 minutos y sirva sobre las espinacas y los floretes de brócoli salteados en el aceite de coco restante.",
            ],
        ),
        sd=_course(
            title="Horchata Tibia Nocturna de Semillas Mixtas, Anís Estrella y Vainilla (52°C) con 34Plus®",
            technique=f"warm_mixed_seeds_anise_horchata_34plus_s{tw}",
            serving_temp_c="52°C",
            note="Preparado funcional nocturno 3/7 (0% Teína) tibio a 52°C con 34Plus®.",
            thermo="Emulsión tibia a 52°C (<= 58°C).",
            flavor="Semillas mixtas con anís estrella y vainilla.",
            texture="Horchata tibia aterciopelada.",
            ccp="Templar a 52°C antes de integrar 34Plus® (30 g).",
            ingredients=[
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione el anís estrella en el agua purificada, cuele a 52°C y licúe con las semillas y nueces mixtas y el extracto de vainilla.",
                "Integre los 30 g de 34Plus® y sirva a 52°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 3 (MIÉRCOLES 02 DIC) — 🇪🇸 ESCUELA 4: ASADOR ESPAÑOL Y CAZUELA
    # Vegs: Des(espinacas) | Com(morron, calabacitas) | Cen(lechuga, acelgas, coliflor)
    # Aromas: Des(romero) | Com(comino, oregano) | Cen(limones)
    # =========================================================================
    d3_b = _dyn_meal(
        "Desayuno", "08:30",
        st=_course(
            title="Tartar Castellano de Zarzamora a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique=f"castilian_vanilla_blackberry_tartar_s{tw}",
            note="Entrada matutina 0% lácteos ([R4.6]) de zarzamora a la vainilla con nueces y semillas.",
            thermo="Servicio en frío a 6°C.",
            flavor="Zarzamora perfumada con vainilla y frutos secos.",
            texture="Firme y crujiente.",
            ccp="Cero lácteos ([R4.6]).",
            ingredients=[
                _ing("Zarzamora", 120, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Mezcle suavemente la zarzamora con el extracto de vainilla en moldes individuales fríos.",
                "Corone con las semillas y nueces mixtas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        mn=_course(
            title="Sartén Ibérico de Huevos Cuajados en Aceite de Coco sobre Espinacas Salteadas al Ajo, Aceitunas Manzanilla, Queso Cottage y Queso Manchego",
            technique=f"iberian_skillet_eggs_spinach_olives_manchego_s{tw}",
            note="Escuela 4 (Taberna Española): 18 huevos cuajados en sartén de hierro sobre espinacas salteadas en aceite de coco con aceitunas manzanilla de alacena, queso cottage y queso manchego.",
            thermo="Salteado en sartén de hierro a 165°C y cuajado tapado a fuego suave por 5 minutos.",
            flavor="Espinacas al ajo con aceitunas manzanilla y queso manchego fundido.",
            texture="Huevos tiernos sobre base jugosa mediterráneo-ibérica.",
            ccp="18 huevos exactos ([R5/R12]) y 0 colisión morfológica ([R10-DNA]).",
            archetype=f"heptagon_s{tw}_huevo_sarten_iberico_aceitunas_castellano",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Espinacas", 300, "g", CAT_VEG),
                _ing("Aceitunas manzanilla", 55, "g", CAT_SPICE),
                _ing("Queso cottage", 180, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Aceite de coco", 48, "g", CAT_FAT),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                cottage_step,
                "Saltee las espinacas con el ajo laminado y las aceitunas manzanilla en el aceite de coco neutro y mézclelas en la sartén de hierro con la pasta tersa de queso cottage.",
                "Casque encima los 18 huevos con la sal de mar, cubra con el queso manchego rallado y tape la sartén a fuego bajo durante 5 minutos.",
            ],
        ),
        sd=_course(
            title="Lassi Matutino de Fresas, Yogur Griego y Romero de la Granja (6°C) con 33Plus®",
            technique=f"strawberry_rosemary_yogurt_lassi_33plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional matutino 4/7 probiótico en frío con fresas, yogur griego, romero de la granja y 33Plus®.",
            thermo="Emulsión en frío a 6°C (<= 55°C).",
            flavor="Fresas, yogur griego y eco herbal de romero.",
            texture="Lassi cremoso a 6°C.",
            ccp="Integrar 33Plus® (30 g) en frío y única aparición diaria de romero ([R4-AROMA]).",
            ingredients=[
                _ing("Yogur griego", 300, "g", CAT_DAIRY),
                _ing("Fresas", 120, "g", CAT_FRUIT),
                _ing("Romero", 4, "g", CAT_VEG),
                _ing("Agua purificada", 420, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione el romero de la granja en 100 ml de agua purificada, cuele y enfríe; licúe con el yogur griego, las fresas y el agua fría restante.",
                "Integre los 30 g de 33Plus® y sirva a 6°C.",
            ],
        ),
    )

    d3_l = _dyn_meal(
        "Comida", "14:30",
        st=_course(
            title="Caldo Claro del Asador Vasco en Fondo de Pollo con Pimiento Morrón Asado, Ajo Dorado y Comino al Aceite de Coco",
            technique=f"basque_roasted_pepper_garlic_chicken_broth_s{tw}",
            note="Caldo reconfortante 0% lácteos y 0% Fondo de res ficticio ([R2/R8-LOGISTICS]), elaborado con fondo claro de pollo casero y pimiento morrón de alacena.",
            thermo="Infusión caliente a 90°C por 8 minutos.",
            flavor="Morrón asado, ajo dorado y comino suave en fondo claro de pollo.",
            texture="Caldo limpio y aromático.",
            ccp="Cero Fondo de res sin hueso y cero hojas de laurel ([R8-LOGISTICS]).",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Morrón", 2, "piezas", CAT_VEG),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dore el ajo laminado y las tiras de pimiento morrón asado en el aceite de coco neutro con el comino.",
                "Vierta el fondo claro de pollo con la sal de mar, hierva suavemente 8 minutos y sirva caliente.",
            ],
        ),
        mn=_course(
            title="Fajitas de Mojarra a la Bilbaína del Asador Vasco Doradas en Aceite de Coco con Ajo Laminado, Vinagre de Vino Tinto, Alcaparras y Nuez de la India Tostada",
            technique=f"basque_bilbaina_tilapia_garlic_vinegar_capers_s{tw}",
            note="Escuela 4 (Asador Español): 750 g de fajitas de mojarra a la bilbaína (emulsión vasca de aceite de coco, ajo dorado, vinagre de vino tinto, alcaparras de alacena y nuez de la India tostada; 0% Murciana).",
            thermo="Sellado en sartén a 180°C y emulsión bilbaína templada.",
            flavor="Refrito vasco de ajo laminado, vinagre de vino tinto, alcaparras y nuez de la India.",
            texture="Pescado jugoso con refrito aromático y crocancia de nuez.",
            ccp="750 g reales de Fajitas de mojarra (>= 660 g) y alcaparras dentro del stock vivo de alacena.",
            archetype=f"heptagon_s{tw}_mojarra_bilbaina_alcaparras_vasco",
            ingredients=[
                _ing("Fajitas de mojarra", 750, "g", CAT_PROT),
                _ing("Nuez de la India", 90, "g", CAT_FAT),
                _ing("Alcaparras", 28, "g", CAT_SPICE),
                _ing("Vinagre de vino tinto", 24, "ml", CAT_SPICE),
                _ing("Ajo", 15, "g", CAT_SPICE),
                _ing("Aceite de coco", 60, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Selle las fajitas de mojarra sazonadas con sal de mar y pimienta negra en la mitad del aceite de coco neutro y resérvelas calientes.",
                "Dore el ajo laminado y la nuez de la India picada en el resto del aceite de coco, desglase con el vinagre de vino tinto y las alcaparras, y bañe el pescado al servir.",
            ],
        ),
        sd=_course(
            title="Láminas de Calabacitas Asadas al Comal con Orégano y Aceite de Coco Neutro",
            technique=f"comal_grilled_zucchini_oregano_coconut_s{tw}",
            note="Cuarta guarnición vegetal única de Comida ([R4-SIDE] 4/7: calabacitas), 0% lácteos ([R2]).",
            thermo="Asado al comal a 185°C por 4 minutos.",
            flavor="Calabacitas doradas con orégano y sal de mar.",
            texture="Láminas tiernas con marcas de comal.",
            ccp="Única presencia diaria de orégano ([R4-AROMA]).",
            ingredients=[
                _ing("Calabacitas", 360, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Lamine las calabacitas a lo largo y áselas en el comal caliente con el aceite de coco neutro.",
                "Sazone con el orégano y la sal de mar al retirar.",
            ],
        ),
    )

    d3_d = _dyn_meal(
        "Cena", "20:00",
        st=_course(
            title="Ensalada de Lechuga Romana y Hojas de Acelgas de la Granja con Limón Real y Aceite de Oliva Extra Virgen",
            technique=f"romaine_chard_lemon_evoo_salad_s{tw}",
            note="Entrada nocturna 0% lácteos ([R2]) con acelgas y limones de Granja El Herami.",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga romana y acelgas con limón real y aceite de oliva extra virgen.",
            texture="Hojas crujientes en chiffonnade.",
            ccp="Cero lácteos ni ingredientes no declarados ([R2/R7-STEPS]).",
            ingredients=[
                _ing("Lechuga", 2, "piezas", CAT_VEG),
                _ing("Acelgas", 300, "g", CAT_VEG),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 54, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Disponga las 2 lechugas troceadas y las hojas de acelga de la granja en corte fino en platos fríos.",
                "Aliñe al momento con el jugo de limón real, el aceite de oliva extra virgen y la sal de mar.",
            ],
        ),
        mn=_course(
            title="Gratinado Cántabro al Sartén de Lomo de Atún en Agua con Floretes de Coliflor, Cebolla Confitada, Mayonesa, Queso Mozzarella y Aguacate Hass",
            technique=f"cantabrian_tuna_cauliflower_mayo_mozzarella_skillet_s{tw}",
            note="Escuela 4 (Tapas del Norte Español): 700 g de atún en agua de alacena ($0) salteados con floretes tiernos de coliflor y cebolla confitada, ligados con mayonesa de alacena ($0), queso mozzarella fundido y aguacate Hass (0% morrones rellenos).",
            thermo="Confitado suave y gratinado tapado al sartén a 170°C por 5 minutos.",
            flavor="Atún jugoso con coliflor, emulsión cántabra de mayonesa y mozzarella con aguacate Hass.",
            texture="Cremoso y ligero para el descanso nocturno.",
            ccp="700 g reales de Atún en agua (>= 660 g, stock vivo $0) y única presencia diaria de aguacate ([R5]).",
            archetype=f"heptagon_s{tw}_atun_gratinado_cantabro_coliflor_castellano",
            ingredients=[
                _ing("Atún en agua", 700, "g", CAT_PROT),
                _ing("Coliflor", 300, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Mayonesa", 165, "g", CAT_FAT),
                _ing("Queso mozzarella", 150, "g", CAT_DAIRY),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Cueza al vapor breve los floretes pequeños de coliflor y acitrone la cebolla en el aceite de coco neutro con sal de mar.",
                "Incorpore el atún en agua bien drenado y la mayonesa, cubra con el queso mozzarella rallado, tape 5 minutos hasta fundir y sirva con gajos de aguacate Hass.",
            ],
        ),
        sd=_course(
            title="Tisana Láctea Nocturna de Coco Rallado Tostado y Hojas de Albahaca (52°C) con 34Plus®",
            technique=f"toasted_coconut_basil_night_tisane_milk_34plus_s{tw}",
            serving_temp_c="52°C",
            note="Preparado funcional nocturno 4/7 (0% Teína) tibio y sedoso a 52°C aprovechando coco rallado y albahaca de alacena ($0) con 34Plus®.",
            thermo="Emulsión tibia a 52°C (<= 58°C).",
            flavor="Coco rallado tostado y eco aromático de hojas de albahaca.",
            texture="Leche vegetal tibia y aterciopelada a 52°C.",
            ccp="Templar a 52°C antes de integrar 34Plus® (30 g) y huella 100% inédita en ventana S46–S49 ([R10-FUNC-DNA]).",
            ingredients=[
                _ing("Coco rallado", 60, "g", CAT_FAT),
                _ing("Albahaca", 12, "g", CAT_SPICE),
                _ing("Agua purificada", 960, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione brevemente las hojas enteras de albahaca en 240 ml de agua purificada caliente, extraiga las ramas con pinza y atempere con el resto del agua a 52°C.",
                "Licúe el agua aromática tibia con el coco rallado tostado y los 30 g de 34Plus® hasta obtener una bebida sedosa y sirva a 52°C.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 4 (JUEVES 03 DIC) — 🇫🇷 ESCUELA 5: BISTRÓ EUROPEO
    # Vegs: Des(coliflor) | Com(lechuga, morron, pepino) | Cen(champinon, espinacas)
    # Aromas: Des(romero) | Com(limones, oregano) | Cen(limones, tomillo, albahaca)
    # =========================================================================
    d4_b = _dyn_meal(
        "Desayuno", "08:30",
        st=_course(
            title="Compota Fría Bistró de Granadas de la Granja y Canela con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique=f"bistro_cold_pomegranate_cinnamon_compote_s{tw}",
            note="Entrada matutina 0% lácteos ([R4.6]) con granadas de la granja y frutos secos.",
            thermo="Maceración en frío a 6°C.",
            flavor="Granada de la granja a la canela con semillas mixtas y nuez pecana.",
            texture="Arilos crujientes y nueces.",
            ccp="Cero lácteos ([R4.6]).",
            ingredients=[
                _ing("Granadas", 120, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Canela molida", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Desgrane las granadas de la granja y macere ligeramente los arilos en frío con la canela molida.",
                "Sirva con las semillas y nueces mixtas, la nuez de la India y la nuez pecana.",
            ],
        ),
        mn=_course(
            title="Focaccia Keto Horneada de Coliflor y 4 Quesos (Manchego, Cottage, Mozzarella y Philadelphia) con Huevos al Plato y Romero de la Granja",
            technique=f"bistro_cauliflower_four_cheese_focaccia_eggs_s{tw}",
            note="Escuela 5 (Bistró Europeo): única Focaccia Keto de la semana (horneada con coliflor y 4 quesos al romero de la granja) coronada con 18 huevos al plato.",
            thermo="Horneado de base a 195°C y cuajado de huevos a 180°C por 6 minutos.",
            flavor="Pan plano cetogénico de 4 quesos y romero con huevos a la mantequilla.",
            texture="Base dorada y esponjosa con huevos tiernos encima.",
            ccp="Única Focaccia de la semana ([R10-DNA]), 18 huevos exactos ([R5/R12]) y única presencia diaria de romero.",
            archetype="focaccia_keto_tres_quesos_esparragos",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Coliflor", 250, "g", CAT_VEG),
                _ing("Queso mozzarella", 185, "g", CAT_DAIRY),
                _ing("Queso cottage", 180, "g", CAT_DAIRY),
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Queso manchego", 90, "g", CAT_DAIRY),
                _ing("Romero", 6, "g", CAT_VEG),
                _ing("Mantequilla", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                cottage_step,
                "Ralle la coliflor, mézclela con el queso manchego, la pasta tersa de queso cottage, 130 g del queso mozzarella, el queso Philadelphia y el romero de la granja, y hornee hasta formar una focaccia dorada.",
                "Casque los 18 huevos sobre la focaccia con la mantequilla, la sal de mar y los 55 g restantes de queso mozzarella, y hornee 6 minutos hasta cuajar las claras.",
            ],
        ),
        sd=_course(
            title="Cappuccino Vegetal Espumoso de Almendra Fileteada, Leche de Coco, Clavo de Olor y Vainilla (52°C) con 33Plus®",
            technique=f"almond_coconut_clove_vegetal_cappuccino_33plus_s{tw}",
            serving_temp_c="52°C",
            note="Preparado funcional matutino 5/7 libre de Té Chai ([R10-FUNC-DNA]), elaborado con almendras fileteadas y leche de coco de alacena ($0) a 52°C con 33Plus®.",
            thermo="Infusión de clavo templada y espumado barista a 52°C (<= 55°C).",
            flavor="Almendra fileteada, leche de coco, clavo de olor y vainilla.",
            texture="Espuma aterciopelada estilo barista a 52°C.",
            ccp="0% Té Chai y 33Plus® (30 g) integrado a 52°C.",
            ingredients=[
                _ing("Almendras fileteadas", 50, "g", CAT_FAT),
                _ing("Leche de coco", 150, "ml", CAT_FAT),
                _ing("Clavo de olor", 2, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 750, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione el clavo de olor en una fracción del agua purificada caliente, cuele y atempere a 52°C con el resto del agua y la leche de coco.",
                "Licúe con las almendras fileteadas, el extracto de vainilla y los 30 g de 33Plus® hasta espumar y sirva a 52°C.",
            ],
        ),
    )

    d4_l = _dyn_meal(
        "Comida", "14:30",
        st=_course(
            title="Ensalada Bistró de Lechuga Romana y Pistaches Tostados con Vinagreta Francesa de Mostaza, Limón Real, Orégano y Aceite de Oliva",
            technique=f"european_bistro_romaine_pistachio_salad_s{tw}",
            note="Ensalada verde obligatoria para plato denso de carne molida ([R2]), ajustada exactamente a los 50 g de pistaches disponibles en alacena ($0).",
            thermo="Emplatado en frío a 8°C.",
            flavor="Vinagreta francesa de mostaza, limón real, orégano y aceite de oliva con pistaches sobre lechuga romana.",
            texture="Hojas crujientes y pistaches tostados.",
            ccp="Cero lácteos ni mantequilla en la entrada ([R2]) y pistaches 100% cubiertos por alacena.",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Pistaches", 50, "g", CAT_FAT),
                _ing("Mostaza", 60, "g", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de oliva", 54, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Corte la lechuga romana en trozos regulares y dispóngala con los pistaches tostados.",
                "Emulsione en frío la mostaza con el jugo de limón real, el orégano, el aceite de oliva extra virgen y la sal de mar, y aderece al servir.",
            ],
        ),
        mn=_course(
            title="Bifteck Haché Francés Estilo Bistró de Carne Molida de Res a la Plancha con Salsa Cremosa de Crema Ácida, Alcaparras, Queso Manchego y Abanico de Aguacate Hass",
            technique=f"french_bistro_hache_beef_capers_sour_cream_griddle_s{tw}",
            note="Escuela 5 (Bistró Europeo): 720 g reales de carne molida de res formados en medallones estilo Bifteck Haché a la plancha, bañados con emulsión francesa de crema ácida, alcaparras de alacena y queso manchego con abanico de aguacate Hass.",
            thermo="Sellado a la plancha a 190°C (centro a 72°C) y napado cremoso a 80°C.",
            flavor="Bistró lionés de carne sellada, alcaparras, crema ácida, queso manchego y aguacate Hass.",
            texture="Medallones jugosos con corteza dorada y salsa aterciopelada.",
            ccp="Elevado a 720 g reales de Carne molida (>= 660 g), única presencia diaria de aguacate ([R5]) y Jaccard < 0.50 en ventana S46–S53.",
            archetype=f"heptagon_s{tw}_res_bifteck_hache_alcaparras_bistro",
            ingredients=[
                _ing("Carne molida", 720, "g", CAT_PROT),
                _ing("Crema ácida", 180, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Alcaparras", 28, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Sazone la carne molida de res con el ajo picado, el comino, la sal de mar y la pimienta negra, forme 6 medallones estilo Bifteck Haché y séllelos en la plancha con el aceite de coco neutro.",
                "Integre a fuego suave la crema ácida con las alcaparras y el queso manchego rallado hasta fundir, nape los medallones calientes y acompañe con abanico de aguacate Hass.",
            ],
        ),
        sd=_course(
            title="Carpaccio Bistró de Pepino en Láminas Finas con Ajonjolí Tostado, Vinagre de Vino Tinto y Aceite de Oliva Extra Virgen",
            technique=f"bistro_chilled_cucumber_sesame_carpaccio_s{tw}",
            note="Quinta guarnición vegetal única de Comida ([R4-SIDE] 5/7: pepino), 0% lácteos y aceite de oliva aplicado en frío ([R2]).",
            thermo="Servicio en frío a 8°C.",
            flavor="Pepino laminado con ajonjolí tostado, vinagre de vino tinto y aceite de oliva extra virgen.",
            texture="Láminas crujientes y ligeras.",
            ccp="7/7 vegetales distintos en guarnición de Comida ([R4-SIDE]) y 0% lácteos ([R2]).",
            ingredients=[
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Ajonjolí", 30, "g", CAT_FAT),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 54, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Lamine finamente el pepino en plato frío y espolvoree el ajonjolí tostado.",
                "Aliñe en frío fuera del fuego con el vinagre de vino tinto, el aceite de oliva extra virgen y la sal de mar.",
            ],
        ),
    )

    d4_d = _dyn_meal(
        "Cena", "20:00",
        st=_course(
            title="Consomé Bistró de Fondo Claro de Pollo al Tomillo y Limón Real",
            technique=f"bistro_thyme_lemon_chicken_consomme_s{tw}",
            note="Consomé francés nocturno 0% lácteos ([R2]) con tomillo de alacena y limón real.",
            thermo="Infusión a 90°C por 6 minutos.",
            flavor="Fondo claro de pollo al tomillo y limón real.",
            texture="Caldo cristalino y sedante.",
            ccp="Tomillo ajustado al stock real de alacena (<= 8 g semanales).",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Hierva suavemente el fondo claro de pollo con el tomillo y la sal de mar durante 6 minutos.",
                "Sirva caliente con el jugo de limón real y el aceite de coco neutro.",
            ],
        ),
        mn=_course(
            title="Blanquette Francesa Bistró al Vapor y Sartén de Fajitas de Mojarra con Champiñones Laminados, Espinacas, Queso Cottage, Mantequilla y Hierbas Finas",
            technique=f"french_bistro_tilapia_mushroom_spinach_blanquette_s{tw}",
            note="Escuela 5 (Bistró Europeo): reemplaza la doble masa horneada por técnica francesa clásica de Blanquette ligera con 720 g de fajitas de mojarra, champiñones, espinacas, mantequilla y velouté de queso cottage y hierbas finas.",
            thermo="Cocción suave a 85°C en emulsión de mantequilla y pasta de cottage.",
            flavor="Pescado blanco delicado con champiñones, espinacas, mantequilla y hierbas finas.",
            texture="Fajitas suaves envueltas en salsa blanquette aterciopelada.",
            ccp="720 g reales de Fajitas de mojarra (>= 660 g), 0% doble Focaccia ([R10-DNA]) y digestión nocturna óptima ([R6]).",
            archetype=f"heptagon_s{tw}_mojarra_blanquette_champinon_bistro",
            ingredients=[
                _ing("Fajitas de mojarra", 720, "g", CAT_PROT),
                _ing("Champiñón", 250, "g", CAT_VEG),
                _ing("Espinacas", 300, "g", CAT_VEG),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso Philadelphia", 90, "g", CAT_DAIRY),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Hierbas finas", 3, "g", CAT_SPICE),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                cottage_step,
                "Saltee los champiñones laminados, el ajo picado y las espinacas en la mantequilla con las hierbas finas, la sal de mar y la pimienta negra.",
                "Incorpore las fajitas de mojarra, cocine suavemente 6 minutos y ligue fuera de hervor con la pasta tersa de queso cottage y el queso Philadelphia.",
            ],
        ),
        sd=_course(
            title="Tisana Nocturna de Hojas de Albahaca, Clavo de Olor y Canela (54°C) con 34Plus®",
            technique=f"basil_clove_cinnamon_night_tisane_34plus_s{tw}",
            serving_temp_c="54°C",
            note="Preparado funcional nocturno 5/7 (0% Teína) relajante a 54°C con albahaca de alacena y 34Plus®.",
            thermo="Infusión herbal y templado a 54°C (<= 58°C).",
            flavor="Albahaca aromática, clavo de olor y canela.",
            texture="Tisana limpia a 54°C.",
            ccp="Templar a 54°C antes de integrar 34Plus® (30 g).",
            ingredients=[
                _ing("Albahaca", 12, "g", CAT_SPICE),
                _ing("Clavo de olor", 2, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione las hojas de albahaca con el clavo de olor y la canela molida en el agua purificada por 5 minutos y cuele.",
                "Atempere a 54°C y disuelva los 30 g de 34Plus®.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 5 (VIERNES 04 DIC) — 🌊 ESCUELA 6: PACÍFICO & ORIENTE
    # Vegs: Des(coliflor) | Com(lechuga, brocoli, acelgas) | Cen(calabacitas)
    # Aromas: Des(curcuma) | Com(oregano) | Cen(cilantro, limones, tomillo)
    # =========================================================================
    d5_b = _dyn_meal(
        "Desayuno", "08:30",
        st=_course(
            title="Coulis Rústico Oriental de Fresas con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique=f"oriental_rustic_strawberry_nut_coulis_s{tw}",
            note="Entrada matutina 0% lácteos ([R4.6]) con fresas, semillas mixtas, nuez de la India y nuez pecana.",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresas jugosas con crocancia de nueces.",
            texture="Coulis rústico con semillas enteras.",
            ccp="Cero lácteos y cero ingredientes fantasma ([R4.6/R7-STEPS]).",
            ingredients=[
                _ing("Fresas", 150, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
            ],
            steps=[
                "Trocee las fresas desinfectadas formando un coulis rústico en tazones fríos.",
                "Añada encima las semillas y nueces mixtas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        mn=_course(
            title="Omurice Keto Japonés (Omelette Terso de Huevos Relleno de Grano Fino de Coliflor al Wok con Germinado, Cebolla, Aceite de Coco y Emulsión de Curry Dorado en Leche de Coco y Cúrcuma)",
            technique=f"japanese_keto_omurice_cauliflower_golden_curry_s{tw}",
            note="Escuela 6 (Pacífico & Oriente): 18 huevos en mantos tersos rellenos de grano de coliflor y germinado al wok, bañados con emulsión de leche de coco de alacena y cúrcuma.",
            thermo="Salteado al wok a 190°C y cuajado sedoso en sartén a 150°C.",
            flavor="Curry japonés suave de leche de coco y cúrcuma sobre coliflor y germinado.",
            texture="Manto elástico de huevo con relleno crujiente.",
            ccp="18 huevos exactos ([R5/R12]) y única presencia diaria de cúrcuma ([R4-AROMA]).",
            archetype="huevo_omurice_keto_coliflor",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Coliflor", 250, "g", CAT_VEG),
                _ing("Leche de coco", 170, "ml", CAT_FAT),
                _ing("Cúrcuma", 8, "g", CAT_SPICE),
                _ing("Germinado", 180, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aceite de coco", 48, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Ralle la coliflor en grano fino y saltéela al wok con la mitad del aceite de coco, la cebolla picada, el germinado y la pimienta negra.",
                "Cuaje los 18 huevos batidos con sal de mar en el resto del aceite de coco, envuelva la coliflor estilo Omurice y bañe con reducción tibia de la leche de coco y la cúrcuma.",
            ],
        ),
        sd=_course(
            title="Tiramisú Keto Blanco en Copa de Queso Philadelphia, Coco Rallado, Anís Estrella y Vainilla (6°C) con 33Plus®",
            technique=f"white_keto_philadelphia_coconut_anise_tiramisu_33plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional matutino 6/7 libre de Jamaica ([R10-FUNC-DNA], reservando Jamaica exclusivamente para R#57), elaborado con queso Philadelphia, coco rallado y anís estrella de alacena y 33Plus®.",
            thermo="Emulsión y montaje en frío a 6°C (<= 55°C).",
            flavor="Crema blanca de queso Philadelphia y coco rallado con eco de anís estrella y vainilla.",
            texture="Capas cremosas de cuchara a 6°C.",
            ccp="0% Jamaica fuera de R#57 y 33Plus® (30 g) integrado en frío.",
            ingredients=[
                _ing("Queso Philadelphia", 120, "g", CAT_DAIRY),
                _ing("Coco rallado", 48, "g", CAT_FAT),
                _ing("Anís estrella", 3, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 420, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione el anís estrella en 120 ml de agua purificada caliente, cuele y enfríe con el resto del agua helada; licúe con el queso Philadelphia, el extracto de vainilla y los 30 g de 33Plus®.",
                "Monte en copas alternando capas de la crema con el coco rallado y sirva a 6°C.",
            ],
        ),
    )

    d5_l = _dyn_meal(
        "Comida", "14:30",
        st=_course(
            title="Ensalada Oriental de Lechuga Romana, Germinado Crujiente y Ajonjolí Tostado al Vinagre de Vino Tinto y Aceite de Oliva",
            technique=f"oriental_romaine_sprout_sesame_salad_s{tw}",
            note="Entrada oriental diurna 0% lácteos ([R2]) libre de Sunomono repetido ([R10-DNA]).",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga romana, germinado y ajonjolí tostado con aceite de oliva extra virgen.",
            texture="Crujiente y ligera.",
            ccp="0% Sunomono clonado de S47 y aceite de oliva en crudo ([R2/R10-DNA]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Germinado", 180, "g", CAT_VEG),
                _ing("Ajonjolí", 24, "g", CAT_FAT),
                _ing("Vinagre de vino tinto", 18, "ml", CAT_SPICE),
                _ing("Aceite de oliva", 36, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocee la lechuga romana, incorpore el germinado desinfectado y espolvoree el ajonjolí tostado.",
                "Aliñe en frío con el vinagre de vino tinto, el aceite de oliva extra virgen y la sal de mar.",
            ],
        ),
        mn=_course(
            title="Lomos de Sardina del Pacífico Asados a la Plancha en Glaseado Oriental de Salsa de Soya, Ajo Dorado y Nuez de la India con Floretes de Brócoli y Aguacate Hass",
            technique=f"pacific_grilled_sardines_soy_cashew_broccoli_s{tw}",
            note="Escuela 6 (Pacífico & Oriente): 800 g de lomos de sardina de alacena ($0) servidos estrictamente en horario diurno de Comida (14:30 hrs [R6]) con glaseado oriental de soya, ajo dorado, nuez de la India, brócoli y aguacate Hass (0% Teppanyaki con morrón).",
            thermo="Sellado a la plancha a 185°C en aceite de coco neutro.",
            flavor="Umami marino de sardinas al glaseado de soya y ajo con nuez de la India y aguacate Hass.",
            texture="Lomos dorados con brócoli firme y nuez crujiente.",
            ccp="Pescado azul reubicado estrictamente a Comida 14:30 hrs (800 g >= 660 g, $0 stock) y única presencia diaria de aguacate ([R5/R6]).",
            archetype=f"heptagon_s{tw}_sardinas_plancha_soya_brocoli_oriental",
            ingredients=[
                _ing("Sardinas", 800, "g", CAT_PROT),
                _ing("Brócoli", 450, "g", CAT_VEG),
                _ing("Aguacate", 1, "piezas", CAT_FAT),
                _ing("Nuez de la India", 90, "g", CAT_FAT),
                _ing("Salsa de soya", 30, "ml", CAT_SPICE),
                _ing("Ajo", 9, "g", CAT_SPICE),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltee los floretes de brócoli, el ajo laminado y la nuez de la India en la mitad del aceite de coco neutro.",
                "Ase los lomos de sardina en la plancha caliente con el resto del aceite de coco y la pimienta negra, glasee con la salsa de soya y sirva con láminas de aguacate Hass.",
            ],
        ),
        sd=_course(
            title="Acelgas de la Granja Salteadas al Wok con Orégano y Aceite de Coco Neutro",
            technique=f"wok_sauteed_farm_chard_oregano_s{tw}",
            note="Sexta guarnición vegetal única de Comida ([R4-SIDE] 6/7: acelgas), 0% lácteos ([R2]).",
            thermo="Salteado rápido al wok a 185°C por 3 minutos.",
            flavor="Acelgas de la granja con orégano y sal de mar.",
            texture="Tiernas y brillantes.",
            ccp="Cero ingredientes fantasma en pasos ([R7-STEPS]).",
            ingredients=[
                _ing("Acelgas", 480, "g", CAT_VEG),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltee las acelgas de la granja troceadas en el wok caliente con el aceite de coco neutro durante 3 minutos.",
                "Sazone con el orégano y la sal de mar al servir.",
            ],
        ),
    )

    d5_d = _dyn_meal(
        "Cena", "20:00",
        st=_course(
            title="Caldo Claro del Pacífico de Fondo de Pollo y Cilantro de la Granja al Aceite de Coco",
            technique=f"pacific_clear_chicken_cilantro_broth_s{tw}",
            note="Caldo nocturno ligero 0% lácteos ([R2]) en fondo claro de pollo casero con cilantro de Granja El Herami.",
            thermo="Hervor suave a 90°C por 6 minutos.",
            flavor="Fondo claro de pollo perfumado con cilantro de la granja.",
            texture="Caldo diáfano y reconfortante.",
            ccp="Única presencia diaria de cilantro ([R4-AROMA]) y cero ingredientes fantasma.",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Cilantro", 24, "g", CAT_VEG),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Caliente el fondo claro de pollo con la sal de mar y el aceite de coco neutro durante 6 minutos.",
                "Perfume al apagar el fuego con las hojas de cilantro de la granja y sirva caliente.",
            ],
        ),
        mn=_course(
            title="Cazuela Costera Ligera al Sartén de Lomo de Atún en Agua con Láminas de Calabacita, Cebolla, Emulsión de Mayonesa al Limón Real y Nuez Pecana",
            technique=f"pacific_coastal_tuna_zucchini_mayo_lemon_skillet_s{tw}",
            note="Escuela 6 (Costa del Pacífico): 700 g de atún en agua de alacena ($0, completando el vaciado exacto de los 1,400 g en stock) en preparación nocturna ligera con láminas de calabacita, cebolla, mayonesa de alacena ($0) al limón real y nuez pecana (0% pescado azul en Cena).",
            thermo="Salteado suave de calabacita a 165°C y ligado tibio fuera de hervor.",
            flavor="Atún ligero con calabacitas tiernas, nota cítrica de limón real, mayonesa y nuez pecana.",
            texture="Jugoso, suave y de rápida digestión previa al sueño.",
            ccp="0% pescado azul en Cena ([R6]) y 700 g reales de Atún en agua (>= 660 g, $0 en mercado).",
            archetype=f"heptagon_s{tw}_atun_costero_calabacita_mayonesa_pacifico",
            ingredients=[
                _ing("Atún en agua", 700, "g", CAT_PROT),
                _ing("Calabacitas", 320, "g", CAT_VEG),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Mayonesa", 135, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de coco", 24, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Saltee las láminas de calabacita y la cebolla fileteada en el aceite de coco neutro con la sal de mar por 4 minutos.",
                "Incorpore el atún en agua drenado y retire del fuego; envuelva con la mayonesa emulsionada en el jugo de limón real y corone con la nuez pecana tostada.",
            ],
        ),
        sd=_course(
            title="Tisana Nocturna Oriental de Ajonjolí Dorado, Tomillo y Vainilla (55°C) con 34Plus®",
            technique=f"toasted_sesame_thyme_vanilla_night_tisane_34plus_s{tw}",
            serving_temp_c="55°C",
            note="Preparado funcional nocturno 6/7 (0% Teína, 0% Cúrcuma repetida en el día) a 55°C con ajonjolí y tomillo de alacena ($0) y 34Plus®.",
            thermo="Infusión tostada y templado a 55°C (<= 58°C).",
            flavor="Ajonjolí dorado, tomillo suave y vainilla.",
            texture="Infusión aromática ligera a 55°C.",
            ccp="Cúrcuma <= 1x/día respetada ([R4-AROMA]) y 34Plus® (30 g) a 55°C.",
            ingredients=[
                _ing("Ajonjolí", 36, "g", CAT_FAT),
                _ing("Tomillo", 2, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione el ajonjolí previamente tostado y el tomillo en el agua purificada caliente durante 5 minutos y cuele.",
                "Atempere a 55°C, agregue el extracto de vainilla y disuelva los 30 g de 34Plus®.",
            ],
        ),
    )

    # =========================================================================
    # DÍA 6 (SÁBADO 05 DIC) — 🇮🇹 ESCUELA 7: MARE NOSTRUM (TRATTORIA & EGEO)
    # Vegs: Des(espinacas) | Com(lechuga, calabacitas, champinon) | Cen(acelgas, pepino)
    # Aromas: Des(limones) | Com(limones, oregano, tomillo) | Cen(comino)
    # =========================================================================
    sat_morning_func = (
        _build_holiday_apple_punch_33plus_course()
        if tw <= 52
        else _course(
            title="Infusión Fría Mediterránea de Zarzamora, Romero de la Granja y Limón Real (6°C) con 33Plus®",
            technique=f"mediterranean_blackberry_rosemary_chilled_infusion_33plus_s{tw}",
            serving_temp_c="6°C",
            note="Preparado funcional matutino 7/7 antioxidante a 6°C con zarzamora, romero de la granja y 33Plus®.",
            thermo="Infusión previa enfriada a 6°C.",
            flavor="Zarzamora, romero de la granja y limón real.",
            texture="Infusión cristalina con bayas maceradas a 6°C.",
            ccp="Integrar 33Plus® (30 g) en frío.",
            ingredients=[
                _ing("Zarzamora", 120, "g", CAT_FRUIT),
                _ing("Limones", 30, "g", CAT_VEG),
                _ing("Romero", 4, "g", CAT_VEG),
                _ing("Agua purificada", 840, "ml", CAT_SPICE),
                _ing("33Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione el romero de la granja en 120 ml de agua purificada caliente, cuele y enfríe con el resto del agua helada.",
                "Macere ligeramente la zarzamora con el jugo de limón real, disuelva los 30 g de 33Plus® y sirva a 6°C.",
            ],
        )
    )

    d6_b = _dyn_meal(
        "Desayuno", "08:30",
        st=_course(
            title="Macerado Mediterráneo de Fresas a la Vainilla con Semillas y Nueces Mixtas, Nuez de la India y Nuez Pecana",
            technique=f"mare_nostrum_vanilla_strawberry_maceration_s{tw}",
            note="Entrada matutina 0% lácteos ([R4.6]) con fresas a la vainilla y mezcla de nueces.",
            thermo="Servicio en frío a 6°C.",
            flavor="Fresas a la vainilla con nuez pecana y nuez de la India.",
            texture="Jugoso y crujiente.",
            ccp="Cero lácteos ([R4.6]).",
            ingredients=[
                _ing("Fresas", 180, "g", CAT_FRUIT),
                _ing("Semillas y nueces mixtas", 90, "g", CAT_FAT),
                _ing("Nuez de la India", 60, "g", CAT_FAT),
                _ing("Nuez pecana", 60, "g", CAT_FAT),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
            ],
            steps=[
                "Perfume las fresas troceadas en frío con el extracto de vainilla.",
                "Distribuya las semillas y nueces mixtas, la nuez de la India y la nuez pecana de la granja.",
            ],
        ),
        mn=_course(
            title="Torta Rústica Toscana de la Trattoria al Sartén de Huevos Batidos con Espinacas Salteadas, Crema Ácida, Queso Manchego, Semillas Mixtas y Mantequilla",
            technique=f"trattoria_tuscan_spinach_sour_cream_manchego_egg_torta_s{tw}",
            note="Escuela 7 (Mare Nostrum): reemplaza Uova in Purgatorio de S47 por torta rústica toscana al sartén de 18 huevos batidos con espinacas en mantequilla, crema ácida, semillas mixtas y queso manchego.",
            thermo="Cuajado suave al sartén tapado a 155°C por 7 minutos.",
            flavor="Espinacas a la mantequilla con crema ácida, semillas mixtas y queso manchego fundido.",
            texture="Torta esponjosa de huevo con corazón cremoso y superficie dorada.",
            ccp="0% Uova in Purgatorio clonado de S47 ([R10-DNA]) y 18 huevos exactos ([R5/R12]).",
            archetype=f"heptagon_s{tw}_huevo_torta_toscana_espinaca_trattoria",
            ingredients=[
                _ing("Huevo", 18, "piezas", CAT_PROT),
                _ing("Espinacas", 300, "g", CAT_VEG),
                _ing("Crema ácida", 180, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Semillas y nueces mixtas", 60, "g", CAT_FAT),
                _ing("Mantequilla", 48, "g", CAT_FAT),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Saltee las espinacas con el ajo picado en la mitad de la mantequilla.",
                "Bata los 18 huevos con la crema ácida, la sal de mar y la pimienta negra, viértalos en sartén amplia con el resto de la mantequilla sobre las espinacas, cubra con el queso manchego y las semillas y nueces mixtas, y cocine tapado a fuego suave hasta fundir.",
            ],
        ),
        sd=sat_morning_func,
    )

    d6_l = _dyn_meal(
        "Comida", "14:30",
        st=_course(
            title="Ensalada Mare Nostrum de Lechuga Romana, Aceitunas Manzanilla, Nuez Pecana y Limón Real al Aceite de Oliva",
            technique=f"mare_nostrum_romaine_olive_pecan_salad_s{tw}",
            note="Ensalada verde obligatoria para plato denso de carne molida ([R2]), empleando aceitunas manzanilla de alacena y nuez pecana de Granja El Herami ($0).",
            thermo="Servicio en frío a 8°C.",
            flavor="Lechuga romana, aceitunas manzanilla, nuez pecana y limón real.",
            texture="Crujiente y mediterránea.",
            ccp="Cero lácteos ni mantequilla en entrada ([R2]) y cero ingredientes fantasma ([R7-STEPS]).",
            ingredients=[
                _ing("Lechuga", 1, "piezas", CAT_VEG),
                _ing("Aceitunas manzanilla", 55, "g", CAT_SPICE),
                _ing("Nuez pecana", 90, "g", CAT_FAT),
                _ing("Limones", 48, "g", CAT_VEG),
                _ing("Aceite de oliva", 54, "ml", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Trocee la lechuga romana y dispóngala en tazones fríos con las aceitunas manzanilla y la nuez pecana tostada.",
                "Aliñe al servir con el jugo de limón real, el aceite de oliva extra virgen y la sal de mar.",
            ],
        ),
        mn=_course(
            title="Moussaka Griega al Horno en Capas de Calabacitas Asadas, Ragú de Carne Molida de Res al Ajo, Canela y Orégano, y Gratinado de Yogur Griego, Queso Cottage, Queso Manchego y Queso Parmesano",
            technique=f"greek_baked_zucchini_beef_moussaka_s{tw}",
            note="Escuela 7 (Islas Griegas): elevada a 720 g reales de carne molida de res (>= 660 g), eliminando las hojas de laurel sin stock y agotando al 100% los 50 g restantes de queso parmesano de alacena ($0).",
            thermo="Asado previo de calabacitas y gratinado al horno a 190°C por 12 minutos.",
            flavor="Ragú helénico especiado con canela y orégano bajo cubierta dorada de yogur griego, cottage, manchego y parmesano.",
            texture="Capas firmes de calabacita y carne con gratinado cremoso.",
            ccp="720 g reales de Carne molida (>= 660 g), 0 g de hojas de laurel y única presencia diaria de orégano.",
            archetype="res_moussaka_griega_horno",
            ingredients=[
                _ing("Carne molida", 720, "g", CAT_PROT),
                _ing("Calabacitas", 320, "g", CAT_VEG),
                _ing("Yogur griego", 360, "g", CAT_DAIRY),
                _ing("Queso cottage", 240, "g", CAT_DAIRY),
                _ing("Queso manchego", 120, "g", CAT_DAIRY),
                _ing("Queso parmesano", 50, "g", CAT_DAIRY),
                _ing("Cebolla", 1, "piezas", CAT_VEG),
                _ing("Aceite de coco", 42, "g", CAT_FAT),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Canela molida", 3, "g", CAT_SPICE),
                _ing("Orégano", 3, "g", CAT_SPICE),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                cottage_step,
                "Ase las calabacitas en láminas longitudinales y cocine el ragú de carne molida en el aceite de coco neutro con la cebolla, el ajo picado, la canela molida, el orégano, la sal de mar y la pimienta negra.",
                "Arme capas alternadas de calabacita y ragú, cubra con la mezcla de yogur griego, la pasta tersa de queso cottage, el queso manchego y el queso parmesano, y gratine al horno.",
            ],
        ),
        sd=_course(
            title="Champiñones Silvestres Salteados al Ajillo con Ajo Laminado, Tomillo y Aceite de Coco Neutro",
            technique=f"garlic_thyme_sauteed_mushrooms_coconut_s{tw}",
            note="Séptima guarnición vegetal única de Comida ([R4-SIDE] 7/7: champiñones), 0% lácteos ni mantequilla ([R2]).",
            thermo="Salteado a fuego vivo a 185°C por 5 minutos.",
            flavor="Champiñones al ajillo con tomillo de alacena.",
            texture="Carnosos y dorados.",
            ccp="Cero lácteos ni mantequilla ([R2]) y tomillo total semanal = 8 g exactos = 100% cubierto en alacena ($0).",
            ingredients=[
                _ing("Champiñón", 300, "g", CAT_VEG),
                _ing("Ajo", 18, "g", CAT_SPICE),
                _ing("Tomillo", 3, "g", CAT_SPICE),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Dore el ajo laminado en el aceite de coco neutro, incorpore los champiñones fileteados y saltee a fuego vivo.",
                "Sazone con la sal con ajo y el tomillo, y sirva caliente.",
            ],
        ),
    )

    d6_d = _dyn_meal(
        "Cena", "20:00",
        st=_course(
            title="Caldo Claro de la Trattoria de Fondo de Pollo con Hojas de Acelgas de la Granja al Aceite de Coco",
            technique=f"trattoria_clear_chicken_chard_broth_s{tw}",
            note="Consomé nocturno mediterráneo 0% lácteos ([R2]) con acelgas de Granja El Herami.",
            thermo="Hervor suave a 90°C por 4 minutos.",
            flavor="Fondo claro de pollo casero con acelgas tiernas.",
            texture="Ligero y reconfortante.",
            ccp="Cero ingredientes fantasma en pasos ([R7-STEPS]).",
            ingredients=[
                _ing("Fondo claro de pollo", 900, "ml", CAT_SPICE),
                _ing("Acelgas", 300, "g", CAT_VEG),
                _ing("Aceite de coco", 36, "g", CAT_FAT),
                _ing("Sal de mar", 6, "g", CAT_SPICE),
            ],
            steps=[
                "Hierva suavemente el fondo claro de pollo con la sal de mar e incorpore las hojas de acelga de la granja durante 2 minutos.",
                "Integre el aceite de coco neutro al apagar el fuego y sirva caliente.",
            ],
        ),
        mn=_course(
            title="Shawarma Griego de Fajitas de Pechuga de Pollo al Ajo y Comino con Salsa Tzatziki de Yogur Griego, Pepino y Nuez de la India",
            technique=f"greek_chicken_shawarma_tzatziki_cashew_s{tw}",
            note="Escuela 7 (Mare Nostrum): 720 g de fajitas de pechuga de pollo marinadas con ajo y comino a la plancha, acompañadas de salsa tzatziki de yogur griego, pepino y nuez de la India tostada.",
            thermo="Asado en plancha a 185°C y salsa tzatziki en frío a 8°C.",
            flavor="Especiado griego de ajo y comino con frescura de yogur griego y pepino.",
            texture="Pollo dorado con salsa cremosa y crocancia de nuez de la India.",
            ccp="720 g reales de Pechuga de pollo (>= 660 g) y cero ingredientes fantasma en pasos ([R7-STEPS]).",
            archetype="pavo_shawarma_griego_tzatziki",
            ingredients=[
                _ing("Pechuga de pollo", 720, "g", CAT_PROT),
                _ing("Yogur griego", 300, "g", CAT_DAIRY),
                _ing("Pepino", 360, "g", CAT_VEG),
                _ing("Nuez de la India", 120, "g", CAT_FAT),
                _ing("Aceite de oliva", 36, "ml", CAT_FAT),
                _ing("Aceite de coco", 48, "g", CAT_FAT),
                _ing("Ajo", 6, "g", CAT_SPICE),
                _ing("Comino", 3, "g", CAT_SPICE),
                _ing("Sal con ajo", 6, "g", CAT_SPICE),
                _ing("Pimienta negra", 3, "g", CAT_SPICE),
            ],
            steps=[
                "Marine las fajitas de pechuga de pollo con el ajo picado, el comino, la sal con ajo, la pimienta negra y el aceite de coco neutro, y áselas en plancha caliente.",
                "Mezcle en frío fuera del fuego el yogur griego con el pepino en dados finos y el aceite de oliva extra virgen, y sirva acompañando el shawarma caliente coronado con la nuez de la India tostada picada.",
            ],
        ),
        sd=_course(
            title="Tisana Nocturna Dorada de Coco Rallado Infusionado, Hierbas Finas, Clavo de Olor y Vainilla (54°C) con 34Plus®",
            technique=f"infused_coconut_fine_herbs_clove_night_tisane_34plus_s{tw}",
            serving_temp_c="54°C",
            note="Preparado funcional nocturno 7/7 (0% Teína, 0% Manzanilla repetida) a 54°C aprovechando coco rallado y hierbas finas de alacena ($0) con 34Plus®.",
            thermo="Infusión aromática filtrada y templada a 54°C (<= 58°C).",
            flavor="Notas suaves de coco tostado, hierbas finas, clavo de olor y vainilla.",
            texture="Infusión sedante limpia a 54°C.",
            ccp="0% Manzanilla saturada ([R10-FUNC-DNA]) y 34Plus® (30 g) integrado a 54°C.",
            ingredients=[
                _ing("Coco rallado", 48, "g", CAT_FAT),
                _ing("Hierbas finas", 2, "g", CAT_SPICE),
                _ing("Clavo de olor", 2, "g", CAT_SPICE),
                _ing("Extracto de vainilla", 6, "ml", CAT_SPICE),
                _ing("Agua purificada", 1080, "ml", CAT_SPICE),
                _ing("34Plus®", 30, "g", CAT_SUPP),
            ],
            steps=[
                "Infusione el coco rallado ligeramente tostado junto con las hierbas finas y el clavo de olor en el agua purificada caliente por 5 minutos, cuele y atempere a 54°C.",
                "Incorpore el extracto de vainilla y disuelva los 30 g de 34Plus®.",
            ],
        ),
    )

    all_day_meals = [
        [d0_b, d0_l, d0_d],
        [d1_b, d1_l, d1_d],
        [d2_b, d2_l, d2_d],
        [d3_b, d3_l, d3_d],
        [d4_b, d4_l, d4_d],
        [d5_b, d5_l, d5_d],
        [d6_b, d6_l, d6_d],
    ]
    school_keys = list(SEVEN_CULINARY_SCHOOLS.keys())
    days_out: List[Dict[str, Any]] = []
    for idx, entry in enumerate(day_entries):
        s_key = school_keys[idx % 7]
        sc = SEVEN_CULINARY_SCHOOLS[s_key]
        days_out.append({
            "day": entry["day"],
            "day_num": entry["day_num"],
            "date_str": entry["date_str"],
            "iso_date": entry["iso_date"],
            "full_date_title": entry["full_date_title"],
            "date_full": entry["date_full"],
            "culinary_school_id": s_key,
            "culinary_school_name": sc["name"],
            "meals": all_day_meals[idx],
        })
    return days_out


def generate_week_with_tilo_cortex(
    target_week: int,
    farm_harvest: Optional[List[str]] = None,
    pantry_stock: Optional[Dict[str, Tuple[float, str]]] = None,
    quarantine_items: Optional[List[str]] = None,
    history_weeks: Optional[List[Dict[str, Any]]] = None,
    diners_count: int = 6,
    deleted_pantry_items: Optional[List[str]] = None,
    deleted_farm_items: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Motor N-Week Rolling Engine (Semanas 44 a 60+):
    - Para `target_week == 44`: Retorna el plan maestro congelado de la Semana 44 (`Ciclo D`),
      respetando la instrucción de no tocar la Semana 44 en curso.
    - Para `target_week >= 45`: Activa el Córtex del Heptágono Culinario T.I.L.O.® V17.0
      (7 Escuelas de Restaurante, 1 Escuela por día de la semana) y ejecuta la Compuerta
      Hard-Gate [R1]–[R12] garantizando 0% de repetición en ventanas móviles de 4 semanas.
    """
    from app.services.menu_hard_gate_auditor import (
        S43_S44_HISTORICAL_PANTRY_STOCK,
        S45_HISTORICAL_PANTRY_STOCK,
        S46_HISTORICAL_PANTRY_STOCK,
        S47_HISTORICAL_PANTRY_STOCK,
        load_live_pantry_ssot,
    )

    tw = int(target_week)
    live_ssot: Optional[Dict[str, Any]] = None
    if tw == 48:
        live_ssot = load_live_pantry_ssot()
        harvest = farm_harvest if farm_harvest is not None else live_ssot["farm_harvest"]
        if pantry_stock is not None:
            pantry = pantry_stock
        else:
            from app.services.pantry_ssot_sync import compute_projected_week_closing_stock
            proj_s47 = compute_projected_week_closing_stock(live_state=live_ssot.get("raw_state"))
            pantry = proj_s47["auditorPantryStock"]
    elif tw > 48:
        live_ssot = load_live_pantry_ssot()
        harvest = farm_harvest if farm_harvest is not None else live_ssot["farm_harvest"]
        pantry = pantry_stock if pantry_stock is not None else live_ssot["auditor_pantry"]
    elif tw == 47:
        live_ssot = load_live_pantry_ssot()
        harvest = farm_harvest if farm_harvest is not None else live_ssot["farm_harvest"]
        pantry = pantry_stock if pantry_stock is not None else S47_HISTORICAL_PANTRY_STOCK
    elif tw == 46:
        live_ssot = load_live_pantry_ssot()
        harvest = farm_harvest if farm_harvest is not None else live_ssot["farm_harvest"]
        pantry = pantry_stock if pantry_stock is not None else S46_HISTORICAL_PANTRY_STOCK
    elif tw == 45:
        live_ssot = load_live_pantry_ssot()
        harvest = farm_harvest if farm_harvest is not None else live_ssot["farm_harvest"]
        pantry = pantry_stock if pantry_stock is not None else S45_HISTORICAL_PANTRY_STOCK
    else:
        harvest = farm_harvest if farm_harvest is not None else DEFAULT_FARM_HARVEST
        pantry = pantry_stock if pantry_stock is not None else S43_S44_HISTORICAL_PANTRY_STOCK

    raw_state_ssot = (live_ssot.get("raw_state") if isinstance(live_ssot, dict) else None) or {}
    eff_quarantine = (
        list(quarantine_items)
        if quarantine_items is not None
        else list((raw_state_ssot.get("quarantineItems") or {}).keys())
    )
    eff_del_pantry = (
        list(deleted_pantry_items)
        if deleted_pantry_items is not None
        else list(raw_state_ssot.get("deletedPantryItems") or [])
    )
    eff_del_farm = (
        list(deleted_farm_items)
        if deleted_farm_items is not None
        else list(raw_state_ssot.get("deletedFarmItems") or [])
    )
    if tw >= 48 and eff_del_farm:
        from app.services.menu_hard_gate_auditor import _strip_accents as _sa_h
        del_farm_norm = {_sa_h(df) for df in eff_del_farm}
        harvest = [h for h in harvest if _sa_h(h) not in del_farm_norm]

    meta = compute_week_dates(tw)
    cycle_id = get_cycle_id_for_week(tw)

    if tw <= 44:
        days_list = _build_cycle_d_canonical_days(meta["day_entries"])
    elif cycle_id == "A" and tw >= 49:
        days_list = _build_heptagon_cycle_a_s49_surgical_days(meta["day_entries"], tw)
    elif cycle_id == "A":
        days_list = _build_heptagon_cycle_a_days(meta["day_entries"], tw)
    elif cycle_id == "B":
        days_list = _build_heptagon_cycle_b_days(meta["day_entries"], tw)
    elif cycle_id == "C":
        days_list = _build_heptagon_cycle_c_days(meta["day_entries"], tw)
    else:
        days_list = _build_heptagon_cycle_d_days(meta["day_entries"], tw)

    if tw >= 48 and not (cycle_id == "A" and tw >= 49):
        days_list = _apply_future_heptagon_cycle_adjustments(days_list, cycle_id, tw)
        days_list = _enforce_egm_v18_future_week_compliance(
            days_list,
            cycle_id=cycle_id,
            target_week=tw,
            quarantine_items=eff_quarantine,
            deleted_pantry_items=eff_del_pantry,
        )
    elif cycle_id == "A" and tw >= 49 and (eff_quarantine or eff_del_pantry):
        # Aplicar únicamente salvaguarda dinámica de cuarentena/eliminados y recálculo bromatológico si el usuario da de baja un insumo futuro
        from app.services.menu_hard_gate_auditor import _strip_accents as _sa_q
        from app.services.nutrition_engine import compute_meal_bromatological_macros as _cmb
        q_s = {_sa_q(x) for x in (eff_quarantine or []) if str(x).strip()}
        d_s = {_sa_q(x) for x in (eff_del_pantry or []) if str(x).strip()}
        for _d in days_list:
            for _m in _d["meals"]:
                mutated = False
                for _rk, _nk in (("starter", "starter_name"), ("main", "main_dish_name"), ("side", "side_dish_name")):
                    for _i in _m[_rk]["ingredients"]:
                        _inm = _sa_q(_i.get("name", ""))
                        if _inm in q_s or _inm in d_s:
                            mutated = True
                            if _i.get("category") == CAT_PROT:
                                _i["name"] = "Pechuga de pavo"
                            elif _i.get("category") == CAT_DAIRY:
                                _i["name"] = "Queso cottage"
                            elif _i.get("category") == CAT_FRUIT:
                                _i["name"] = "Fresas"
                            elif _i.get("category") == CAT_VEG:
                                _i["name"] = "Calabacitas"
                            else:
                                _i["name"] = "Sal de mar"
                                _i["amount"] = 6
                                _i["per_guest"] = 1
                                _i["unit"] = "g"
                    _m[_nk] = _m[_rk]["title"]
                if mutated:
                    _mac = _cmb(_m, diners=6)
                    _m["fat_g"] = _mac["fat_g"]
                    _m["protein_g"] = _mac["protein_g"]
                    _m["net_carbs_g"] = _mac["net_carbs_g"]
                    _m["fiber_g"] = _mac["fiber_g"]
                    _m["starter_recipe"] = build_cook_mode_typed_recipe(_m["starter"])
                    _m["main_recipe"] = build_cook_mode_typed_recipe(_m["main"])
                    _m["side_recipe"] = build_cook_mode_typed_recipe(_m["side"])

    # Resolver automáticamente ventana móvil de 3 semanas previas (N-3, N-2, N-1) cuando no se inyecta completa
    resolved_history: List[Dict[str, Any]] = list(history_weeks or [])
    if tw >= 48:
        root_dir = Path(__file__).resolve().parents[2]
        by_num: Dict[int, Dict[str, Any]] = {}
        for hw in resolved_history:
            if isinstance(hw, dict):
                wname = str(hw.get("week_name") or hw.get("week_label") or "")
                import re as _re_hw
                m_w = _re_hw.search(r"Semana\s+(\d+)", wname, _re_hw.IGNORECASE)
                if m_w:
                    by_num[int(m_w.group(1))] = hw
        ordered_three: List[Dict[str, Any]] = []
        for prev_num in (tw - 3, tw - 2, tw - 1):
            if prev_num in by_num:
                ordered_three.append(by_num[prev_num])
            else:
                p_file = root_dir / f"semana_{prev_num}_master.json"
                if p_file.exists():
                    try:
                        ordered_three.append(json.loads(p_file.read_text(encoding="utf-8")))
                    except Exception:
                        pass
        if ordered_three:
            resolved_history = ordered_three

    week_plan = {
        "week_name": meta["week_name"],
        "week_label": meta["week_label"],
        "week_start": meta["week_start"],
        "date_range": meta["date_range"],
        "diners_count": diners_count,
        "cycle_id": cycle_id,
        "heptagon_v17": tw >= 45,
        "culinary_schools": list(SEVEN_CULINARY_SCHOOLS.keys()) if tw >= 45 else [],
        "days": days_list,
        "selected_harvest": list(harvest),
    }

    prev_week = resolved_history[-1] if resolved_history else None
    report = assert_zero_violations(
        week_data=week_plan,
        pantry_stock=pantry,
        farm_harvest=harvest,
        enforce_pantry_overdraft=True,
        prev_week_data=prev_week,
        history_weeks=resolved_history,
        quarantine_items=eff_quarantine if tw >= 48 else None,
        deleted_pantry_items=eff_del_pantry if tw >= 48 else None,
        deleted_farm_items=eff_del_farm if tw >= 48 else None,
        require_cook_mode_recipes=(tw >= 48),
    )
    week_plan["hard_gate_audit"] = report
    return week_plan


if __name__ == "__main__":
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent.parent
    s43_path = root / "semana_43_master.json"
    s43_data = json.loads(s43_path.read_text(encoding="utf-8")) if s43_path.exists() else None
    history = [s43_data] if s43_data else []

    s44_plan = generate_week_with_tilo_cortex(44, history_weeks=history)
    s44_out = root / "semana_44_master.json"
    s44_out.write_text(json.dumps(s44_plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] Generada y auditada {s44_plan['week_name']} (Ciclo {s44_plan['cycle_id']}) -> {s44_out}")

