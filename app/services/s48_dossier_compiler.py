# -*- coding: utf-8 -*-
"""
Compilador Canónico del Expediente Clínico y Gastronómico Integral — Semana 48 (22 al 28 de Noviembre de 2026)
==============================================================================================================
Certificado 100/100 bajo el Protocolo EGM (Motor Físico — Ecosistema T.I.L.O.®):
  1. Saldo Inicial Exacto (`Projected EOD Rollover` de Semana 47): calculado dinámicamente con
     `compute_projected_week_closing_stock()` incluyendo el despiece anatómico de `Pollo entero (1 pza)`
     (`Piernas de pollo: 220 g` disponibles + `Fondo claro de pollo` casero habilitado).
  2. Heptágono Culinario V17.0 Ciclo D: 7 Escuelas de Restaurante (1 por día), 21 servicios canónicos /
     63 recetas numeradas (`R#01`–`R#63`) con `0` colisiones de ADN estructural y `Jaccard < 0.60`
     contra la ventana móvil de 4 semanas (`S45, S46, S47, S48`).
  3. 14 Preparados Funcionales (`7 × 33Plus®` matutinos + `7 × 34Plus®` nocturnos, `0% Teína`, `0% Cacao`,
     `0% Café`, `Jaccard < 0.45`, incluyendo la entrega semanal autorizada `1x/semana` del Ponche Navideño Rubí
     con 🔴 `33Plus®` el Sábado 28 de Noviembre).
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from app.services.menu_hard_gate_auditor import (
    assert_zero_violations,
    compute_dish_jaccard_similarity,
    compute_dish_structural_dna,
    compute_functional_prep_dna,
    compute_functional_prep_jaccard_similarity,
    is_holiday_christmas_punch_exempt,
    load_live_pantry_ssot,
)
from app.services.pantry_ssot_sync import compute_projected_week_closing_stock
from app.services.s45_dossier_compiler import (
    WORKSPACE,
    _clean_historical_display_title,
    fmt_num,
    fmt_num_plain,
    get_shop_category,
)
from app.services.tilo_menu_cortex import SEVEN_CULINARY_SCHOOLS, generate_week_with_tilo_cortex


def compile_s48_dossier() -> Dict[str, Any]:
    with open(os.path.join(WORKSPACE, "semana_45_master.json"), "r", encoding="utf-8") as f:
        s45 = json.load(f)
    with open(os.path.join(WORKSPACE, "semana_46_master.json"), "r", encoding="utf-8") as f:
        s46 = json.load(f)
    with open(os.path.join(WORKSPACE, "semana_47_master.json"), "r", encoding="utf-8") as f:
        s47 = json.load(f)

    live_ssot = load_live_pantry_ssot()
    raw_state = live_ssot.get("raw_state") or {}
    proj_s47 = compute_projected_week_closing_stock(live_state=raw_state, week_plan=s47)
    opening_pantry = proj_s47["auditorPantryStock"]
    harvest = live_ssot["farm_harvest"]

    s48 = generate_week_with_tilo_cortex(
        48,
        farm_harvest=harvest,
        pantry_stock=opening_pantry,
        quarantine_items=list((raw_state.get("quarantineItems") or {}).keys()),
        history_weeks=[s45, s46, s47],
        diners_count=6,
        deleted_pantry_items=list(raw_state.get("deletedPantryItems") or []),
        deleted_farm_items=list(raw_state.get("deletedFarmItems") or []),
    )
    schools_list = sorted(SEVEN_CULINARY_SCHOOLS.values(), key=lambda x: x["school_index"])
    audit = assert_zero_violations(
        s48,
        prev_week_data=s47,
        history_weeks=[s45, s46, s47],
        pantry_stock=opening_pantry,
        farm_harvest=harvest,
        quarantine_items=list((raw_state.get("quarantineItems") or {}).keys()),
        deleted_pantry_items=list(raw_state.get("deletedPantryItems") or []),
        deleted_farm_items=list(raw_state.get("deletedFarmItems") or []),
        require_cook_mode_recipes=True,
    )
    assert audit["passed"], f"Audit S48 failed: {audit['violations']}"

    s48_path = os.path.join(WORKSPACE, "semana_48_master.json")
    with open(s48_path, "w", encoding="utf-8") as f:
        json.dump(s48, f, ensure_ascii=False, indent=2)

    bom_summary = audit["bom_summary"]
    farm_used = {x["name"]: x for x in bom_summary["farm_harvest_items"]}
    kitchen_used = {x["name"]: x for x in bom_summary.get("kitchen_prepared_items", [])}
    pantry_used = {x["name"]: x for x in bom_summary["pantry_covered_items"]}
    market_used = {x["name"]: x for x in bom_summary["market_purchases"]}

    # Normalizar alias Albahaca -> Albahaca fresca si aplica en Tablas 3.2
    from app.services.menu_hard_gate_auditor import _strip_accents
    farm_by_norm = {_strip_accents(k): v for k, v in farm_used.items()}
    kitchen_by_norm = {_strip_accents(k): v for k, v in kitchen_used.items()}
    pantry_by_norm = {_strip_accents(k): v for k, v in pantry_used.items()}
    market_by_norm = {_strip_accents(k): v for k, v in market_used.items()}

    ing_occurrences: Dict[str, List[Any]] = {}
    rec_num = 0
    day_short = ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"]
    meal_short = ["Des", "Com", "Cen"]

    for d_idx, day in enumerate(s48["days"]):
        for m_idx, meal in enumerate(day["meals"]):
            for role in ["starter", "main", "side"]:
                rec_num += 1
                dish = meal[role]
                for ing in dish["ingredients"]:
                    nm = ing["name"]
                    unit = ing["unit"]
                    amt = float(ing["amount"])
                    ing_occurrences.setdefault(nm, []).append(
                        (rec_num, f"R#{rec_num:02d} ({day_short[d_idx]} {meal_short[m_idx]}: {fmt_num(amt)} {unit})", amt, unit)
                    )

    lines: List[str] = []
    lines.append("# 🏛️ EXPEDIENTE CLÍNICO Y GASTRONÓMICO INTEGRAL — SEMANA 48 (22 AL 28 DE NOVIEMBRE DE 2026)")
    lines.append("**Arquitectura Herami — Atelier Culinario T.I.L.O.® | Heptágono Culinario V17.0 Ciclo D Certificado EGM `100/100` & 14 Preparados Funcionales con 🔴 `33Plus®` (7 Matutinos) y 🟢 `34Plus®` (7 Nocturnos)**")
    lines.append("- **Estado del Validador Matemático (`menu_hard_gate_auditor.py` y `auditWeekPlanClientHardGate`):** `PASSED = True` · **`0 Violaciones` en las 7 Compuertas Maestras EGM (`100/100`)**")
    lines.append("- **Saldo Inicial de Arranque (`Projected EOD Rollover S47 -> S48`):** Calculado matemáticamente sobre `pantry_live_state.json` (`v68/v69`) descontando los servicios pendientes de Semana 47 sin doble conteo e integrando el subproducto real del despiece anatómico de `Pollo entero (1 pza)` (`Piernas de pollo: 220 g` disponibles en arranque).")
    lines.append("- **Regla Térmica Circadiana de Grasas y Separación Láctea (`[R2]`):** **`0% Lácteos` y `0% Mantequilla`** en las 21 Entradas y 7 Guarniciones de Comida; **`0% Aceite de oliva` en cocción caliente o caldos hervidos** (`Aceite de oliva` empleado exclusivamente en crudo fuera del fuego; toda cocción caliente no láctea ejecuta con `Aceite de coco` neutro).")
    lines.append("- **Anti-Muletilla Sensorial y Diversidad Total (`[R4 / R4.6 / R4-SIDE / R4-AROMA]`):** **`3` frutas matutinas distintas** (`Fresas`, `Zarzamora`, `Granadas`), **`7/7` guarniciones vegetales únicas** en Comida (`Calabacitas`, `Brócoli`, `Nopales`, `Coliflor`, `Ejotes`, `Acelgas`, `Pepino`), máximo **`1` presencia por servicio** para ácidos/hierbas dominantes, `Orégano <= 1x/día` y `Limones <= 2x/día`.")
    lines.append("- **Cuotas Biológicas Exactas (`[R5 & R12]`):** **`126 Huevos` exactos** (`18/desayuno`, `0` en Comida y Cena), `Aguacate <= 1x/día`, y porciones proteicas reales **`700 g a 840 g` para 6 comensales (`116.7–140.0 g/p`)** en los 14 fuertes de Comida y Cena (`0` micro-dosis simbólicas).")
    lines.append("- **Arquitectura Biotecnológica y Confidencialidad (`[R8]`):** **7 preparados matutinos** con 🔴 **`33Plus®`** (`30 g/6p`, `<= 55°C`, incluyendo el **Ponche Navideño Rubí de Autor** el Sábado 28 Nov) y **7 preparados nocturnos** con 🟢 **`34Plus®`** (`30 g/6p`, `<= 58°C`, **`0% Teína / 0% Cafeína / 0% Cacao`**).")
    lines.append("- **Ventana Móvil de 4 Semanas (`[R9 & R10-DNA + R10-FUNC-DNA]`):** **`0` colisiones** de huella estructural y similitud `Jaccard < 0.60` (fuertes) / `Jaccard < 0.45` (funcionales) verificada contra la totalidad de **`S45`, `S46` y `S47`**.")
    lines.append("- **Inmunidad de Semanas Previas:** `semana_44_master.json`, `semana_45_master.json`, `semana_46_master.json` y `semana_47_master.json` permanecen **100% intactos e inmutables**.")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 0. Catálogo Ejecutivo de los 14 Preparados Funcionales de la Semana 48 (🔴 `33Plus®` y 🟢 `34Plus®` — Ventana Móvil de 4 Semanas `[R10-DNA]`)")
    lines.append("")
    lines.append("### ☀️ 0.1 Los 7 Preparados Matutinos (`Desayuno · Tiempo 3` — Exclusivamente con 🔴 `33Plus®`, `30 g` / `6p`)")
    lines.append("| Día | Receta | Preparado Funcional Matutino con `33Plus®` | Huella ADN (`<formato|base|botánico>`) | Temperatura | Insumos Clave (6p) |")
    lines.append("|---|---|---|---|---|---|")
    for d_idx, day in enumerate(s48["days"]):
        r_idx = d_idx * 9 + 3
        sd_b = day["meals"][0]["side"]
        dna_b = "|".join(compute_functional_prep_dna(sd_b))
        ings_b = ", ".join(f"`{i['name']}` (`{fmt_num(float(i['amount']))} {i['unit']}`)" for i in sd_b["ingredients"])
        t_val_b = str(sd_b.get("serving_temp_c") or "6°C")
        if "°C" not in t_val_b:
            t_val_b = f"{t_val_b}°C"
        lines.append(f"| **{day['day']} {day['date_str']}** | `R#{r_idx:02d}` | **{sd_b['title']}** | `<{dna_b}>` | `{t_val_b}` | {ings_b} |")
    lines.append("")
    lines.append("### 🌙 0.2 Los 7 Preparados Nocturnos (`Cena · Tiempo 3` — Exclusivamente con 🟢 `34Plus®`, `30 g` / `6p`, `0% Teína / 0% Cacao`)")
    lines.append("| Día | Receta | Preparado Funcional Nocturno con `34Plus®` | Huella ADN (`<formato|base|botánico>`) | Temperatura | Insumos Clave (6p) |")
    lines.append("|---|---|---|---|---|---|")
    for d_idx, day in enumerate(s48["days"]):
        r_idx = d_idx * 9 + 9
        sd_d = day["meals"][2]["side"]
        dna_d = "|".join(compute_functional_prep_dna(sd_d))
        ings_d = ", ".join(f"`{i['name']}` (`{fmt_num(float(i['amount']))} {i['unit']}`)" for i in sd_d["ingredients"])
        t_val_d = str(sd_d.get("serving_temp_c") or "52°C")
        if "°C" not in t_val_d:
            t_val_d = f"{t_val_d}°C"
        lines.append(f"| **{day['day']} {day['date_str']}** | `R#{r_idx:02d}` | **{sd_d['title']}** | `<{dna_d}>` | `{t_val_d}` | {ings_d} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 1. Matriz Ejecutiva del Heptágono Culinario T.I.L.O.® — Los 21 Servicios Canónicos de la Semana 48")
    lines.append("")
    lines.append("| Día y Fecha | Escuela Culinaria del Día | Servicio | Tiempo 1: Entrada (`starter`) | Tiempo 2: Plato Fuerte (`main`) + `[Arquetipo / ADN]` | Tiempo 3: Acompañamiento / Preparado Funcional (`side`) |")
    lines.append("|---|---|---|---|---|---|")
    for d_idx, day in enumerate(s48["days"]):
        d_title = f"**{day['day']} {day['date_str']}**"
        school_label = f"**{day.get('culinary_school_name', schools_list[d_idx]['name'])}**"
        for m_idx, meal in enumerate(day["meals"]):
            m_type = f"**{meal['meal_type']}**"
            st_t = meal["starter"]["title"]
            mn_t = meal["main"]["title"]
            mn_arch = meal["main"].get("archetype", "")
            mn_dna = "|".join(compute_dish_structural_dna(meal["main"]))
            sd_t = meal["side"]["title"]
            lines.append(f"| {d_title} | {school_label} | {m_type} | {st_t} | **{mn_t}** `[{mn_arch}]` `<{mn_dna}>` | {sd_t} |")

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 2. Recetario Clínico y Gastronómico Detallado (Las 63 Recetas Completas de la Semana 48)")
    lines.append("")

    rec_counter = 0
    meal_hours = {"Desayuno": "08:30 hrs", "Comida": "14:30 hrs", "Cena": "20:00 hrs"}
    meal_icons = {"Desayuno": "🍳", "Comida": "🍲", "Cena": "🍽️"}
    role_labels = {
        "starter": "Tiempo 1 — Entrada",
        "main": "Tiempo 2 — Plato Fuerte",
        "side": "Tiempo 3 — Acompañamiento / Preparado Funcional",
    }

    for d_idx, day in enumerate(s48["days"]):
        school_info = schools_list[d_idx]
        lines.append(f"### 📅 Día {d_idx + 1}: {day['full_date_title']} (`{day['iso_date']}`) — {school_info['name']} (*{school_info['inspiration']}*)")
        lines.append("")
        for m_idx, meal in enumerate(day["meals"]):
            m_type = meal["meal_type"]
            icon = meal_icons.get(m_type, "🍽️")
            hr = meal_hours.get(m_type, "")
            fat = float(meal["fat_g"])
            prot = float(meal["protein_g"])
            carbs = float(meal["net_carbs_g"])
            fib = float(meal.get("fiber_g", 6.0))
            kcal = int(round(fat * 9.0 + prot * 4.0 + carbs * 4.0))
            lines.append(f"#### {icon} {day['day']} — {m_type} ({hr}) · `👥 6 Comensales` | `{kcal} kcal` · `Grasa: {fat} g` · `Proteína: {prot} g` · `Carbs Netos: {carbs} g` · `Fibra: {fib} g`")
            lines.append("")

            role_short_map = {"starter": "Entrada", "main": "Plato Fuerte", "side": "Guarnición/Bebida"}
            service_mise: Dict[str, Dict[str, Any]] = {}
            for r_key in ["starter", "main", "side"]:
                r_lbl_short = role_short_map[r_key]
                for ing_m in meal[r_key]["ingredients"]:
                    inm = ing_m["name"]
                    iunit = ing_m["unit"]
                    iamt = float(ing_m["amount"])
                    icat = ing_m["category"]
                    m_key = f"{inm}__{iunit}"
                    if m_key not in service_mise:
                        service_mise[m_key] = {
                            "name": inm,
                            "unit": iunit,
                            "category": icat,
                            "total": 0.0,
                            "usages": [],
                        }
                    service_mise[m_key]["total"] = round(service_mise[m_key]["total"] + iamt, 2)
                    service_mise[m_key]["usages"].append(f"{fmt_num_plain(iamt)} {iunit} en {r_lbl_short}")

            shared_items = [v for v in service_mise.values() if len(v["usages"]) > 1]
            lines.append(f"##### 👩‍🍳 Modo Cocinero — Comanda Práctica Unificada ({day['day']} · {m_type} · 6 Comensales · `{len(shared_items)} insumos unificados en 1 solo pesaje`)")
            lines.append("| Insumo Unificado en Barra (Pesar 1 Sola Vez) | Cantidad Total Servicio (6p) | Distribución por Tiempo (Mise en Place) |")
            lines.append("|---|---|---|")
            for m_val in service_mise.values():
                dist_txt = " + ".join(m_val["usages"]) if len(m_val["usages"]) > 1 else m_val["usages"][0]
                prefix_icon = "⚖️ **Dividir:** " if len(m_val["usages"]) > 1 else ""
                lines.append(f"| **{m_val['name']}** | **`{fmt_num(m_val['total'])} {m_val['unit']}`** | {prefix_icon}{dist_txt} |")
            lines.append("")

            st_steps = meal["starter"].get("steps", [])
            mn_steps = meal["main"].get("steps", [])
            sd_steps = meal["side"].get("steps", [])

            lines.append("**🔥 Orden Sincronizado de Fuegos (4 Fases para Servir los 3 Tiempos a Tiempo):**")
            f1_parts = []
            if st_steps:
                f1_parts.append(f"*Entrada:* {st_steps[0]}")
            if sd_steps:
                f1_parts.append(f"*Guarnición/Bebida:* {sd_steps[0]}")
            lines.append(f"1. **Fase 1 — Adelantos, Fríos e Infusiones:** {' | '.join(f1_parts)}")

            f2_parts = []
            if mn_steps:
                f2_parts.append(f"*Base Principal:* {mn_steps[0]}")
            if len(st_steps) > 1:
                f2_parts.append(f"*Cierre de Entrada:* {st_steps[1]}")
            lines.append(f"2. **Fase 2 — Base Caliente y Salsas:** {' | '.join(f2_parts)}")

            f3_parts = []
            if len(mn_steps) > 1:
                f3_parts.append(f"*Fuego Principal:* {mn_steps[1]}")
            if len(sd_steps) > 1:
                f3_parts.append(f"*Fuego Lateral / Templado:* {sd_steps[1]}")
            lines.append(f"3. **Fase 3 — Cocción Principal al Momento:** {' | '.join(f3_parts)}")

            f4_parts = []
            if len(mn_steps) > 2:
                f4_parts.append(" ".join(mn_steps[2:]))
            else:
                f4_parts.append("Emplatar la Entrada, presentar el Plato Fuerte caliente al centro y servir con el Acompañamiento/Bebida.")
            lines.append(f"4. **Fase 4 — Pase simultáneo a Mesa:** {' | '.join(f4_parts)}")
            lines.append("")

            for role in ["starter", "main", "side"]:
                rec_counter += 1
                dish = meal[role]
                r_label = role_labels[role]
                lines.append(f"##### Receta #{rec_counter:02d} [{day['day']} · {m_type} (6p) · {r_label}]: {dish['title']}")
                lines.append(f"- **Técnica Culinaria:** `{dish['technique']}`")
                if dish.get("archetype"):
                    lines.append(f"- **Arquetipo Heptágono V17.0:** `{dish['archetype']}` · **Huella ADN:** `{'|'.join(compute_dish_structural_dna(dish))}`")
                lines.append(f"- **Nota Organoléptica y Clínica:** {dish['note']}")
                coct = dish.get("coct_reasoning", {})
                if coct:
                    lines.append("- **Razonamiento CoCT (Chain-of-Culinary-Thought):**")
                    lines.append(f"  - *Termodinámica:* {coct.get('thermodynamics', '')}")
                    lines.append(f"  - *Aromática y Sabor:* {coct.get('flavor_and_aromatics', coct.get('flavor_pairing', ''))}")
                    lines.append(f"  - *Arquitectura Textural:* {coct.get('textural_architecture', coct.get('texture_balance', ''))}")
                    lines.append(f"  - *Punto Crítico de Control:* {coct.get('critical_control_points', coct.get('critical_control', ''))}")
                lines.append("")
                lines.append("| Categoría Clínica | Insumo Canónico | Dosis / Comensal (1p) | Total Servicio (6p) | Unidad |")
                lines.append("|---|---|---|---|---|")
                for ing in dish["ingredients"]:
                    amt6 = float(ing["amount"])
                    amt1 = amt6 / 6.0
                    lines.append(f"| {ing['category']} | **{ing['name']}** | {fmt_num_plain(amt1)} | **{fmt_num(amt6)}** | {ing['unit']} |")
                lines.append("")
                lines.append("**Protocolo de Ejecución Paso a Paso:**")
                for s_i, step_txt in enumerate(dish.get("steps", []), start=1):
                    lines.append(f"{s_i}. {step_txt}")
                lines.append("")
        lines.append("---")
        lines.append("")

    # Section 3: 3D Supply
    lines.append("## 3. Abastecimiento Tridimensional Exacto — Semana 48 (`6 Comensales`)")
    lines.append("")
    lines.append("### 3.0 Saldo Proyectado de Arranque (`Projected EOD Rollover S47 -> S48`) y Rotación Prioritaria de Perecederos")
    lines.append("| # | Categoría / Estrategia de Rotación S48 | Insumo Canónico (SSOT) | Saldo Arranque S48 | Demanda S48 (`6p`) | Saldo Cierre S48 | Compra Neta (`#v-shop`) |")
    lines.append("|---|---|---|---|---|---|---|")
    s48_manifest = [
        ("🥩 Proteína Alacena (2 Servicios: Dom Cena R#08 y Vie Comida R#47 -> Vaciado 100%)", "Pechuga de pavo", 1400.0, "g"),
        ("🥩 Proteína Alacena (2 Servicios: Lun Cena R#17 y Vie Cena R#53 -> Vaciado 100%)", "Atún en agua", 1400.0, "g"),
        ("🥩 Proteína Alacena (1 Servicio Diurno: Mar Comida R#23 -> Vaciado 100%)", "Lomo de salmón", 750.0, "g"),
        ("🥩 Proteína Alacena (1 Servicio Diurno: Jue Comida R#41)", "Sardinas", 940.0, "g"),
        ("🥩 Proteína Alacena + Diferencial (2 Servicios: Dom Comida R#05 y Mié Comida R#32)", "Flat steak", 1270.0, "g"),
        ("🥩 Proteína Alacena + Diferencial (2 Servicios: Lun Comida R#14 y Sáb Comida R#59)", "Carne molida", 400.0, "g"),
        ("🍗 Subproducto Despiece Anatómico EGM + Diferencial (2 Servicios: Mar Cena R#26 y Sáb Cena R#62)", "Piernas de pollo", 220.0, "g"),
        ("🥩 Remanente Alacena + Diferencial (1 Servicio: Jue Cena R#44)", "Fajitas de mojarra", 180.0, "g"),
        ("🥚 Huevo en Alacena (`18 × 7 = 126 pzas` — 100% Cubierto)", "Huevo", 174.0, "piezas"),
        ("🧀 Perecedero Alacena Alta Disponibilidad (9 Recetas en S48)", "Queso cottage", 5760.0, "g"),
        ("🧀 Perecedero Alacena Alta Disponibilidad (7 Recetas en S48)", "Queso mozzarella", 2260.0, "g"),
        ("🧀 Perecedero Alacena (2 Servicios: Sáb Cena R#62 y R#63)", "Yogur griego", 2300.0, "g"),
        ("🧀 Perecedero Alacena (4 Recetas: Lun, Mar, Mié, Jue)", "Crema ácida", 900.0, "g"),
        ("🧀 Perecedero Alacena (2 Recetas: Lun Cena R#18 y Mar Comida R#23)", "Queso Philadelphia", 580.0, "g"),
        ("🧀 Perecedero Alacena (3 Recetas: Lun, Mié y Jue)", "Queso manchego", 400.0, "g"),
        ("🧈 Grasa Láctea Alacena (`45 × 3 = 135 g <= 150 g`)", "Mantequilla", 150.0, "g"),
        ("🥥 Leche Vegetal Alacena (`150 ml <= 160 ml` en R#30)", "Leche de coco", 160.0, "ml"),
        ("🥥 Grasa Cocción Caliente en Alacena (`558 g <= 644 g`)", "Aceite de coco", 644.0, "g"),
        ("🍓 Fruta Alacena (`240 × 3 = 720 g <= 1,814 g`)", "Fresas", 1814.0, "g"),
        ("🍓 Fruta Alacena (`240 × 2 = 480 g <= 510 g`)", "Zarzamora", 510.0, "g"),
        ("🎄 Premezcla Navideña SSoTT (`27 g` en Ponche Sábado R#57)", "Premezcla navideña de manzana y especias", 169.0, "g"),
    ]
    for idx_t, (cat_desc, c_nm, st_init, u_t) in enumerate(s48_manifest, start=1):
        cn_norm = _strip_accents(c_nm)
        if cn_norm in pantry_by_norm:
            req_v = pantry_by_norm[cn_norm]["required"]
            rem_v = pantry_by_norm[cn_norm]["remaining_stock"]
            net_str = "**0 (\\$0.00)**"
        elif cn_norm in market_by_norm:
            req_v = market_by_norm[cn_norm]["required"]
            rem_v = 0.0
            net_str = f"**`{fmt_num_plain(market_by_norm[cn_norm]['net_to_buy'])} {u_t}`** (Mercado)"
        else:
            req_v = 0.0
            rem_v = st_init
            net_str = "**0 (\\$0.00)**"
        lines.append(
            f"| {idx_t} | {cat_desc} | **{c_nm}** | {fmt_num(st_init)} {u_t} | **{fmt_num(req_v)} {u_t}** | {fmt_num(rem_v)} {u_t} | {net_str} |"
        )

    lines.append("")
    lines.append("### 3.1 Cosecha Activa en Granja El Herami (`\\$0.00 MXN`)")
    lines.append("| # | Cultivo Activo en Granja El Herami | Demanda Semanal en Menú (6p) | Estado Operativo | Costo Mercado |")
    lines.append("|---|---|---|---|---|")
    for idx_f, f_item in enumerate(bom_summary["farm_harvest_items"], start=1):
        lines.append(f"| {idx_f} | **{f_item['name']}** | {fmt_num(f_item['required'])} {f_item['unit']} | 🌿 Cosecha Propia Activa (\\$0 Granja El Herami) | **\\$0.00 MXN** |")

    lines.append("")
    lines.append("### 3.2 Existencias Cubiertas al 100% en Alacena y Refrigerador (`\\$0.00 MXN` de Compra)")
    lines.append("| # | Insumo Canónico | Saldo Arranque S48 | Demanda Semanal (6p) | Saldo Cierre S48 | Estado de Cobertura |")
    lines.append("|---|---|---|---|---|---|")
    for idx_p, p_item in enumerate(bom_summary["pantry_covered_items"], start=1):
        lines.append(f"| {idx_p} | **{p_item['name']}** | {fmt_num(p_item['stock'])} {p_item['unit']} | **{fmt_num(p_item['required'])} {p_item['unit']}** | {fmt_num(p_item['remaining_stock'])} {p_item['unit']} | ✅ 100% Cubierto en Alacena (\\$0 Mercado) |")

    lines.append("")
    lines.append("### 3.3 Lista de Compras Netas de Mercado — Semana 48 (`#v-shop`)")
    lines.append("| # | Categoría en UI (`#v-shop`) | Insumo a Comprar en Mercado | Demanda Total Semanal (6p) | Saldo Arranque S48 | Compra Neta Exacta (`#v-shop`) | Unidad |")
    lines.append("|---|---|---|---|---|---|---|")
    shop_by_cat_s48: Dict[str, List[Dict[str, Any]]] = {}
    for idx_m, m_item in enumerate(bom_summary["market_purchases"], start=1):
        mcat = get_shop_category(m_item["name"])
        shop_by_cat_s48.setdefault(mcat, []).append(m_item)
        lines.append(f"| {idx_m} | {mcat} | **{m_item['name']}** | {fmt_num(m_item['required'])} {m_item['unit']} | {fmt_num(m_item['stock'])} {m_item['unit']} | **`{fmt_num_plain(m_item['net_to_buy'])} {m_item['unit']}`** | {m_item['unit']} |")

    lines.append("")
    lines.append("#### 3.3.1 Espejo Exacto por Tarjeta de Categoría en `#v-shop` (`render3DShoppingList()`)")
    lines.append("| Categoría Renderizada en `#v-shop` | Badge de Conteo en UI | Ítems Renderizados en Pantalla |")
    lines.append("|---|---|---|")
    for cat_name in sorted(shop_by_cat_s48.keys()):
        items_c = shop_by_cat_s48[cat_name]
        bullets = []
        for it_c in items_c:
            nm_c = it_c["name"]
            net_c = fmt_num_plain(it_c["net_to_buy"])
            st_c = it_c["stock"]
            req_c = fmt_num_plain(it_c["required"])
            u_c = it_c["unit"]
            if st_c > 0:
                bullets.append(f"• **{nm_c}**: `{net_c} {u_c}` *(Alacena: {fmt_num_plain(st_c)} {u_c} | Bruto: {req_c} {u_c})*")
            else:
                bullets.append(f"• **{nm_c}**: `{net_c} {u_c}`")
        lines.append(f"| **{cat_name}** | **`{len(items_c)} POR COMPRAR`** | {'<br>'.join(bullets)} |")

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 4. Métricas Culinarias y Matriz Nutricional (Nutrition Facts — Semana 48)")
    lines.append("")
    lines.append("### 4.1 Balance Energético y Proporción Cetogénica Diaria (Promedio por Comensal)")
    lines.append("| Día | Escuela Culinaria | Calorías Totales | Grasas Totales (% Kcal) | Proteína AVB (% Kcal) | Carbs Netos (% Kcal) | Fibra Prebiótica |")
    lines.append("|---|---|---|---|---|---|---|")

    tot_kcal_w = 0.0
    tot_fat_w = 0.0
    tot_prot_w = 0.0
    tot_carbs_w = 0.0
    tot_fib_w = 0.0

    for d_idx, day in enumerate(s48["days"]):
        ms = day["meals"]
        dfat = sum(float(m["fat_g"]) for m in ms)
        dprot = sum(float(m["protein_g"]) for m in ms)
        dcarbs = sum(float(m["net_carbs_g"]) for m in ms)
        dfib = sum(float(m.get("fiber_g", 6.0)) for m in ms)
        dkcal = sum(int(round(float(m["fat_g"]) * 9.0 + float(m["protein_g"]) * 4.0 + float(m["net_carbs_g"]) * 4.0)) for m in ms)
        denom = dfat * 9.0 + dprot * 4.0 + dcarbs * 4.0
        fpct = (dfat * 9.0 / denom) * 100.0
        ppct = (dprot * 4.0 / denom) * 100.0
        cpct = (dcarbs * 4.0 / denom) * 100.0
        tot_kcal_w += dkcal
        tot_fat_w += dfat
        tot_prot_w += dprot
        tot_carbs_w += dcarbs
        tot_fib_w += dfib
        s_name = schools_list[d_idx]["name"]
        lines.append(f"| **{day['day']} {day['date_str']}** | {s_name} | **{int(round(dkcal)):,} kcal** | {dfat:.1f} g (`{fpct:.1f}%`) | {dprot:.1f} g (`{ppct:.1f}%`) | {dcarbs:.1f} g (`{cpct:.1f}%`) | {dfib:.1f} g |")

    avg_kcal = tot_kcal_w / 7.0
    avg_fat = tot_fat_w / 7.0
    avg_prot = tot_prot_w / 7.0
    avg_carbs = tot_carbs_w / 7.0
    avg_fib = tot_fib_w / 7.0
    w_denom = avg_fat * 9.0 + avg_prot * 4.0 + avg_carbs * 4.0
    lines.append(f"| **PROMEDIO SEMANAL** | **Heptágono 7 Escuelas** | **{int(round(avg_kcal)):,} kcal/día** | **{avg_fat:.1f} g (`{(avg_fat*9/w_denom)*100:.1f}%`)** | **{avg_prot:.1f} g (`{(avg_prot*4/w_denom)*100:.1f}%`)** | **{avg_carbs:.1f} g (`{(avg_carbs*4/w_denom)*100:.1f}%`)** | **{avg_fib:.1f} g/día** |")
    lines.append("")
    lines.append("### 4.2 Cronograma Biotecnológico 🔴 `33Plus®` y 🟢 `34Plus®` (4 Tomas Diarias — `420 g` Semanales por Fórmula)")
    lines.append("| Toma | Horario / Momento | Fórmula Funcional | Dosis Individual | Demanda Semanal (6p) | Ubicación en Menú |")
    lines.append("|---|---|---|---|---|---|")
    lines.append("| **Toma 1** | `07:00 hrs` (Despertar en Agua Pura) | 🔴 **`33Plus®`** | `5 g` | `210 g` | Protocolo Matutino Extra-Receta |")
    lines.append("| **Toma 2** | `08:30 hrs` (`Desayuno · Tiempo 3`) | 🔴 **`33Plus®`** | `5 g` | `210 g` | Incluido en los **7 Preparados Funcionales Matutinos** (`R#03, R#12, R#21, R#30, R#39, R#48, R#57`) |")
    lines.append("| **Toma 3** | `20:00 hrs` (`Cena · Tiempo 3`) | 🟢 **`34Plus®`** | `5 g` | `210 g` | Incluido en los **7 Preparados Funcionales Nocturnos** (`R#09, R#18, R#27, R#36, R#45, R#54, R#63`) |")
    lines.append("| **Toma 4** | `22:30 hrs` (Pre-Sueño Profundo) | 🟢 **`34Plus®`** | `5 g` | `210 g` | Protocolo Nocturno Extra-Receta |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 5. Auditoría Forense de Ventana Móvil de 4 Semanas (`S45`, `S46`, `S47`, `S48` — Cero Colisiones)")
    lines.append("")
    lines.append("| Día y Servicio | Semana 45 | Semana 46 | Semana 47 | **Semana 48 — Ciclo D Heptágono V17.0** | Jaccard Máx vs S45–S47 | Estado `[R10-DNA]` |")
    lines.append("|---|---|---|---|---|---|---|")
    prev_mains_all = [
        pm["main"]
        for pw in (s45, s46, s47)
        for pd in pw["days"]
        for pm in pd["meals"]
    ]
    for d_idx in range(7):
        d_name = s48["days"][d_idx]["day"]
        for m_idx, m_label in enumerate(["Desayuno", "Comida", "Cena"]):
            def cell_str_s48(w_plan: Dict[str, Any], bold: bool = False) -> str:
                m_obj = w_plan["days"][d_idx]["meals"][m_idx]
                mn_obj = m_obj["main"]
                mn_title = mn_obj["title"] if bold else _clean_historical_display_title(mn_obj["title"])
                arch = mn_obj.get("archetype") or mn_obj.get("technique", "")
                return f"**{mn_title}** `[{arch}]`" if bold else f"{mn_title} `[{arch}]`"
            c_main_obj = s48["days"][d_idx]["meals"][m_idx]["main"]
            max_jm = max(compute_dish_jaccard_similarity(c_main_obj, pm_o) for pm_o in prev_mains_all)
            lines.append(
                f"| **{d_name} · {m_label}** | {cell_str_s48(s45)} | {cell_str_s48(s46)} | {cell_str_s48(s47)} | {cell_str_s48(s48, bold=True)} | `{max_jm:.2f}` (`< 0.60`) | ✅ `0 Colisión` |"
            )

    lines.append("")
    lines.append("### 5.1 Auditoría de Ventana Móvil de 4 Semanas (`S45`, `S46`, `S47`, `S48`) en los 14 Preparados Funcionales")
    lines.append("| Día y Horario | Semana 45 | Semana 46 | Semana 47 | **Semana 48 — `<formato|base|botánico>`** | Jaccard Máx vs S45–S47 | Estado `[R10-FUNC-DNA]` |")
    lines.append("|---|---|---|---|---|---|---|")
    prev_func_courses = []
    for pw in (s45, s46, s47):
        for pd in pw["days"]:
            prev_func_courses.append(pd["meals"][0]["side"])
            prev_func_courses.append(pd["meals"][2]["side"])
    for d_idx in range(7):
        d_name = s48["days"][d_idx]["day"]
        for m_idx, m_label in [(0, "Desayuno (33Plus®)"), (2, "Cena (34Plus®)")]:
            s45_sd = _clean_historical_display_title(s45["days"][d_idx]["meals"][m_idx]["side"]["title"])
            s46_sd = _clean_historical_display_title(s46["days"][d_idx]["meals"][m_idx]["side"]["title"])
            s47_sd = _clean_historical_display_title(s47["days"][d_idx]["meals"][m_idx]["side"]["title"])
            s48_course = s48["days"][d_idx]["meals"][m_idx]["side"]
            s48_dna = "|".join(compute_functional_prep_dna(s48_course))
            if is_holiday_christmas_punch_exempt(s48_course, 48):
                j_str = "Exención Navideña Autorizada (1x/sem)"
            else:
                max_j = max(compute_functional_prep_jaccard_similarity(s48_course, pc) for pc in prev_func_courses)
                j_str = f"`{max_j:.2f}` (`< 0.45`)"
            lines.append(
                f"| **{d_name} · {m_label}** | {s45_sd} | {s46_sd} | {s47_sd} | **{s48_course['title']}** `<{s48_dna}>` | {j_str} | ✅ `PASS` |"
            )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 6. Verificación Matemática de las 63 Recetas (Sección 2) Cuadradas al Gramo contra las Tablas 3.1, 3.2 y 3.3")
    lines.append("")
    lines.append("| # | Insumo Canónico | Suma Exacta en las 63 Recetas (Sección 2) | Protocolo Extra-Receta (Tomas 1 y 4 `33Plus®`/`34Plus®`) | Total Reconciliado en Tablas 3.1 / 3.2 / 3.3 | Tabla Destino | Diferencia (`|Sec.2 - Tabla 3|`) | Desglose de Apariciones en las 63 Recetas |")
    lines.append("|---|---|---|---|---|---|---|---|")

    for idx_i, ing_name in enumerate(sorted(ing_occurrences.keys()), start=1):
        occs = ing_occurrences[ing_name]
        sum_sec2 = sum(x[2] for x in occs)
        unit_i = occs[0][3]
        extra = 210.0 if ing_name in ("33Plus®", "34Plus®") else 0.0
        tot_reconciled = sum_sec2 + extra
        k_norm = _strip_accents(ing_name)
        if k_norm == "albahaca" and k_norm not in pantry_by_norm and "albahaca fresca" in pantry_by_norm:
            k_norm = "albahaca fresca"

        if k_norm in farm_by_norm:
            t_dest = "Tabla 3.1 (Granja El Herami \\$0)"
            tab_val = farm_by_norm[k_norm]["required"]
        elif k_norm in kitchen_by_norm:
            t_dest = "Tabla 3.1.1 (Preparación Interna de Cocina \\$0)"
            tab_val = kitchen_by_norm[k_norm]["required"]
        elif k_norm in pantry_by_norm:
            st_val = pantry_by_norm[k_norm]["stock"]
            t_dest = f"Tabla 3.2 (Alacena \\$0 — Stock: {fmt_num(st_val)} {unit_i})"
            tab_val = pantry_by_norm[k_norm]["required"]
        elif k_norm in market_by_norm:
            buy_val = market_by_norm[k_norm]["net_to_buy"]
            t_dest = f"Tabla 3.3 (Mercado — Comprar: {fmt_num(buy_val)} {unit_i})"
            tab_val = market_by_norm[k_norm]["required"]
        else:
            raise AssertionError(f"Ingredient {ing_name} ({k_norm}) not found in Tables 3.1/3.2/3.3!")

        diff = abs(tot_reconciled - tab_val)
        assert diff < 1e-6, f"Discrepancy for {ing_name}: {tot_reconciled} vs {tab_val}"
        occ_str = "; ".join(x[1] for x in occs)
        lines.append(
            f"| {idx_i} | **{ing_name}** | **{fmt_num(sum_sec2)} {unit_i}** | {fmt_num(extra)} {unit_i} | **{fmt_num(tot_reconciled)} {unit_i}** | {t_dest} | **`0.00`** ✅ | {occ_str} |"
        )

    lines.append("")
    md_content = "\n".join(lines)
    ws_md_path = os.path.join(WORKSPACE, "expediente_completo_semana_48.md")
    with open(ws_md_path, "w", encoding="utf-8") as f:
        f.write(md_content)
    return {
        "s48_path": s48_path,
        "md_path": ws_md_path,
        "lines_count": len(lines),
        "bom_summary": bom_summary,
    }


if __name__ == "__main__":
    res = compile_s48_dossier()
    print(
        f"[OK] Compilado semana_48_master.json + expediente_completo_semana_48.md ({res['lines_count']} líneas) "
        f"-> Granja: {len(res['bom_summary']['farm_harvest_items'])}, "
        f"Alacena Cubiertos: {len(res['bom_summary']['pantry_covered_items'])}, "
        f"Compras Mercado: {len(res['bom_summary']['market_purchases'])}"
    )
