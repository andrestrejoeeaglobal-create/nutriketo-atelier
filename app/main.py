import os
from typing import Optional
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import init_db
from app.schemas import (
    WeeklyMenuRequest, WeeklyMenuPlan,
    NegotiationRequest, NegotiationResponse,
    SuggestionRequest, SuggestionResponse,
    ShoppingSyncRequest, DishServedSyncRequest,
    PantryStatusResponse, ToggleShoppingRequest,
    InventoryIntakeRequest, InventoryIntakeResponse,
    CompilePhasesRequest, CompilePhasesResponse
)
from app.services.keto_architect import KetoAIArchitect, compile_dynamic_prep_phases
from app.services.inventory_master import InventorySyncMaster
from app.logger import logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando Arquitectura Herami API Server — Atelier T.I.L.O.® (EA_SERVER Standard)...")
    init_db()
    try:
        from app.services.vault_ssot_store import ensure_vault_initialized
        ensure_vault_initialized()
    except Exception as exc:
        logger.warning(f"Inicialización diferida de bóveda SSOT: {exc}")
    yield
    logger.info("Deteniendo Arquitectura Herami API Server...")

app = FastAPI(
    title="Arquitectura Herami API — Atelier T.I.L.O.®",
    description="Backend API RESTful con soporte multivista (Diseño Paramétrico, Fichas de Ensamblaje, Abastecimiento Tridimensional, Métricas Culinarias) e integración T.I.L.O. Cortex.",
    version="2.0.0",
    lifespan=lifespan
)

EXPLICIT_CORS_ORIGINS = [
    "https://atelier.equipoenaccion.mx",
    "https://andrestrejoeeaglobal-create.github.io",
]
ALLOWED_CORS_ORIGINS = list(
    dict.fromkeys(EXPLICIT_CORS_ORIGINS + settings.get_cors_allowed_origins())
)

architect = KetoAIArchitect()

@app.middleware("http")
async def disable_browser_cache(request, call_next):
    response = await call_next(request)
    if "Cache-Control" not in response.headers:
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    allow_private_network=True,
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

from fastapi.responses import FileResponse, HTMLResponse

@app.get("/", response_class=HTMLResponse)
@app.get("/atelier.html", response_class=HTMLResponse)
@app.get("/index.html", response_class=HTMLResponse)
def read_root():
    index_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        content = f.read()
    return HTMLResponse(
        content=content,
        headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"}
    )

@app.get("/sw.js")
def read_service_worker():
    sw_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sw.js")
    if os.path.exists(sw_path):
        return FileResponse(
            sw_path,
            media_type="application/javascript",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
    from fastapi.responses import Response
    return Response(content="// pass-through sw\n", media_type="application/javascript")

@app.get("/favicon.ico")
def read_favicon():
    from fastapi.responses import Response
    svg_icon = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<polygon points="32,4 58,19 58,45 32,60 6,45 6,19" fill="#3AAA35"/>'
        '<text x="32" y="41" font-family="Arial,sans-serif" font-size="26" font-weight="bold" fill="#ffffff" text-anchor="middle">T</text>'
        '</svg>'
    )
    return Response(
        content=svg_icon,
        status_code=status.HTTP_200_OK,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=86400"},
    )

@app.get("/mobile", response_class=HTMLResponse)
def read_mobile():
    mobile_path = os.path.join(os.path.dirname(__file__), "static", "mobile.html")
    with open(mobile_path, "r", encoding="utf-8") as f:
        content = f.read()
    return HTMLResponse(
        content=content,
        headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"}
    )

@app.get("/expediente", response_class=FileResponse)
def read_expediente():
    exp_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "expediente_nutriketo.html")
    return FileResponse(
        exp_path,
        headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"}
    )

@app.post("/api/menu/generate", response_model=WeeklyMenuPlan, status_code=status.HTTP_200_OK)
def generate_menu(request: WeeklyMenuRequest):
    """
    Genera el plan de menú semanal con escalado atómico server-side en Python.
    """
    try:
        plan = architect.generate_weekly_plan(
            diners_count=request.diners_count,
            preferences=request.preferences
        )
        return plan
    except Exception as e:
        logger.error(f"Error al generar menú semanal: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/menu/suggest", response_model=SuggestionResponse, status_code=status.HTTP_200_OK)
def suggest_menu_options(request: SuggestionRequest):
    """
    Retorna 3 sugerencias gastronómicas ultraligeras (<200ms) calibradas por comensales y cosecha.
    """
    try:
        response = architect.suggest_alternative_dishes(request)
        return response
    except Exception as e:
        logger.error(f"Error al obtener sugerencias de menú: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/menu/negotiate", response_model=NegotiationResponse, status_code=status.HTTP_200_OK)
def negotiate_menu(request: NegotiationRequest):
    """
    Procesa solicitudes de cambio de platillo con contraoferta obligatoria y reconstrucción 3D.
    """
    try:
        response = architect.negotiate_dish(request)
        return response
    except Exception as e:
        logger.error(f"Error en negociación de menú: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/shopping/items", status_code=status.HTTP_200_OK)
def get_shopping_items(day: Optional[str] = None, diners_count: int = 6):
    """
    Recupera el checklist interactivo de compras persistente en SQLite con escalado dinámico por diners_count.
    """
    try:
        items = InventorySyncMaster.get_shopping_list_items(day=day, diners_count=diners_count)
        return {"items": items, "diners_count": diners_count}
    except Exception as e:
        logger.error(f"Error al obtener checklist de compras: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/shopping/toggle", status_code=status.HTTP_200_OK)
def toggle_shopping_item(request: ToggleShoppingRequest):
    """
    Persiste en SQLite el estado del checkbox de compras (is_checked) y sincroniza la alacena.
    """
    try:
        success = InventorySyncMaster.toggle_shopping_item(request.item_id, request.is_checked)
        return {"success": success, "item_id": request.item_id, "is_checked": request.is_checked}
    except Exception as e:
        logger.error(f"Error al alternar estado de compras: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/inventory/shopping-check", response_model=PantryStatusResponse, status_code=status.HTTP_200_OK)
def sync_shopping_list(request: ShoppingSyncRequest):
    try:
        updated_pantry = InventorySyncMaster.sync_shopping_list(request.items)
        return PantryStatusResponse(pantry=updated_pantry)
    except Exception as e:
        logger.error(f"Error en sync_shopping_list: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/inventory/served-dish", response_model=PantryStatusResponse, status_code=status.HTTP_200_OK)
def sync_served_dish(request: DishServedSyncRequest):
    try:
        updated_pantry = InventorySyncMaster.sync_served_dish(request.dish_name, request.ingredients)
        return PantryStatusResponse(pantry=updated_pantry)
    except Exception as e:
        logger.error(f"Error en sync_served_dish: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/inventory/pantry", response_model=PantryStatusResponse, status_code=status.HTTP_200_OK)
def get_pantry():
    try:
        items = InventorySyncMaster.get_all_pantry_items()
        return PantryStatusResponse(pantry=items)
    except Exception as e:
        logger.error(f"Error al obtener alacena: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/inventory/intake", response_model=InventoryIntakeResponse, status_code=status.HTTP_200_OK)
def register_inventory_intake(request: InventoryIntakeRequest):
    try:
        response = InventorySyncMaster.register_inventory_intake(request)
        return response
    except Exception as e:
        logger.error(f"Error en register_inventory_intake: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/menu/compile-phases", response_model=CompilePhasesResponse, status_code=status.HTTP_200_OK)
def compile_phases(request: CompilePhasesRequest):
    """
    Micro-Agente de Ensamblaje JIT (V15.3.1):
    Compila asíncronamente las 4 fases técnicas para los platillos recibidos.
    """
    try:
        compiled_phases = {}
        for item in request.items:
            phases = compile_dynamic_prep_phases(item.dish_name, item.approved_ingredients, item.diners_count)
            compiled_phases[item.dish_name] = phases
        return CompilePhasesResponse(success=True, compiled_phases=compiled_phases)
    except Exception as e:
        logger.error(f"Error al compilar fases JIT: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health", status_code=status.HTTP_200_OK)
async def healthcheck_vault():
    """
    Endpoint de salud para NSSM (`127.0.0.1:8002`), Caddy (`:8402`) e IIS Application Initialization (`AlwaysRunning`).
    """
    from app.services.vault_ssot_store import get_vault_health_summary
    return get_vault_health_summary()


@app.post("/api/pantry/state", status_code=status.HTTP_200_OK)
@app.post("/api/v1/inventory/live-sync", status_code=status.HTTP_200_OK)
@app.post("/api/pantry/save-ssot", status_code=status.HTTP_200_OK)
async def live_sync_inventory_snapshot(payload: dict):
    """
    Persiste atómicamente cualquier cambio de inventario, check-in o auto-rescate móvil en la Bóveda SSOT
    (`SQLite WAL` + espejo `pantry_live_state.json`) bajo resolución Last-Write-Wins (`seq` / `updated_at`)
    y Regla Anti-Bucle (`HTTP 409 Conflict` ante paquetes offline obsoletos).
    """
    from fastapi.responses import JSONResponse
    from app.services.vault_ssot_store import apply_ssot_state_mutation
    try:
        result = apply_ssot_state_mutation(payload if isinstance(payload, dict) else {})
        if result.get("conflict"):
            return JSONResponse(status_code=status.HTTP_409_CONFLICT, content=result)
        return {
            "status": result["status"],
            "seq": result["seq"],
            "updated_at": result["updated_at"],
            "sha256": result["sha256"],
            "path": "pantry_live_state.json",
            "items_count": result["items_count"],
            "state": result["state"],
        }
    except Exception as e:
        logger.error(f"Error en live_sync_inventory_snapshot: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.options("/api/pantry/state", status_code=status.HTTP_204_NO_CONTENT)
async def options_live_pantry_ssot():
    """
    Responde explícitamente a sondas OPTIONS hacia /api/pantry/state
    bajo gobernanza estricta de CORSMiddleware.
    """
    from fastapi.responses import Response
    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
        headers={"Allow": "GET, POST, OPTIONS"},
    )


@app.get("/api/pantry/state", status_code=status.HTTP_200_OK)
@app.get("/api/pantry/live-state", status_code=status.HTTP_200_OK)
async def get_live_pantry_ssot():
    """
    Retorna el estado autoritativo SSOT desde la Bóveda (`SQLite WAL` + `pantry_live_state.json`).
    """
    from app.services.vault_ssot_store import get_authoritative_ssot_state
    return get_authoritative_ssot_state()


@app.post("/api/menu/generate-next-week", status_code=status.HTTP_200_OK)
async def generate_next_week_egm_endpoint(payload: Optional[dict] = None):
    """
    Endpoint Canónico del Botón `✨ Generar Nueva Semana` (Protocolo EGM 100/100):
      1. Calcula el Saldo Proyectado de Cierre (`compute_projected_week_closing_stock`) de la semana activa
         descontando turnos pendientes aún sin Check-in y aplicando el despiece anatómico sin doble conteo.
      2. Carga dinámicamente la ventana móvil de las 3 semanas previas (`N-3, N-2, N-1`).
      3. Invoca `generate_week_with_tilo_cortex` + Compuerta Dura `assert_zero_violations` (7 Categorías Maestras).
      4. Si `dry_run=False` (clic real del usuario en UI), persiste `semana_{N}_master.json` (inmunidad estricta N <= 47).
         Si `dry_run=True` (auditoría / pytest), ejecuta 100% en memoria sin escribir archivos en disco.
    """
    import json
    import re
    from app.services.menu_hard_gate_auditor import load_live_pantry_ssot
    from app.services.pantry_ssot_sync import (
        build_ssot_document_from_ui_state,
        compute_projected_week_closing_stock,
    )
    from app.services.tilo_menu_cortex import generate_week_with_tilo_cortex

    body = payload if isinstance(payload, dict) else {}
    dry_run = bool(body.get("dry_run", False))
    diners_count = int(body.get("diners_count", 6) or 6)
    from app.config import settings
    root_dir = os.path.dirname(os.path.dirname(__file__))
    vault_dir = str(settings.get_vault_dir())
    search_dirs = [vault_dir] if os.path.abspath(vault_dir) == os.path.abspath(root_dir) else [vault_dir, root_dir]

    try:
        live_override = body.get("live_state_override")
        if isinstance(live_override, dict) and live_override:
            raw_state = (
                live_override
                if "auditorPantryStock" in live_override
                else build_ssot_document_from_ui_state(live_override)
            )
        else:
            ssot_loaded = load_live_pantry_ssot()
            raw_state = ssot_loaded.get("raw_state") or build_ssot_document_from_ui_state({})

        active_week_str = str(
            body.get("active_week")
            or raw_state.get("activeWeek")
            or "Semana 47 (15 al 21 de Noviembre de 2026)"
        )
        m_act = re.search(r"semana\s+(\d+)", active_week_str, re.IGNORECASE)
        active_wnum = int(m_act.group(1)) if m_act else 47

        req_target = body.get("target_week")
        if req_target is not None:
            target_week = int(req_target)
        else:
            existing_nums = [47]
            for s_dir in search_dirs:
                if os.path.isdir(s_dir):
                    for fn in os.listdir(s_dir):
                        m_f = re.match(r"^semana_(\d+)_master\.json$", fn)
                        if m_f:
                            existing_nums.append(int(m_f.group(1)))
            target_week = max(active_wnum + 1, max(existing_nums) + 1)

        if target_week <= 47:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Inmunidad histórica activa: prohibido regenerar o sobrescribir Semana {target_week} (S44–S47 son inmutables).",
            )

        # Cargar dinámicamente las 3 semanas inmediatas anteriores (N-3, N-2, N-1)
        in_mem_hist = body.get("history_weeks") if isinstance(body.get("history_weeks"), list) else []
        by_num = {}
        for hw in in_mem_hist:
            if isinstance(hw, dict):
                m_hw = re.search(
                    r"semana\s+(\d+)",
                    str(hw.get("week_name") or hw.get("week_label") or ""),
                    re.IGNORECASE,
                )
                if m_hw:
                    by_num[int(m_hw.group(1))] = hw

        history_weeks = []
        for prev_num in (target_week - 3, target_week - 2, target_week - 1):
            if prev_num in by_num:
                history_weeks.append(by_num[prev_num])
            else:
                for s_dir in search_dirs:
                    p_path = os.path.join(s_dir, f"semana_{prev_num}_master.json")
                    if os.path.exists(p_path):
                        with open(p_path, "r", encoding="utf-8") as f_prev:
                            history_weeks.append(json.load(f_prev))
                        break

        prev_week_plan = history_weeks[-1] if history_weeks else None
        projected_rollover = compute_projected_week_closing_stock(
            live_state=raw_state,
            week_plan=prev_week_plan,
        )
        opening_auditor_pantry = projected_rollover["auditorPantryStock"]
        harvest_list = list(
            raw_state.get(
                "selectedHarvest",
                ["Nopales", "Cilantro", "Limones", "Nuez pecana", "Acelgas", "Romero", "Agua purificada", "Jamaica", "Granadas"],
            )
        )
        quarantine_keys = list((raw_state.get("quarantineItems") or {}).keys())
        deleted_pantry = list(raw_state.get("deletedPantryItems") or [])
        deleted_farm = list(raw_state.get("deletedFarmItems") or [])

        week_plan = generate_week_with_tilo_cortex(
            target_week=target_week,
            farm_harvest=harvest_list,
            pantry_stock=opening_auditor_pantry,
            quarantine_items=quarantine_keys,
            history_weeks=history_weeks,
            diners_count=diners_count,
            deleted_pantry_items=deleted_pantry,
            deleted_farm_items=deleted_farm,
        )

        persisted_path = None
        if not dry_run:
            os.makedirs(vault_dir, exist_ok=True)
            out_path = os.path.join(vault_dir, f"semana_{target_week}_master.json")
            with open(out_path, "w", encoding="utf-8") as f_out:
                json.dump(week_plan, f_out, ensure_ascii=False, indent=2)
            persisted_path = f"semana_{target_week}_master.json"

        return {
            "status": "certified_ok",
            "dry_run": dry_run,
            "persisted_file": persisted_path,
            "target_week": target_week,
            "week_label": week_plan["week_label"],
            "projected_opening_stock": {
                "pantryStock": projected_rollover["pantryStock"],
                "pending_meal_ids": projected_rollover["pending_meal_ids"],
                "chicken_anatomical_breakdown": projected_rollover["chicken_anatomical_breakdown"],
            },
            "hard_gate_audit": week_plan["hard_gate_audit"],
            "week_plan": week_plan,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error en generate_next_week_egm_endpoint: {e}")
        raise HTTPException(status_code=422, detail=str(e))




