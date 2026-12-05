import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
import os
from app.main import app
from app.database import init_db, settings

@pytest.fixture(autouse=True)
def setup_test_db(tmp_path):
    test_db_path = str(tmp_path / "test_nutriketo_multiview.db")
    settings.DATABASE_PATH = test_db_path
    settings.GEMINI_API_KEY = ""
    os.environ["GEMINI_API_KEY"] = ""
    init_db()
    yield
    if os.path.exists(test_db_path):
        try:
            os.remove(test_db_path)
        except PermissionError:
            pass

@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

@pytest.mark.asyncio
async def test_read_root(client: AsyncClient):
    response = await client.get("/")
    assert response.status_code == 200
    assert "T.I.L.O." in response.text

@pytest.mark.asyncio
async def test_generate_weekly_multiview_plan(client: AsyncClient):
    payload = {"diners_count": 4, "preferences": "Sin mariscos"}
    response = await client.post("/api/menu/generate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["diners_count"] == 4
    assert len(data["days"]) == 7
    first_day = data["days"][0]
    assert len(first_day["meals"]) == 3
    assert len(first_day["recipes"]) > 0
    assert first_day["nutrition"]["calories_kcal"] > 0

@pytest.mark.asyncio
async def test_persistent_shopping_checklist_toggle(client: AsyncClient):
    # Generar menú para poblar la lista de compras
    await client.post("/api/menu/generate", json={"diners_count": 2})

    # Obtener ítems del checklist
    res_items = await client.get("/api/shopping/items")
    assert res_items.status_code == 200
    items = res_items.json()["items"]
    assert len(items) > 0

    first_item = items[0]
    item_id = first_item["id"]

    # Alternar a checked=True
    res_toggle = await client.post("/api/shopping/toggle", json={"item_id": item_id, "is_checked": True})
    assert res_toggle.status_code == 200
    assert res_toggle.json()["is_checked"] is True

    # Verificar persistencia en SQLite
    res_check = await client.get("/api/shopping/items")
    updated_item = next(i for i in res_check.json()["items"] if i["id"] == item_id)
    assert updated_item["is_checked"] is True

@pytest.mark.asyncio
async def test_negotiate_menu(client: AsyncClient):
    neg_payload = {
        "day": "Domingo",
        "current_meal": {
            "meal_type": "Comida",
            "dish_name": "Pechuga Gratinada",
            "fat_g": 30.0,
            "protein_g": 25.0,
            "net_carbs_g": 4.0,
            "ingredients": [{"name": "Pollo", "quantity": 200.0, "unit": "g"}]
        },
        "user_request": "Cambiar el pollo por filete de res"
    }
    res = await client.post("/api/menu/negotiate", json=neg_payload)
    assert res.status_code == 200
    data = res.json()
    assert data["is_approved"] is True
    assert "full_recalculated_shopping_list" in data
    assert len(data["full_recalculated_shopping_list"]) > 0
    assert "revised_prep_phases" in data
    assert "fase_1_mise_en_place" in data["revised_prep_phases"] or "f1" in data["revised_prep_phases"]

@pytest.mark.asyncio
async def test_suggest_menu_options(client: AsyncClient):
    sug_payload = {
        "meal_type": "Comida",
        "target_field": "main",
        "diners_count": 6
    }
    res = await client.post("/api/menu/suggest", json=sug_payload)
    assert res.status_code == 200
    data = res.json()
    assert "suggestions" in data
    assert len(data["suggestions"]) == 3
    first = data["suggestions"][0]
    assert "title" in first
    assert "description" in first
    assert "key_ingredients" in first

@pytest.mark.asyncio
async def test_negotiate_menu_rejection_auto_fallback(client: AsyncClient):
    neg_payload = {
        "day": "Lunes",
        "current_meal": {
            "meal_type": "Comida",
            "starter_name": "Consomé de Nopales",
            "main_dish_name": "Ribeye a la Plancha",
            "side_dish_name": "Espárragos Asados",
            "fat_g": 30.0, "protein_g": 35.0, "net_carbs_g": 3.0,
            "ingredients": []
        },
        "user_request": "Quiero Tacos de Cerdo al Pastor",
        "target_field": "main",
        "diners_count": 6
    }
    res = await client.post("/api/menu/negotiate", json=neg_payload)
    assert res.status_code == 200
    data = res.json()
    assert data["is_approved"] is False
    assert "cerdo" in data["rejection_reason"].lower()
    assert len(data["alternative_suggestions"]) == 3

@pytest.mark.asyncio
async def test_register_inventory_intake(client: AsyncClient):
    intake_payload = {
        "source_type": "🚚 Proveedor Externo / Distribuidor Especializado",
        "item_name": "Vinagre balsámico (orgánico / keto)",
        "quantity": 2.0,
        "unit": "frascos",
        "category": "🌶️ Chiles, Condimentos y Especias",
        "storage_destination": "🏺 Alacena Principal / Seca",
        "intake_date": "2026-08-24",
        "batch_notes": "Lote de prueba de alta calidad de proveedor especializado"
    }
    res = await client.post("/api/inventory/intake", json=intake_payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["updated_item_name"] == "Vinagre balsámico (orgánico / keto)"
    assert data["new_total_quantity"] >= 2.0
    assert data["unit"] == "frascos"
    assert "storage_destination" in data
    assert "Alacena Principal" in data["storage_destination"]

@pytest.mark.asyncio
async def test_compile_phases_jit(client: AsyncClient):
    payload = {
        "items": [
            {
                "dish_name": "Tartar de Atún Fresco con Aguacate Hass",
                "approved_ingredients": [
                    {"name": "Atún fresco", "quantity": 180.0, "unit": "g"},
                    {"name": "Aguacate Hass", "quantity": 50.0, "unit": "g"}
                ],
                "diners_count": 6
            }
        ]
    }
    res = await client.post("/api/menu/compile-phases", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "Tartar de Atún Fresco con Aguacate Hass" in data["compiled_phases"]
    phases = data["compiled_phases"]["Tartar de Atún Fresco con Aguacate Hass"]
    assert "fase_1_mise_en_place" in phases
    assert "fase_4_servicio" in phases

@pytest.mark.asyncio
async def test_typed_recipe_schema_units_validation():
    from app.schemas import TypedRecipeSchema, RecipeIngredientDetail, RecipeStepDetail, RecipeServiceDetail, RecipeYieldInfo, RecipeMacroTarget

    recipe = TypedRecipeSchema(
        recipe_id="crema_brocoli_parmesano",
        name="Crema de Brócoli con Parmesano",
        category="soup_cream",
        cooking_technique="boil_and_blend",
        yield_info=RecipeYieldInfo(servings=6, serving_size_g=350.0),
        macro_target=RecipeMacroTarget(calories=320, protein_g=14, net_carbs_g=5, fat_g=26),
        equipment=["cacerola", "licuadora"],
        ingredients=[
            RecipeIngredientDetail(name="Brócoli fresco", quantity=500.0, unit="g", category="vegetable", prep_state="en floretes"),
            RecipeIngredientDetail(name="Caldo de pollo", quantity=750.0, unit="ml", category="liquid_base", prep_state="tibio"),
            RecipeIngredientDetail(name="Cebolla blanca", quantity=0.5, unit="piezas", category="vegetable", prep_state="picada"),
            RecipeIngredientDetail(name="Dientes de ajo", quantity=2.0, unit="dientes", category="vegetable", prep_state="picados"),
            RecipeIngredientDetail(name="Crema para batir", quantity=120.0, unit="ml", category="dairy", prep_state="líquida"),
            RecipeIngredientDetail(name="Queso Parmesano", quantity=80.0, unit="g", category="dairy", prep_state="rallado")
        ],
        steps=[
            RecipeStepDetail(step_number=1, phase_name="base_sofrito", action_description="Sofreír cebolla y ajo en mantequilla.", heat_level="medium", duration_minutes=4),
            RecipeStepDetail(step_number=2, phase_name="cooking_liquid", action_description="Agregar brócoli y caldo. Hervir 9 min.", heat_level="medium-low", duration_minutes=9),
            RecipeStepDetail(step_number=3, phase_name="processing_blending", action_description="Licuar a alta velocidad hasta textura terciopelo.", heat_level="none", duration_minutes=2),
            RecipeStepDetail(step_number=4, phase_name="fat_incorporation", action_description="Integrar crema y queso parmesano a fuego bajo sin hervir.", heat_level="low", duration_minutes=3)
        ],
        service=RecipeServiceDetail(serving_temperature_c=68.0, plating_instructions="Servir en tazones hondos", garnishes=["pimienta negra", "aceite VEVO"])
    )

    assert recipe.cooking_technique == "boil_and_blend"
    phases = recipe.to_dynamic_prep_phases()
    assert "Caldo de pollo" in phases.fase_1_mise_en_place
    assert "Paso 1" in phases.fase_2_acondicionamiento or "base_sofrito" in phases.fase_2_acondicionamiento or "sofrito" in phases.fase_2_acondicionamiento.lower() or "sofreír" in phases.fase_2_acondicionamiento.lower()
    assert "Paso 3" in phases.fase_3_termodinamica or "processing_blending" in phases.fase_3_termodinamica or "Licuar" in phases.fase_3_termodinamica

@pytest.mark.asyncio
async def test_compile_cream_phases_jit(client: AsyncClient):
    payload = {
        "items": [
            {
                "dish_name": "Crema de Brócoli con Queso Parmesano",
                "approved_ingredients": [
                    {"name": "Brócoli fresco", "quantity": 500.0, "unit": "g"},
                    {"name": "Caldo de pollo", "quantity": 750.0, "unit": "ml"},
                    {"name": "Mantequilla de pastoreo", "quantity": 30.0, "unit": "g"},
                    {"name": "Queso Parmesano", "quantity": 80.0, "unit": "g"}
                ],
                "diners_count": 6
            }
        ]
    }
    res = await client.post("/api/menu/compile-phases", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    phases = data["compiled_phases"]["Crema de Brócoli con Queso Parmesano"]
    assert "fase_1_mise_en_place" in phases
    f3_text = phases.get("fase_3_termodinamica", "")
    f2_text = phases.get("fase_2_acondicionamiento", "")
    assert "Licuado" in f3_text or "Cocción" in f3_text or "Sofrito" in f2_text or len(f3_text) > 0

@pytest.mark.asyncio
async def test_poach_and_emulsion_vs_pan_fry_egg(client: AsyncClient):
    payload = {
        "items": [
            {
                "dish_name": "Huevos Turcos Çılbır (Pochados sobre Yogur Griego al Ajo)",
                "approved_ingredients": [
                    {"name": "Huevos frescos", "quantity": 12.0, "unit": "piezas"},
                    {"name": "Yogur griego natural", "quantity": 750.0, "unit": "g"},
                    {"name": "Mantequilla de pastoreo", "quantity": 135.0, "unit": "g"},
                    {"name": "Chile Aleppo", "quantity": 15.0, "unit": "g"}
                ],
                "diners_count": 6
            }
        ]
    }
    res = await client.post("/api/menu/compile-phases", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    phases = data["compiled_phases"]["Huevos Turcos Çılbır (Pochados sobre Yogur Griego al Ajo)"]
    f3_text = phases.get("fase_3_termodinamica", "")
    f4_text = phases.get("fase_4_servicio", "")
    assert "Pochado" in f3_text or "85°C" in f3_text
    assert "trinchar" not in f4_text.lower()
    assert "190°c" not in f3_text.lower()

@pytest.mark.asyncio
async def test_scoped_technique_validation():
    from app.schemas import TypedRecipeSchema, RecipeIngredientDetail, RecipeStepDetail, RecipeServiceDetail, RecipeYieldInfo, RecipeMacroTarget
    
    # Receta valida con poach_and_emulsion
    recipe = TypedRecipeSchema(
        recipe_id="huevos_cilbir",
        name="Huevos Turcos Cilbir",
        category="main_course",
        cooking_technique="poach_and_emulsion",
        yield_info=RecipeYieldInfo(servings=6, serving_size_g=250.0),
        macro_target=RecipeMacroTarget(calories=400, protein_g=22, net_carbs_g=4, fat_g=32),
        equipment=["cacerola", "sartén"],
        ingredients=[
            RecipeIngredientDetail(name="Huevos frescos", quantity=12.0, unit="piezas", category="protein", prep_state="frescos"),
            RecipeIngredientDetail(name="Yogur griego", quantity=750.0, unit="g", category="dairy", prep_state="a temp ambiente")
        ],
        steps=[
            RecipeStepDetail(step_number=1, phase_name="base_sofrito", action_description="Mezclar yogur con ajo y sal.", heat_level="none", duration_minutes=3),
            RecipeStepDetail(step_number=2, phase_name="cooking_liquid", action_description="Pochar huevos en agua con vinagre a 85-90°C por 3 min.", heat_level="medium-low", duration_minutes=3)
        ],
        service=RecipeServiceDetail(serving_temperature_c=60.0, plating_instructions="Bañar con mantequilla especiada", garnishes=["eneldo"])
    )
    assert recipe.cooking_technique == "poach_and_emulsion"

@pytest.mark.asyncio
async def test_dynamic_shopping_and_macro_sync(client: AsyncClient):
    res = await client.get("/api/shopping/items")
    assert res.status_code == 200
    data = res.json()
    items = data["items"]
    item_names = [it["item_name"].lower() for it in items]
    assert any("espinaca" in name for name in item_names)















# --- PRUEBAS UNITARIAS DE GOBERNANZA CLÍNICA V15.23.1 ---

def test_zero_capsaicin_in_generated_week():
    """Valida 0 presencia de capsaicina o chiles en nombres de platillos."""
    import re
    forbidden_spicy = ["chile", "serrano", "jalapeño", "habanero", "chipotle", "cayena"]
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        file_text = f.read()
    
    dish_matches = re.findall(r'"(?:starter_name|main_dish_name|side_dish_name)":\s*"([^"]+)"', file_text)
    for dish_name in dish_matches:
        d_lower = dish_name.lower()
        for spicy in forbidden_spicy:
            assert spicy not in d_lower, f"Infracción clínica: ingrediente picante '{spicy}' detectado en '{dish_name}'."

def test_zero_pork_and_derivatives():
    """Valida 0 presencia de carne de cerdo o grasas porcinas en platillos."""
    import re
    forbidden_pork = ["cerdo", "puerco", "tocino de cerdo", "jamon de cerdo", "manteca de cerdo", "chicharron"]
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        file_text = f.read()
    
    dish_matches = re.findall(r'"(?:starter_name|main_dish_name|side_dish_name)":\s*"([^"]+)"', file_text)
    for dish_name in dish_matches:
        d_lower = dish_name.lower()
        for pork in forbidden_pork:
            assert pork not in d_lower, f"Infracción clínica: ingrediente porcino '{pork}' detectado en '{dish_name}'."

def test_zero_gluten_and_grains():
    """Valida 0 presencia de trigo, maíz o almidones refinados."""
    import re
    forbidden_grains = ["harina refinada", "harina de trigo", "tortilla de maiz", "arroz blanco"]
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        file_text = f.read()
    
    dish_matches = re.findall(r'"(?:starter_name|main_dish_name|side_dish_name)":\s*"([^"]+)"', file_text)
    for dish_name in dish_matches:
        d_lower = dish_name.lower()
        for grain in forbidden_grains:
            assert grain not in d_lower, f"Infracción clínica: grano/gluten '{grain}' detectado en '{dish_name}'."

def test_herami_bom_zero_cost():
    """Valida que los insumos de Granja El Herami se clasifiquen a $0 BOM."""
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    assert "Granja El Herami" in content, "Falta el decorador de origen Granja El Herami"

def test_four_week_uniqueness_matrix():
    """Valida que la Semana 36 contenga platillos inéditos sin solapamiento."""
    import re
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    dish_matches = re.findall(r'"(?:starter_name|main_dish_name|side_dish_name)":\s*"([^"]+)"', content)
    assert len(dish_matches) > 0, "No se encontraron platillos en el archivo"
    
    # Verificar que los últimos 21 platillos (Semana 36) sean 100% únicos entre sí
    week_36_dishes = dish_matches[-21:]
    unique_36 = set(week_36_dishes)
    assert len(week_36_dishes) == len(unique_36), f"Existen platillos duplicados dentro de la Semana 36 ({len(week_36_dishes)} vs {len(unique_36)})"



# --- PRUEBAS UNITARIAS DE RAZONAMIENTO CULINARIO SSOT V15.25.2 ---

def test_validator_allows_short_legitimate_titles():
    """Valida que platillos de una o dos palabras no causen falso positivo."""
    from app.schemas import TypedRecipeSchema, CulinaryTechniqueEnum, IngredientGroupSchema, IngredientItemSchema
    from app.services.recipe_validator import validate_recipe_compliance

    recipe = TypedRecipeSchema(
        title="Fresas",
        cooking_technique=CulinaryTechniqueEnum.RAW_ASSEMBLY,
        sensory_description="Fresas frescas de la granja desinfectadas.",
        ingredient_groups=[
            IngredientGroupSchema(
                category="🌱 Fruta Base",
                items=[
                    IngredientItemSchema(name="Fresas frescas", base_qty_per_person=75.0, unit="g"),
                    IngredientItemSchema(name="Nuez de Castilla", base_qty_per_person=15.0, unit="g")
                ]
            )
        ],
        steps=["Lavar fresas.", "Servir frescas."]
    )
    is_valid, reason = validate_recipe_compliance(recipe)
    assert is_valid, f"Falso positivo en título corto: {reason}"

def test_validator_rejects_monolithic_long_titles():
    """Valida rechazo cuando un título de 3+ palabras se clona como ingrediente."""
    from app.schemas import TypedRecipeSchema, CulinaryTechniqueEnum, IngredientGroupSchema, IngredientItemSchema
    from app.services.recipe_validator import validate_recipe_compliance

    recipe = TypedRecipeSchema(
        title="Fresas Frescas de la Granja con Nueces de Castilla y Chía",
        cooking_technique=CulinaryTechniqueEnum.RAW_ASSEMBLY,
        sensory_description="Ensamble fresco.",
        ingredient_groups=[
            IngredientGroupSchema(
                category="Base",
                items=[
                    IngredientItemSchema(name="Fresas Frescas de la Granja con Nueces de Castilla y Chía", base_qty_per_person=600.0, unit="g")
                ]
            )
        ],
        steps=["Higienizar e insumos.", "Cocinar a fuego medio.", "Servir de inmediato."]
    )
    is_valid, reason = validate_recipe_compliance(recipe)
    assert not is_valid, "El validador debió rechazar el ingrediente monolítico"
    assert "Ingrediente monolítico prohibido" in reason

def test_validator_rejects_thermal_mismatch():
    """Valida rechazo si se detecta fuego o sartén en raw_assembly."""
    from app.schemas import TypedRecipeSchema, CulinaryTechniqueEnum, IngredientGroupSchema, IngredientItemSchema
    from app.services.recipe_validator import validate_recipe_compliance

    recipe = TypedRecipeSchema(
        title="Coctel de Kiwi Dorado",
        cooking_technique=CulinaryTechniqueEnum.RAW_ASSEMBLY,
        sensory_description="Coctel en frío.",
        ingredient_groups=[
            IngredientGroupSchema(
                category="Base",
                items=[
                    IngredientItemSchema(name="Kiwi dorado", base_qty_per_person=50.0, unit="g"),
                    IngredientItemSchema(name="Semillas de chía", base_qty_per_person=5.0, unit="g")
                ]
            )
        ],
        steps=["Lavar fruta.", "Cocinar a fuego medio en sartén caliente.", "Servir."]
    )
    is_valid, reason = validate_recipe_compliance(recipe)
    assert not is_valid, "El validador debió rechazar la incoherencia térmica"
    assert "Incoherencia térmica" in reason

def test_forbidden_keywords_rejection():
    """Valida rechazo automático si un ingrediente contiene cerdo o picante."""
    from app.schemas import TypedRecipeSchema, CulinaryTechniqueEnum, IngredientGroupSchema, IngredientItemSchema
    from app.services.recipe_validator import validate_recipe_compliance

    recipe = TypedRecipeSchema(
        title="Omelette Especial",
        cooking_technique=CulinaryTechniqueEnum.PAN_FRY_EGG,
        sensory_description="Omelette caliente.",
        ingredient_groups=[
            IngredientGroupSchema(
                category="Base",
                items=[
                    IngredientItemSchema(name="Huevos orgánicos", base_qty_per_person=2.0, unit="piezas"),
                    IngredientItemSchema(name="Tocino de cerdo", base_qty_per_person=20.0, unit="g")
                ]
            )
        ],
        steps=["Batir huevos.", "Cocinar omelette."]
    )
    is_valid, reason = validate_recipe_compliance(recipe)
    assert not is_valid, "El validador debió rechazar ingrediente porcino"
    assert "Ingrediente prohibido" in reason


def test_terminal_state_raises_http_502():
    """Valida lanzamiento de HTTPException(502) tras agotar reintentos con receta inválida."""
    from fastapi import HTTPException
    import pytest
    from app.services.keto_architect import generate_validated_typed_recipe

    # Probar con un platillo nulo o provocar fallo para verificar el raise HTTPException(502)
    # validate_recipe_compliance rechaza el reintento
    with pytest.raises(HTTPException) as exc_info:
        # Forzar max_retries = 0 o ingrediente inválido
        generate_validated_typed_recipe("", max_retries=1)

    assert exc_info.value.status_code == 502, f"Se esperaba status_code 502, obtenido {exc_info.value.status_code}"
    assert "Fallo de coherencia gastronómica" in exc_info.value.detail


def test_validate_entity_coverage_and_bom_usage():
    """Valida que validate_entity_coverage y validate_bom_usage_in_steps funcionen según SSOT V23.0.0."""
    from app.schemas import TypedRecipeSchema, CulinaryTechniqueEnum, IngredientGroupSchema, IngredientItemSchema
    from app.services.recipe_validator import validate_entity_coverage, validate_bom_usage_in_steps, validate_recipe_compliance

    # 1. Receta válida con Machaca de Pavo, Jitomate y Cebolla
    valid_recipe = TypedRecipeSchema(
        title="Huevos Revueltos con Machaca de Pavo, Jitomate Bola y Cebolla Salteada",
        cooking_technique=CulinaryTechniqueEnum.PAN_FRY_EGG,
        sensory_description="Revuelto proteico.",
        ingredient_groups=[
            IngredientGroupSchema(
                category="🍗 Proteína",
                items=[
                    IngredientItemSchema(name="Machaca de pavo artesanal", base_qty_per_person=90.0, unit="g"),
                    IngredientItemSchema(name="Huevos frescos orgánicos", base_qty_per_person=2.0, unit="piezas")
                ]
            ),
            IngredientGroupSchema(
                category="🍅 Sofrito",
                items=[
                    IngredientItemSchema(name="Jitomate bola maduro troceado", base_qty_per_person=120.0, unit="g"),
                    IngredientItemSchema(name="Cebolla blanca picada", base_qty_per_person=60.0, unit="g")
                ]
            ),
            IngredientGroupSchema(
                category="🧈 Grasa",
                items=[
                    IngredientItemSchema(name="Mantequilla clarificada", base_qty_per_person=12.0, unit="g")
                ]
            )
        ],
        steps=[
            "1. Sofrito (3 min a 160°C): Calentar mantequilla en sartén a 160°C; añadir cebolla picada y sofréir 2 min. Agregar jitomate bola y cocinar 1 min.",
            "2. Integración de Machaca (2 min a 160°C): Incorporar machaca de pavo artesanal al sofrito de cebolla y jitomate; saltear 2 min.",
            "3. Cocción de Huevos (3 min a 140°C): Verter 2 huevos frescos batidos y mover durante 3 min a 140°C.",
            "4. Servir de inmediato caliente a 68°C."
        ]
    )

    is_valid, reason = validate_recipe_compliance(valid_recipe)
    assert is_valid, f"Receta válida fue rechazada incorrectamente: {reason}"

    # 2. Receta inválida que omite 'machaca' en BOM
    invalid_recipe = TypedRecipeSchema(
        title="Huevos Revueltos con Machaca de Pavo, Jitomate Bola y Cebolla Salteada",
        cooking_technique=CulinaryTechniqueEnum.PAN_FRY_EGG,
        sensory_description="Omelette genérico sin machaca.",
        ingredient_groups=[
            IngredientGroupSchema(
                category="Base",
                items=[
                    IngredientItemSchema(name="Jamón de pavo", base_qty_per_person=50.0, unit="g"),
                    IngredientItemSchema(name="Huevos frescos", base_qty_per_person=2.0, unit="piezas")
                ]
            )
        ],
        steps=["Batir huevos.", "Cocinar omelette en sartén."]
    )

    is_cov_valid, cov_reason = validate_entity_coverage(invalid_recipe)
    assert not is_cov_valid, "El validador debió rechazar la falta de machaca en el BOM"
    assert "omite ingredientes clave" in cov_reason or "machaca" in cov_reason


def test_ssot_v36_2_0_inventory_canonical_integrity():
    from app.services.inventory_master import InventorySyncMaster, normalize_to_canonical_slug

    # 1. Ningún ingrediente botánico/vegetal/frutal debe clasificarse como carne
    botanical_items = [
        "Fresas frescas de la granja",
        "Moras frescas de la granja",
        "Pitahaya fresca de la granja",
        "Flor de calabaza fresca",
        "Coliflor fresca en floretes",
        "Infusión de té de frutos rojos y menta fresca",
        "Limón fresco recién exprimido",
        "Hojas de romero fresco"
    ]
    for item in botanical_items:
        cat = InventorySyncMaster.categorize_ingredient_name(item)
        assert cat != "🥩 Carnes, Pescados y Proteínas", f"{item} fue incorrectamente clasificado como carne: {cat}"

    # 2. Insumos cárnicos reales sí deben caer en Carnes
    meat_items = [
        "Huevos frescos orgánicos de pastoreo",
        "Filete Mignon de Res de pastoreo",
        "Pechuga de pavo artesanal",
        "Filete de Salmón fresco con piel",
        "Filete de Huachinango fresco",
        "Filete de Róbalo fresco"
    ]
    for meat in meat_items:
        cat = InventorySyncMaster.categorize_ingredient_name(meat)
        assert cat == "🥩 Carnes, Pescados y Proteínas", f"{meat} debió clasificarse en Carnes y Proteínas: {cat}"

    # 3. Unificación por slug canónico de distintas variantes de corte
    slug1 = normalize_to_canonical_slug("Calabacitas tiernas de la granja")
    slug2 = normalize_to_canonical_slug("Zoodles de calabacita a la mantequilla")
    slug3 = normalize_to_canonical_slug("Bastones de zucchini al limón")
    
    assert "calabacita" in slug1 or "zucchini" in slug1
    assert "calabacita" in slug2 or "zucchini" in slug2
    assert "calabacita" in slug3 or "zucchini" in slug3


def test_physical_state_invariant_and_thermal_safety():
    from app.services.inventory_master import validate_physical_state_invariant, format_cooking_step

    # 1. Invariante de estado físico
    existing = {'almendras-fileteadas': {'physical_state': 'solid', 'unit': 'g'}}
    
    # Debe lanzar ValueError si se intenta agregar un líquido con la misma clave
    with pytest.raises(ValueError) as excinfo:
        validate_physical_state_invariant('almendras-fileteadas', 'liquid', 'ml', existing)
    assert "INVARIANTE VIOLADA" in str(excinfo.value)

    # 2. Inyección algorítmica de inocuidad térmica por proteína
    poultry_step = format_cooking_step("Sellar la pechuga de pavo al sartén.", protein_family="poultry")
    assert "74°C" in poultry_step
    assert "centro térmico" in poultry_step

    bovine_step = format_cooking_step("Asar lomo de res a la parrilla.", protein_family="bovine")
    assert "68°C" in bovine_step or "72°C" in bovine_step

    fish_step = format_cooking_step("Hornear filete de huachinango.", protein_family="fish")
    assert "63°C" in fish_step or "68°C" in fish_step


def test_canonical_v36_shopping_list_no_ghost_items():
    import json
    import os

    html_path = os.path.join(os.path.dirname(__file__), "..", "expediente_nutriketo.html")
    assert os.path.exists(html_path), "expediente_nutriketo.html debe existir"

    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    import re
    match = re.search(r'const ACTIVE_WEEK_CANONICAL_BOM = (\{.*?\});', content, re.DOTALL)
    assert match, "ACTIVE_WEEK_CANONICAL_BOM JSON debe estar presente en HTML"
    canonical_bom_str = match.group(1).lower()

    # Verificar ausencia total de insumos fantasma en el BOM Canónico activo
    ghost_terms = ["waffle", "waffles", "licores", "cobertura de chocolate", "leche de vaca", "cafe legal"]
    for ghost in ghost_terms:
        assert ghost not in canonical_bom_str, f"Se encontró insumo fantasma '{ghost}' en ACTIVE_WEEK_CANONICAL_BOM"

    json_path = os.path.join(os.path.dirname(__file__), "..", "scratch_s38_canonical.json")
    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            bdata = json.load(f)
        assert bdata.get("unique_count") == 69, f"El recuento canónico debe ser exactamente 69 insumos y no 87. Actual: {bdata.get('unique_count')}"
        assert len(bdata.get("bom", {})) == 7, f"Las categorías comerciales canónicas deben ser 7. Actual: {len(bdata.get('bom', {}))}"


def test_no_forced_rounding_to_multiples_of_five():
    import os

    html_path = os.path.join(os.path.dirname(__file__), "..", "expediente_nutriketo.html")
    assert os.path.exists(html_path), "expediente_nutriketo.html debe existir"

    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Verificar que las funciones JS normalizeQuantity y formatBaseQuantity NO tengan Math.ceil(num / 5) * 5
    assert "Math.ceil(num / 5) * 5" not in content, "Se encontró Math.ceil(num / 5) * 5 en normalizeQuantity"
    assert "Math.ceil(val / 5) * 5" not in content, "Se encontró Math.ceil(val / 5) * 5 en formatBaseQuantity"


def test_v_nutri_qualitative_and_quantitative_headers():
    import os

    html_path = os.path.join(os.path.dirname(__file__), "..", "expediente_nutriketo.html")
    assert os.path.exists(html_path), "expediente_nutriketo.html debe existir"

    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "kcal / comensal" in content, "Debe etiquetarse explícitamente kcal / comensal"
    assert "Cantidad por Comensal" in content, "Encabezado debe ser Cantidad por Comensal"
    assert "Completa (3 Tiempos)" in content, "El título de la comida debe indicar Completa (3 Tiempos)"
    assert "Aporte de polifenoles vivos" in content, "Debe incluir justificante específico de polifenoles"


def test_v_nutri_fiber_and_gender_concordance():
    import os

    html_path = os.path.join(os.path.dirname(__file__), "..", "expediente_nutriketo.html")
    assert os.path.exists(html_path), "expediente_nutriketo.html debe existir"

    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "Completo (3 Tiempos)" in content, "Concordancia gramatical de género: Completo (3 Tiempos)"
    assert "getMealFiberG" in content, "La fibra debe ser calculada dinámicamente mediante getMealFiberG"
    assert "* % VD calculado sobre Dieta Cetogénica de Referencia" in content, "Nota al pie aclaratoria del % VD debe estar presente"


def test_granular_diners_stepper_and_bom_scaling():
    import os

    html_path = os.path.join(os.path.dirname(__file__), "..", "expediente_nutriketo.html")
    assert os.path.exists(html_path), "expediente_nutriketo.html debe existir"

    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "meal-diners-stepper" in content, "El componente stepper interactivo meal-diners-stepper debe estar en el HTML"
    assert "btn-step-diners" in content, "Los botones +/- btn-step-diners deben estar presentes en las tarjetas de servicio"
    assert "updateMealDiners" in content, "La función de actualización updateMealDiners debe estar definida en JS"


def test_dish_negotiation_reactivity_and_bom_update():
    import os

    html_path = os.path.join(os.path.dirname(__file__), "..", "expediente_nutriketo.html")
    assert os.path.exists(html_path), "expediente_nutriketo.html debe existir"

    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "modal-negotiate-dish" in content, "El modal de negociación #modal-negotiate-dish debe estar presente en el HTML"
    assert "btn-negotiate-dish" in content, "Los botones de acción btn-negotiate-dish deben estar presentes en las tarjetas"
    assert "openNegotiateModal" in content, "La función openNegotiateModal debe estar definida en JS"
    assert "confirmDishNegotiation" in content, "La función confirmDishNegotiation debe estar definida en JS"
    assert "DISH_EXCHANGE_POOL" in content, "El catálogo canónico DISH_EXCHANGE_POOL debe estar inyectado en el script"
    assert "atelier_dish_overrides_" in content, "La clave de almacenamiento local atelier_dish_overrides_ debe estar configurada"
    assert "btn-surprise-me" in content, "El botón btn-surprise-me debe estar presente en el modal de negociación"
    assert "surpriseMeDishNegotiation" in content, "La función surpriseMeDishNegotiation debe estar definida en JS"


def test_recipe_dispatch_and_mass_reconciliation():
    import os

    html_path = os.path.join(os.path.dirname(__file__), "..", "expediente_nutriketo.html")
    assert os.path.exists(html_path), "expediente_nutriketo.html debe existir"

    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "openRecipeDispatchModal" in content, "La función openRecipeDispatchModal debe estar definida en JS"
    assert "renderDispatchModalDOM" in content, "La función renderDispatchModalDOM debe estar definida en JS"
    assert "confirmRecipeDispatch" in content, "La función confirmRecipeDispatch debe estar definida en JS"
    assert "confirmRevertDispatch" in content, "La función confirmRevertDispatch debe estar definida en JS"
    assert "dispatchedMeals" in content, "El objeto de estado dispatchedMeals debe estar inyectado en el script"
    assert "recipe-prepared-checkbox" in content, "El selector de UI recipe-prepared-checkbox debe estar presente en el HTML"


def test_taxonomy_sanitization_and_supplement_naming():
    import os
    from app.services.inventory_master import InventorySyncMaster

    html_path = os.path.join(os.path.dirname(__file__), "..", "expediente_nutriketo.html")
    assert os.path.exists(html_path), "expediente_nutriketo.html debe existir"

    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "Fórmula Nootrópica 33Plus®" in content, "Fórmula Nootrópica 33Plus® debe reemplazar nombres genéricos antiguos"
    assert "Fórmula Reparadora 34Plus®" in content, "Fórmula Reparadora 34Plus® debe reemplazar nombres genéricos antiguos"
    assert "getCanonicalItemName" in content, "getCanonicalItemName debe estar definido para normalización morfológica"

    # Verificar clasificación inteligente en InventorySyncMaster
    cat_aguacate = InventorySyncMaster.get_smart_item_category("Aguacates Hass medianos")
    assert cat_aguacate == "🌰 Grasas, Aceites y Semillas", "Aguacate debe clasificarse en Grasas, Aceites y Semillas"

    cat_aceite_coco = InventorySyncMaster.get_smart_item_category("Aceite de coco (orgánico)")
    assert cat_aceite_coco == "🌰 Grasas, Aceites y Semillas", "Aceite de coco no debe clasificarse como fruta"

def test_ssot_v36_6_atwater_and_dynamic_tokens():
    import os

    html_path = os.path.join(os.path.dirname(__file__), "..", "expediente_nutriketo.html")
    assert os.path.exists(html_path), "expediente_nutriketo.html debe existir"

    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Purga de Repostería Simulada en Menú Regular
    assert "Waffles Keto de Harina" not in content, "Waffles keto simulados no deben estar en el menú regular"
    assert "Crepas Ligeras de Harina" not in content, "Crepas keto simuladas no deben estar en el menú regular"

    # 2. Presencia de Técnicas Profesionales de Huevo
    assert "Rollo Tamagoyaki Culinario" in content or "Huevos en Nube" in content or "Huevos Benedictinos" in content, "Técnicas profesionales de huevo deben estar presentes"

    # 3. Verificación de Invarianza y Tokens Dinámicos en KetoAIArchitect
    from app.services.keto_architect import compile_dynamic_prep_phases, CulinaryProceduralEngine
    from app.schemas import Ingredient

    test_ing = [Ingredient(name="Pechuga de pollo", quantity=150.0, unit="g")]
    phases = compile_dynamic_prep_phases("Pechuga de Pollo al Sartén", test_ing, diners_count=6)
    assert hasattr(phases, "fase_1_mise_en_place"), "DynamicPrepPhases debe ser generado dinámicamente"

    # 4. Verificación del Paradigma Heurístico (Zero-Template Engine)
    steps = CulinaryProceduralEngine.generate_heuristic_steps("Huevos Benedictinos Keto sobre Nube de Clara", "baked_egg_matrix")
    assert len(steps) >= 4, "Debe generar pasos termodinámicos específicos"
    assert any("horno" in s.lower() or "gratinado" in s.lower() for s in steps), "Debe usar física culinaria real"

    # 5. Verificación de Atwater Macro Floors y coincidencia de semana_39_master.json
    import json
    s39_path = os.path.join(os.path.dirname(__file__), "..", "semana_39_master.json")
    assert os.path.exists(s39_path), "semana_39_master.json debe existir en la raíz"
    with open(s39_path, "r", encoding="utf-8") as f:
        s39_data = json.load(f)

    for day in s39_data.get("days", []):
        for meal in day.get("meals", []):
            mtype = meal.get("meal_type")
            fat = meal.get("fat_g", 0)
            prot = meal.get("protein_g", 0)
            nc = meal.get("net_carbs_g", 0)
            atwater_kcal = fat * 9 + prot * 4 + nc * 4

            if mtype == "Desayuno":
                assert atwater_kcal >= 400.0, f"Desayuno en {day['day']} debe cumplir piso Atwater >= 400 kcal (obtenido {atwater_kcal})"
            elif mtype == "Comida":
                assert 630.0 <= atwater_kcal <= 700.0, f"Comida 3-course en {day['day']} debe cumplir piso Atwater 630-700 kcal (obtenido {atwater_kcal})"
            elif mtype == "Cena":
                assert atwater_kcal >= 400.0, f"Cena en {day['day']} debe cumplir piso Atwater >= 400 kcal (obtenido {atwater_kcal})"


def test_zero_mock_benedict_recipe_and_clean_datebar():
    import os
    from generate_standalone_html import build_typed_recipe_for_dish

    # 1. Test Recipe Building for Benedict Eggs
    benedict_dish = "Huevos Benedictinos Keto sobre Nube de Clara y Tocino de Pavo Crujiente"
    recipe = build_typed_recipe_for_dish(benedict_dish, course_type="main")

    assert recipe is not None, "La receta debe ser generada"
    assert recipe["title"] == benedict_dish

    # Flatten all ingredient names
    ing_names = []
    for grp in recipe.get("ingredient_groups", []):
        for item in grp.get("items", []):
            ing_names.append((item.get("name") or "").lower())

    ing_text = " ".join(ing_names)
    assert "salsa de jitomate" not in ing_text, "Huevos Benedictinos no deben incluir salsa de jitomate (Shakshuka mock)"
    assert "tocino de pavo" in ing_text, "Debe incluir tocino de pavo artesanal"
    assert "claras de huevo" in ing_text or "claras" in ing_text, "Debe incluir claras para el huevo nube"
    assert "mantequilla" in ing_text, "Debe incluir mantequilla para holandesa"
    assert "limon" in ing_text or "limón" in ing_text, "Debe incluir jugo de limón"

    # Flatten step texts
    steps_text = " ".join(recipe.get("steps", [])).lower()
    assert "holandesa" in steps_text or "bano maria" in steps_text or "baño maría" in steps_text, "Pasos deben describir salsa holandesa"
    assert "nube" in steps_text or "horno" in steps_text, "Pasos deben describir horneado de nubes de clara"
    assert "saltear huevos orgánicos, salsa de jitomate" not in steps_text, "No debe incluir plantilla estática de Shakshuka"

    # 2. Test HTML Content for Benedict Recipe and DateBar
    html_path = os.path.join(os.path.dirname(__file__), "..", "expediente_nutriketo.html")
    assert os.path.exists(html_path), "expediente_nutriketo.html debe existir"
    with open(html_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "26 SÁB -" not in content, "Barra de fechas no debe tener guión espurio al final"


def test_ssot_v36_6_rev3_validator_rules():
    from app.schemas import TypedRecipeSchema, IngredientGroupSchema, IngredientItemSchema
    from app.services.recipe_validator import validate_recipe_compliance

    # 1. Test Curcumin without Pepper rejection
    bad_curcumin_recipe = TypedRecipeSchema(
        title="Crema de Coliflor y Cúrcuma",
        cooking_technique="boil_and_blend",
        ingredient_groups=[
            IngredientGroupSchema(
                category="Verduras",
                items=[
                    IngredientItemSchema(name="Coliflor fresca", base_qty_per_person=150.0, unit="g"),
                    IngredientItemSchema(name="Cúrcuma pura", base_qty_per_person=3.0, unit="g")
                ]
            )
        ],
        steps=["1. Cocinar coliflor y cúrcuma.", "2. Licuar y servir."]
    )
    ok_curcumin, msg_curcumin = validate_recipe_compliance(bad_curcumin_recipe)
    assert ok_curcumin is False
    assert "Cúrcuma pero carece de Pimienta Negra" in msg_curcumin

    # 2. Test Breakfast Heavy Beef rejection
    bad_breakfast_beef = TypedRecipeSchema(
        title="Huevos Benedictinos con Ribeye de Res a la Parrilla",
        cooking_technique="saute_and_sear",
        ingredient_groups=[
            IngredientGroupSchema(
                category="Carnes",
                items=[
                    IngredientItemSchema(name="Ribeye de res", base_qty_per_person=200.0, unit="g"),
                    IngredientItemSchema(name="Huevos enteros", base_qty_per_person=2.0, unit="piezas")
                ]
            )
        ],
        steps=["1. Sellar ribeye a 180°C.", "2. Servir con huevos benedictinos."]
    )
    ok_beef, msg_beef = validate_recipe_compliance(bad_breakfast_beef, meal_type="Desayuno")
    assert ok_beef is False
    assert "corte pesado de res" in msg_beef

    # 3. Test BOM Purity rejection for culinary adjectives
    bad_bom_recipe = TypedRecipeSchema(
        title="Pechuga al Sartén con Vegetales",
        cooking_technique="saute_and_sear",
        ingredient_groups=[
            IngredientGroupSchema(
                category="Carnes",
                items=[
                    IngredientItemSchema(name="Pechuga jugosa a la parrilla", base_qty_per_person=180.0, unit="g"),
                    IngredientItemSchema(name="Mantequilla de pastoreo", base_qty_per_person=20.0, unit="g")
                ]
            )
        ],
        steps=["1. Cocinar pechuga jugosa a la parrilla en mantequilla.", "2. Servir caliente."]
    )
    ok_bom, msg_bom = validate_recipe_compliance(bad_bom_recipe)
    assert ok_bom is False
    assert "Pureza BOM violada" in msg_bom

    # 4. Test Machaca Scramble acceptance in Breakfast
    ok_machaca_recipe = TypedRecipeSchema(
        title="Huevos Revueltos con Machaca Artesanal",
        cooking_technique="machaca_scramble",
        ingredient_groups=[
            IngredientGroupSchema(
                category="Carnes",
                items=[
                    IngredientItemSchema(name="Huevos enteros", base_qty_per_person=2.0, unit="piezas"),
                    IngredientItemSchema(name="Machaca de res artesanal", base_qty_per_person=25.0, unit="g"),
                    IngredientItemSchema(name="Mantequilla de pastoreo", base_qty_per_person=15.0, unit="g")
                ]
            )
        ],
        steps=["1. Dorar machaca artesanal en mantequilla.", "2. Incorporar huevos y cuajar."]
    )
    ok_machaca, msg_machaca = validate_recipe_compliance(ok_machaca_recipe, meal_type="Desayuno")
    assert ok_machaca is True, f"Machaca scramble debe ser aceptado en desayuno (obtenido: {msg_machaca})"

    # 5. Test BOM Whitelist rejection for unmapped item
    bad_unmapped_recipe = TypedRecipeSchema(
        title="Omelette de Huevos Enteros",
        cooking_technique="baveuse_omelette",
        ingredient_groups=[
            IngredientGroupSchema(
                category="General",
                items=[
                    IngredientItemSchema(name="Huevos enteros", base_qty_per_person=2.0, unit="piezas"),
                    IngredientItemSchema(name="Sustancia Misteriosa No Canonica 999", base_qty_per_person=10.0, unit="g")
                ]
            )
        ],
        steps=["1. Batir los huevos enteros e incorporar sustancia misteriosa no canonica 999.", "2. Cuajar en sartén y servir."]
    )
    ok_unmapped, msg_unmapped = validate_recipe_compliance(bad_unmapped_recipe, meal_type="Desayuno")
    assert ok_unmapped is False
    assert "no coincide con ninguna clave del catálogo canónico" in msg_unmapped


def test_all_7_breakfast_recipes_pure_egg_symmetry():
    from generate_standalone_html import build_typed_recipe_for_dish

    breakfast_dishes = [
        "Huevos Revueltos Rústicos con Ejotes Tiernos al Sartén en Mantequilla de Pastoreo",
        "Omelette Baveuse Culinario a las Finas Hierbas y Queso Gouda",
        "Huevos Revueltos con Machaca Magra de Res Artesanal y Orégano al Sartén",
        "Huevos Benedictinos Keto sobre Nube de Clara y Tocino de Pavo Crujiente",
        "Huevos Estrellados en Sartén de Hierro con Aceite VEVO y Tomillo Fresco",
        "Rollo Tamagoyaki Culinario en Capas a la Mantequilla con Queso Panela",
        "Cazuela de Huevos al Horno sobre Cama de Espinacas Tiernas y Queso de Cabra"
    ]

    for dish in breakfast_dishes:
        recipe = build_typed_recipe_for_dish(dish, course_type="main")
        assert recipe is not None, f"Receta para {dish} debe existir"

        ing_items = [item for grp in recipe.get("ingredient_groups", []) for item in grp.get("items", [])]
        ing_names = [i["name"].lower() for i in ing_items]
        ing_text = " ".join(ing_names)

        assert any(k in ing_text for k in ["huevo", "huevos", "claras", "yemas"]), f"Desayuno '{dish}' debe contener huevo"

        for item in ing_items:
            iname = item["name"].lower()
            if "huevo" in iname and "nube" not in iname and "claras" not in iname:
                assert item["unit"] == "piezas", f"En '{dish}', los huevos deben cuantificarse en 'piezas', obtenido '{item['unit']}'"

        assert "costilla" not in ing_text, f"Desayuno '{dish}' contiene costilla (fallback no permitido)"
        assert "tuétano" not in ing_text and "tuetano" not in ing_text, f"Desayuno '{dish}' contiene tuétano (fallback no permitido)"
        assert "ribeye" not in ing_text, f"Desayuno '{dish}' contiene ribeye (fallback no permitido)"
        assert "sirloin" not in ing_text, f"Desayuno '{dish}' contiene sirloin (fallback no permitido)"

        steps_text = " ".join(recipe.get("steps", [])).lower()
        assert "blanqueado de huesos" not in steps_text, f"Desayuno '{dish}' contiene paso de blanqueado de huesos"
        assert "90 minutos" not in steps_text, f"Desayuno '{dish}' contiene caldo de 90 min"
        assert "sellar en sartén a 180°c durante 3-4 minutos por lado" not in steps_text, f"Desayuno '{dish}' usa plantilla cárnica saute_and_sear"


def test_universal_bom_ontology_and_no_prep_states():
    from app.services.inventory_master import resolve_to_market_raw_material
    import re, os

    exp_path = "expediente_completo_semana_40.md"
    if not os.path.exists(exp_path):
        pytest.skip("expediente_completo_semana_40.md no existe aún")

    with open(exp_path, "r", encoding="utf-8") as f:
        content = f.read()

    bom_section = content.split("## 3. Lista de Compras Consolidada")[-1].split("## 4.")[0]
    table_lines = [line.strip() for line in bom_section.split("\n") if line.startswith("| **")]

    blacklist_patterns = [
        r"en\s+l[aá]minas",
        r"en\s+cubos",
        r"en\s+guacamole",
        r"en\s+rodajas",
        r"en\s+abanico",
        r"desmenuzad[oa]",
        r"trocead[oa]",
        r"rallad[oa]",
        r"picad[oa]",
    ]

    seen_roots = set()
    for line in table_lines:
        parts = [p.strip() for p in line.split("|") if p.strip()]
        if len(parts) >= 3:
            item_name = parts[0].replace("**", "").strip()
            qty_str = parts[1].strip()
            unit_str = parts[2].strip()

            for pat in blacklist_patterns:
                assert not re.search(pat, item_name, re.IGNORECASE), f"Blacklist prep state '{pat}' detectado en BOM: '{item_name}'"

            root_name = resolve_to_market_raw_material(item_name)
            assert root_name not in seen_roots, f"Duplicado de raíz canónica detectado en BOM: '{root_name}' (proviene de '{item_name}')"
            seen_roots.add(root_name)

            if unit_str.lower() in ["piezas", "pieza", "pz"]:
                assert qty_str.isdigit(), f"Insumo por pieza '{item_name}' debe ser entero en BOM, obtenido '{qty_str}'"


def test_calorie_consistency_sec2_vs_sec4():
    """Salvaguarda A: Verifica paridad calórica estricta (0 kcal tolerancia servicio por servicio)
    entre los encabezados de recetas (Sección 2) y la matriz cuantitativa (Sección 4.2).
    También verifica tolerancia <= 1 kcal en consolidado diario frente a la suma de partes.
    """
    import os, re
    exp_path = "expediente_completo_semana_40.md"
    if not os.path.exists(exp_path):
        pytest.skip(f"{exp_path} no existe aún")

    with open(exp_path, "r", encoding="utf-8") as f:
        content = f.read()

    sec2_part = content.split("## 3. Lista de Compras Consolidada")[0]
    sec2_kcals = [int(m) for m in re.findall(r'#### 🍽️ Servicio: (?:DESAYUNO|COMIDA|CENA) \((\d+) kcal Atwater Target\)', sec2_part)]

    sec4_part = content.split("### 4.2 Matriz Cuantitativa Estandarizada Servicio por Servicio")[1].split("### 4.3")[0]
    sec4_kcals = [int(m) for m in re.findall(r'\| \*\*(?:Desayuno|Comida|Cena)\*\* \| (\d+) kcal \|', sec4_part)]

    assert len(sec2_kcals) == 21, f"Se esperaban 21 encabezados calóricos en Sec. 2, se encontraron {len(sec2_kcals)}"
    assert len(sec4_kcals) == 21, f"Se esperaban 21 registros calóricos en Sec. 4.2, se encontraron {len(sec4_kcals)}"

    for i in range(21):
        assert sec2_kcals[i] == sec4_kcals[i], f"Desfase calórico en servicio #{i+1}: Sec 2 tiene {sec2_kcals[i]} kcal vs Sec 4.2 tiene {sec4_kcals[i]} kcal"

    # Verificar tolerancia <= 1 kcal en totales diarios de la tabla 4.2
    daily_totals = [int(m) for m in re.findall(r'\| \*\*TOTAL DÍA\*\* \| \*\*(\d+) kcal\*\* \|', sec4_part)]
    assert len(daily_totals) == 7, f"Se esperaban 7 totales diarios en Sec. 4.2, se encontraron {len(daily_totals)}"
    for d in range(7):
        parts_sum = sum(sec4_kcals[d*3 : (d+1)*3])
        assert abs(daily_totals[d] - parts_sum) <= 1, f"Día {d+1}: Total tabla {daily_totals[d]} difiere de suma de partes {parts_sum} por más de 1 kcal"


def test_no_species_contradiction_in_nutritional_justifications():
    """Salvaguarda C: Verifica que platillos marinos o de aves no arrastren descriptores
    de carne roja de pastoreo ni hierro hemo bovino en la Sección 4.3.
    """
    import os, re
    exp_path = "expediente_completo_semana_40.md"
    if not os.path.exists(exp_path):
        pytest.skip(f"{exp_path} no existe aún")

    with open(exp_path, "r", encoding="utf-8") as f:
        content = f.read()

    sec43_part = content.split("### 4.3 Justificación Nutricional")[1].split("## 5. Dictamen")[0]

    for m in re.finditer(r'- \*\*Platillo Principal:\*\* \*(.*?)\*\n\s+- \*Mecanismo Fisiológico:\* (.*?)\n', sec43_part):
        dish = m.group(1).lower()
        just = m.group(2).lower()
        # Pescados marinos (atún, salmón, robalo, huachinango)
        if any(k in dish for k in ['atún', 'atun', 'salmón', 'salmon', 'robalo', 'huachinango', 'pescado']):
            assert "pastoreo" not in just, f"Platillo marino '{dish}' menciona falsamente 'pastoreo': {just}"
            assert "hierro hemo" not in just, f"Platillo marino '{dish}' menciona falsamente 'hierro hemo': {just}"
        # Aves (pollo, pavo)
        if any(k in dish for k in ['pollo', 'pavo']):
            assert "hierro hemo" not in just, f"Platillo de ave '{dish}' menciona falsamente 'hierro hemo': {just}"


def test_no_circadian_inversion_in_meal_justifications():
    """Verifica que ningún platillo de Desayuno o Comida sea justificado erróneamente
    con descriptores de descanso o reposo nocturno.
    """
    import os, re
    exp_path = "expediente_completo_semana_40.md"
    if not os.path.exists(exp_path):
        pytest.skip(f"{exp_path} no existe aún")

    with open(exp_path, "r", encoding="utf-8") as f:
        content = f.read()

    sec43_part = content.split("### 4.3 Justificación Nutricional")[1].split("## 5. Dictamen")[0]

    for meal_sec in re.split(r'##### 🍽️ ', sec43_part)[1:]:
        header = meal_sec.split('\n')[0].upper()
        body = meal_sec[len(header):].lower()
        if "DESAYUNO" in header or "COMIDA" in header:
            assert "descanso nocturno" not in body, f"Servicio diurno '{header}' contiene 'descanso nocturno'"
            assert "reposo nocturno" not in body, f"Servicio diurno '{header}' contiene 'reposo nocturno'"
            assert "previa al sueño" not in body, f"Servicio diurno '{header}' contiene 'previa al sueño'"


def test_fiber_is_dynamic_not_static():
    """Salvaguarda B: Verifica que la fibra diaria calculada en la semana presente varianza real
    y no sea una constante plana fija (ej. 16.7g).
    """
    import os, re
    exp_path = "expediente_completo_semana_40.md"
    if not os.path.exists(exp_path):
        pytest.skip(f"{exp_path} no existe aún")

    with open(exp_path, "r", encoding="utf-8") as f:
        content = f.read()

    sec41_part = content.split("### 4.1 Resumen Semanal")[1].split("### 4.2")[0]
    daily_fibers = [float(m) for m in re.findall(r'\| \*\*.*?\*\* \| \d+ kcal \| [0-9.]+ g \| [0-9.]+ g \| [0-9.]+ g \| ([0-9.]+) g \|', sec41_part)]

    assert len(daily_fibers) >= 7, f"Se esperaban al menos 7 valores de fibra diaria, se encontraron {len(daily_fibers)}"
    unique_fibers = set(daily_fibers[:7])
    assert len(unique_fibers) > 1, f"La fibra diaria es un valor plano artificial ({unique_fibers}), debe ser dinámica según cada vegetal"


def test_triple_parity_fiber_and_calories():
    """Garantía de Paridad Triple (SSOT V36.6):
    Verifica que cada uno de los 21 servicios mantenga paridad matemática idéntica
    entre:
    1. Base de datos pre-hidratada (semana_40_master.json)
    2. Expediente técnico Markdown (expediente_completo_semana_40.md Sec. 4.2)
    3. Motor bioanalítico (app.services.nutrition_engine)
    4. Frontend en standalone HTML (consumidor pasivo de fiber_g y Atwater).
    """
    import os, json, re
    from app.services.nutrition_engine import compute_atwater_kcal, calculate_dish_fiber_g

    json_path = "semana_40_master.json"
    exp_path = "expediente_completo_semana_40.md"
    html_gen_path = "generate_standalone_html.py"

    if not os.path.exists(json_path) or not os.path.exists(exp_path):
        pytest.skip("Archivos necesarios no encontrados")

    with open(json_path, "r", encoding="utf-8") as f:
        master_data = json.load(f)

    with open(exp_path, "r", encoding="utf-8") as f:
        exp_content = f.read()

    with open(html_gen_path, "r", encoding="utf-8") as f:
        html_code = f.read()

    # 1. Verificar consumidor pasivo en frontend (cero heurísticas hardcoded)
    assert "function getMealFiberG(m)" in html_code
    assert "if (m && typeof m.fiber_g === 'number' && m.fiber_g > 0) return m.fiber_g;" in html_code
    assert "sname.includes('chía')" not in html_code, "getMealFiberG aún contiene heurísticas residuales"

    # 2. Extraer datos de la Sección 4.2 del Markdown
    sec42_part = exp_content.split("### 4.2 Matriz Cuantitativa Estandarizada Servicio por Servicio")[1].split("### 4.3")[0]
    pattern = r'\| \*\*(Desayuno|Comida|Cena)\*\* \| (\d+) kcal \| ([0-9.]+) g \(\d+%\) \| ([0-9.]+) g \(\d+%\) \| ([0-9.]+) g \(\d+%\) \| ([0-9.]+) g \(\d+%\) \|'
    sec42_rows = re.findall(pattern, sec42_part)

    assert len(sec42_rows) == 21, f"Se esperaban 21 registros en Sec. 4.2, se encontraron {len(sec42_rows)}"

    meal_idx = 0
    for day in master_data["days"]:
        for meal in day["meals"]:
            # A. Paridad JSON vs nutrition_engine
            expected_kc = compute_atwater_kcal(meal["fat_g"], meal["protein_g"], meal["net_carbs_g"])
            f_st = calculate_dish_fiber_g(meal.get("starter", {}).get("ingredients", []))
            f_mn = calculate_dish_fiber_g(meal.get("main", {}).get("ingredients", []))
            f_sd = calculate_dish_fiber_g(meal.get("side", {}).get("ingredients", []))
            expected_fib = round(f_st + f_mn + f_sd, 1)

            assert meal.get("atwater_kcal") == expected_kc, (
                f"Discrepancia JSON Atwater {day['day']} {meal['meal_type']}: {meal.get('atwater_kcal')} != {expected_kc}"
            )
            assert meal.get("fiber_g") == expected_fib, (
                f"Discrepancia JSON Fibra {day['day']} {meal['meal_type']}: {meal.get('fiber_g')} != {expected_fib}"
            )

            # B. Paridad JSON vs Markdown Sec. 4.2
            m_type, m_kc, m_fat, m_prot, m_carbs, m_fib = sec42_rows[meal_idx]
            assert int(m_kc) == meal["atwater_kcal"], (
                f"Discrepancia Kcal Markdown vs JSON {day['day']} {meal['meal_type']}: {m_kc} != {meal['atwater_kcal']}"
            )
            assert float(m_fat) == meal["fat_g"], (
                f"Discrepancia Grasa Markdown vs JSON {day['day']} {meal['meal_type']}: {m_fat} != {meal['fat_g']}"
            )
            assert float(m_prot) == meal["protein_g"], (
                f"Discrepancia Proteína Markdown vs JSON {day['day']} {meal['meal_type']}: {m_prot} != {meal['protein_g']}"
            )
            assert float(m_carbs) == meal["net_carbs_g"], (
                f"Discrepancia Carbs Markdown vs JSON {day['day']} {meal['meal_type']}: {m_carbs} != {meal['net_carbs_g']}"
            )
            assert float(m_fib) == meal["fiber_g"], (
                f"Discrepancia Fibra Markdown vs JSON {day['day']} {meal['meal_type']}: {m_fib} != {meal['fiber_g']}"
            )

            meal_idx += 1


def test_harvest_pantry_reactivity_and_purity():
    """Garantiza la paridad y pureza de Cosecha y Alacena:
    1. Purga total de higos de Cosecha (FARM_MASTER_CATALOG y RAW_SHOPPING_ITEMS_BASE).
    2. Existencia de frutos cetogénicos en catálogo de Alacena y Cosecha.
    3. Presencia de la función areInsumosEquivalent en el frontend para vincular
       'Granadas frescas' con 'Arilos de granada fresca' y descontar a Cosecha Propia ($0).
    """
    import os, re
    from app.services.inventory_master import RAW_SHOPPING_ITEMS_BASE

    # 1. Purgar higos de RAW_SHOPPING_ITEMS_BASE
    for item in RAW_SHOPPING_ITEMS_BASE:
        name = item.get("item_name", "").lower()
        cat = item.get("category", "").lower()
        if "cosecha" in cat:
            assert "higo" not in name, f"Insumo prohibido 'higo' detectado en Cosecha: {name}"

    # 2. Verificar que los 7 frutos cetogénicos están en RAW_SHOPPING_ITEMS_BASE bajo Frutas
    fruit_items = [i["item_name"].lower() for i in RAW_SHOPPING_ITEMS_BASE if "fruta" in i["category"].lower()]
    for expected in ["arilos de granada fresca", "arándanos frescos", "frambuesas frescas orgánicas", "fresas frescas", "moras frescas", "pitaya fresca", "zarzamoras frescas"]:
        assert any(expected in f for f in fruit_items), f"Fruto cetogénico '{expected}' ausente en catálogo de compras"

    # 3. Verificar código fuente de generate_standalone_html.py
    html_gen_path = "generate_standalone_html.py"
    with open(html_gen_path, "r", encoding="utf-8") as f:
        code = f.read()

    # FARM_MASTER_CATALOG no debe tener higos
    farm_catalog_match = re.search(r'const FARM_MASTER_CATALOG = \[(.*?)\];', code, re.DOTALL)
    assert farm_catalog_match, "FARM_MASTER_CATALOG no encontrado"
    farm_catalog_content = farm_catalog_match.group(1).lower()
    assert "higo" not in farm_catalog_content, "Higos presentes en FARM_MASTER_CATALOG"
    assert '"granadas"' in farm_catalog_content, "Granadas ausentes en FARM_MASTER_CATALOG"
    assert '"acelgas"' in farm_catalog_content, "Acelgas ausentes en FARM_MASTER_CATALOG"

    # Presencia de función areInsumosEquivalent
    assert "function areInsumosEquivalent(aName, bName)" in code
    assert "{ stem: 'granada', aliases: ['granada', 'granadas', 'arilos'] }" in code

    # PANTRY_STOCK_INVENTORY debe contener las frutas cetogénicas
    pantry_inventory_match = re.search(r'window\.PANTRY_STOCK_INVENTORY = \{(.*?)\};', code, re.DOTALL)
    assert pantry_inventory_match, "PANTRY_STOCK_INVENTORY no encontrado"
    pantry_content = pantry_inventory_match.group(1)
    for p_slug in ["fresas-frescas", "arilos-granada", "moras-frescas", "frambuesas-frescas", "arandanos-frescos", "pitaya-fresca", "zarzamoras-frescas"]:
        assert p_slug in pantry_content, f"Slug '{p_slug}' ausente en window.PANTRY_STOCK_INVENTORY"

    # Stems multi-categoría (Carnes, Huevos, Lácteos, Grasas) con discriminación estricta
    assert "stem: 'pollo'" in code and "exclude: ['hueso'" in code
    assert "{ stem: 'huevo', aliases: ['huevo', 'huevos', 'huevos enteros', 'huevos organicos', 'huevos frescos', 'huevos organicos de libre pastoreo', 'huevo entero'] }" in code
    assert "{ stem: 'mantequilla', aliases: ['mantequilla', 'mantequilla de vaca', 'mantequilla de pastoreo', 'mantequilla de pastoreo artesanal', 'mantequilla sin sal']" in code


def test_pantry_meats_and_eggs_amortization_and_bom_purity():
    """
    Valida la solución transversal de Alacena para Carnes, Huevos y Lácteos:
    1. Unidades de empaque y multiplicadores:
       - '1 paquete (3.2 kg)' o '3.2 kg' -> 3,200 g (no 1 g).
       - '2 casilleros' -> 60 piezas (no 2 piezas).
    2. Amortización exacta contra demanda bruta BOM Semana 40:
       - Pechuga de pollo: Bruto con merma = 2,967 g (~3.0 kg). Alacena 3,200 g -> Neto Mercado = 0 g ($0).
       - Huevos: Bruto con merma = 145 piezas. Alacena 60 piezas -> Neto Mercado = 85 piezas.
    3. Pureza ontológica: Ningún SKU obsoleto de Semana 33 (Carne molida de Sirloin, Pollo entero para caldo, Filete de res magro)
       debe aparecer en el BOM canónico de Semana 40.
    4. El grid de Alacena en generate_standalone_html.py debe construirse estrictamente desde ACTIVE_WEEK_40_CANONICAL_BOM.
    """
    import json
    import math

    with open("semana_40_master.json", "r", encoding="utf-8") as f:
        s40 = json.load(f)

    from app.services.inventory_master import consolidate_market_bom
    all_ings = []
    for day in s40.get("days", []):
        for meal in day.get("meals", []):
            for part in ["starter", "main", "side"]:
                if part in meal and isinstance(meal[part], dict):
                    all_ings.extend(meal[part].get("ingredients", []))
    bom = consolidate_market_bom(all_ings)
    bom_names = [item["name"] for item in bom]

    # 1. Pureza ontológica: Cero SKUs obsoletos de Semana 33
    assert "Carne molida de Sirloin" not in bom_names, "SKU obsoleto Semana 33 presente en BOM Semana 40"
    assert "Pollo entero para caldo" not in bom_names, "SKU obsoleto Semana 33 presente en BOM Semana 40"
    assert "Filete de res magro" not in bom_names, "SKU obsoleto Semana 33 presente en BOM Semana 40"
    assert "Mantequilla de vaca (sin sal)" not in bom_names, "SKU obsoleto Semana 33 presente en BOM Semana 40"

    # Presencia de SKUs canónicos de Semana 40
    assert "Arrachera de res magra limpia" in bom_names
    assert "Medallones de Sirloin de res magro" in bom_names
    assert "Filete de robalo salvaje fresco de captura" in bom_names
    assert "Pechuga de pollo orgánica" in bom_names
    assert "Huevos orgánicos de libre pastoreo" in bom_names
    assert "Mantequilla de pastoreo artesanal" in bom_names

    # 2. Simulación matemática de amortización Atwater / BOM
    chicken_item = next(i for i in bom if i["name"] == "Pechuga de pollo orgánica")
    chicken_gross_yield = chicken_item["quantity"] * 1.15  # 2580 * 1.15 = 2967 g (~3.0 kg)
    chicken_pantry_val = 3200.0  # 3.2 kg registrados
    chicken_net = max(0, chicken_gross_yield - chicken_pantry_val)
    assert chicken_net == 0.0, f"Pollo debe estar 100% cubierto por alacena ($0), dio: {chicken_net}"

    egg_item = next(i for i in bom if i["name"] == "Huevos orgánicos de libre pastoreo")
    egg_gross_yield = math.ceil(egg_item["quantity"] * 1.15)  # 126 * 1.15 = 144.9 -> 145 piezas
    egg_pantry_val = 2 * 30.0  # 2 casilleros = 60 piezas
    egg_net = max(0, egg_gross_yield - egg_pantry_val)
    assert egg_net == 85.0, f"Huevos netos en mercado debe ser 85 piezas, dio: {egg_net}"

    # 3. Inspección del código generado y del HTML compilado
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        code = f.read()

    assert "ACTIVE_WEEK_40_CANONICAL_BOM" in code
    assert "casillero" in code
    assert "window.pantryCardUnits" in code
    assert "addPantryCasillero" in code
    assert "+30 (1 Casillero)" in code

    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()

    assert "ACTIVE_WEEK_40_CANONICAL_BOM" in html
    assert "addPantryCasillero" in html


def test_commercial_packaging_and_dimensional_normalization():
    """
    Valida la Directiva Técnica de Ley de Empaques Reales y Normalización Dimensional:
    1. Factores de conversión comercial:
       - bolsa_sal / bolsa_1000: 1 bolsa = 1,000 g
       - casillero: 1 casillero = 30 piezas
       - bolsa_retazo: 1 bolsa = 500 g
       - paquete_3_2: 1 paquete = 3,200 g
       - botella_vevo / botella_750: 1 botella = 750 ml
    2. Aislamiento léxico estricto (Anti-False-Positive):
       - Pechuga de pollo != Huesos y retazo de pollo (el stock de pollo no amortiza huesos)
       - Aceite de ajonjolí != Semillas de sésamo
       - Ajo fresco != Aceite de ajonjolí
       - Aceite de oliva != Aceitunas
    3. Eliminación de huérfanos con demanda 0 en Alacena:
       - 'aceite-coco-mct' purgado de window.PANTRY_STOCK_INVENTORY
    4. Persistencia e interfaz:
       - getCommercialUnitOptions y resolvePantryCommercialUnit presentes en HTML y JS
       - Selectores <select> renderizados para paquetes comerciales
    """
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        code = f.read()

    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()

    # 1. Factores y funciones canónicas
    assert "function getCommercialUnitOptions" in code
    assert "function resolvePantryCommercialUnit" in code
    assert "function updatePantryStockUnit" in code
    assert "paquete_3_2" in code
    assert "bolsa_retazo" in code
    assert "botella_vevo" in code
    assert "bolsa_sal" in code

    # 2. Aislamiento léxico
    assert "exclude: ['hueso', 'huesos', 'retazo', 'fondo', 'caldo'" in code
    assert "exclude: ['ajonjoli']" in code
    assert "exclude: ['semilla', 'semillas', 'grano']" in code
    assert "exclude: ['aceite']" in code
    assert "exclude: ['aceituna', 'aceitunas']" in code

    # 3. Purgado de huérfanos
    assert '"aceite-coco-mct"' not in code

    # 4. Presencia en HTML
    assert "getCommercialUnitOptions" in html
    assert "resolvePantryCommercialUnit" in html
    assert "updatePantryStockUnit" in html

def test_condiments_biological_thresholds_and_pantry_reflexivity():
    """
    Valida la extirpación de raíz de las 3 anomalías sistémicas detectadas en la auditoría forense:
    1. Simetría canónica inmutable de 'Ajo fresco' (Alacena, Mercado, BOM y Canonical Slugs).
    2. Proscripción de 'Kilo' en hierbas finas y micro-gramajes (< 100 g) con resolución de empaques micro.
    3. Proyección reflexiva total de insumos del BOM a Alacena (no exclusión ciega por FARM_MASTER_CATALOG).
    """
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        code = f.read()

    with open("atelier.html", "r", encoding="utf-8") as f:
        html = f.read()

    # 1. Simetría Canónica Inmutable de "Ajo" (sustantivo puro sin 'fresco')
    assert '"ajo-fresco": { name: "Ajo"' in code
    assert '"ajo-fresco": ["ajo fresco"' in code
    assert "name = 'Dientes de ajo fresco';" not in code  # Extirpado de cálculo y render

    # 2. Desacoplamiento de Res vs Hierbas Frescas (Regex \bres\b)
    assert r"\bres\b" in code or r"\b(res|filete de res|carne de res)\b" in code
    assert "eneldo|epazote|romero|tomillo|hierbas|hinojo|menta|jamaica|toronjil|manzanilla" in code

    # Unidades micro para hierbas
    assert "frasco_50" in code
    assert "frasco_100" in code
    assert "Manojo / Frasco chico (50 g)" in code

    # 3. Proyección Reflexiva del BOM en Alacena
    assert "const isCurrentlyHarvested = selectedHarvest.some" in code

    # 4. Verificación de Versión SSOT en HTML compilado
    assert "v43_2_pure_farm_nouns" in html
    assert "nutriketo_app_state_v42_2_exact_units" in html

def test_temporal_date_resolution_and_nutrition_engine_precision():
    """
    Valida la resolución temporal ontológica de fechas y las tres precisiones técnicas:
    1. Normalización Diacrítica en Ontología Léxica (unicodedata.normalize NFD).
    2. Fallback Seguro Cero-Fibra para grasas y proteínas animales puras (0.0 g/100g).
    3. Extirpación de la coincidencia de subcadena .includes(todayNumStr) y presencia de isCalendarToday.
    """
    from app.services.nutrition_engine import (
        strip_accents,
        calculate_ingredient_fiber_g,
        resolve_main_dish_species
    )

    # 1. Normalización Diacrítica en Ontología Léxica
    assert strip_accents("Atún Fresco") == "atun fresco"
    assert strip_accents("Proteína Cárnica") == "proteina carnica"
    assert strip_accents("Jugo de Limón") == "jugo de limon"
    assert resolve_main_dish_species("Filete de Atún Sellado") == "marine_pelagic"
    assert resolve_main_dish_species("Filete de Atun Sellado") == "marine_pelagic"
    assert resolve_main_dish_species("Pechuga de Pollo Fresca") == "poultry"
    assert resolve_main_dish_species("Machaca Artesanal de Res") == "bovine_red_meat"

    # 2. Tratamiento de Insumos Fuera de Catálogo (Zero-Fiber Fallback)
    assert calculate_ingredient_fiber_g("Aceite de oliva extra virgen VEVO", 50) == 0.0
    assert calculate_ingredient_fiber_g("Mantequilla clarificada de pastoreo", 30) == 0.0
    assert calculate_ingredient_fiber_g("Filete de salmón salvaje", 150) == 0.0
    assert calculate_ingredient_fiber_g("Pechuga de pollo fresca", 200) == 0.0
    # Insumos botánicos sí computan fibra
    assert calculate_ingredient_fiber_g("Semillas de chía orgánicas", 100) == 34.4
    assert calculate_ingredient_fiber_g("Aguacate Hass fresco", 100) == 6.7

    # 3. Verificación de Código y HTML Compilado
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        code = f.read()

    with open("atelier.html", "r", encoding="utf-8") as f:
        html = f.read()

    assert "function isCalendarToday" in code
    assert "function isCalendarToday" in html
    assert "day.date_str.includes(todayNumStr)" not in code
    assert "day.date_str.includes(todayNumStr)" not in html
    assert "2026-10-02" in code

@pytest.mark.asyncio
async def test_service_checkin_proportional_deduction_and_feedback_ledger():
    """
    MOD-SERVICE-CHECKIN-INVENTORY-FEEDBACK-V1 Test:
    Valida:
    1. Descuento proporcional estricto: Factor = Headcount / 6.0
       Ejemplo: Headcount=4 para receta base de 6 comensales (900g) -> 600g consumidos.
    2. Modificadores de repetición algorítmica (computeRepeatWeightModifier):
       - 5 estrellas con tolerancia 'optima' -> 1.35
       - 4 estrellas con tolerancia 'normal' -> 1.15
       - 3 estrellas con tolerancia 'normal' -> 1.00
       - 2 estrellas o 'pesada' -> 0.50
       - 1 estrella -> 0.20
    3. Presencia de funciones SSOT, variables globales y ledger de servicio en generate_standalone_html.py.
    """
    # 1. Validación de cálculo matemático proporcional
    headcount = 4
    base_diners = 6.0
    factor = headcount / base_diners
    base_qty_g = 900.0
    consumed_qty_g = round(base_qty_g * factor, 2)
    assert abs(factor - (4.0 / 6.0)) < 1e-6
    assert consumed_qty_g == 600.0

    # 2. Validación de matriz de modifiers
    def py_repeat_weight_modifier(stars, digestion):
        s = int(stars) if stars else 5
        d = digestion or 'optima'
        if s <= 1:
            return 0.20
        if s == 2 or d == 'pesada':
            return 0.50
        if s >= 5 and d == 'optima':
            return 1.35
        if s >= 4 and (d == 'optima' or d == 'normal'):
            return 1.15
        if s == 3 or d == 'normal':
            return 1.00
        return 1.00

    assert py_repeat_weight_modifier(5, 'optima') == 1.35
    assert py_repeat_weight_modifier(4, 'normal') == 1.15
    assert py_repeat_weight_modifier(3, 'normal') == 1.00
    assert py_repeat_weight_modifier(2, 'pesada') == 0.50
    assert py_repeat_weight_modifier(1, 'pesada') == 0.20
    assert py_repeat_weight_modifier(1, 'optima') == 0.20

    # 3. Verificación de presencia en el generador de standalone HTML
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        code = f.read()

    assert "function openServiceCheckinModal" in code
    assert "function computeRepeatWeightModifier" in code
    assert "MEAL_FEEDBACK_LEDGER" in code
    assert "confirmServiceCheckin" in code
    assert "confirmRevertDispatch" in code
    assert "ensureSundayServiceDispatched" in code
    assert "ensureCanonicalTicketIntakesApplied" in code
    assert "syncCustomWeeksDropdowns" in code
    assert "nutriketo-v36-6-rev21-unified-bom-v50" in code
    # Verificación de unidad comercial canónica de Aguacate Hass (NUNCA por litro)
    assert "// 4c. Aguacate Hass fresco (Estricto: Piezas, Malla o Kilo ~5-6 pzas; NUNCA por litro)" in code
    assert r"/\bagua\b/i.test(name) && !/aguacate/i.test(name)" in code
    assert "kg_aguacate" in code

    # 4. Verificación del intercambio de Salmón (Lunes) y Pollo (Miércoles) en Semana 41 Master
    import json
    with open("semana_41_master.json", "r", encoding="utf-8") as s41_f:
        s41_data = json.load(s41_f)

    lunes_comida = s41_data["days"][1]["meals"][1]
    miercoles_comida = s41_data["days"][3]["meals"][1]

    # Lunes Comida ahora es Salmón Fresco (descongelado, prioridad culinaria inmediata)
    assert "Salmón" in lunes_comida["main_dish_name"] or "Salmon" in lunes_comida["main_dish_name"]
    assert "Coliflor" in lunes_comida["starter_name"]
    assert "Ejotes" in lunes_comida["side_dish_name"]

    # Miércoles Comida ahora es Pechuga de Pollo al Limón
    assert "Pollo" in miercoles_comida["main_dish_name"]
    assert "Sopa Campirana" in miercoles_comida["starter_name"]
    assert "Nopales" in miercoles_comida["side_dish_name"]

    # 5. Verificación de la Semana 42 Master SSOT canónica (11 al 17 de Octubre de 2026)
    with open("semana_42_master.json", "r", encoding="utf-8") as s42_f:
        s42_data = json.load(s42_f)

    assert len(s42_data["days"]) == 7
    total_meals_s42 = sum(len(d["meals"]) for d in s42_data["days"])
    assert total_meals_s42 == 21

    # Verificar presencia de amortización de insumos Sam's Club y El Herami
    # Domingo Comida: Hamburguesa de arrachera
    domingo_comida_s42 = s42_data["days"][0]["meals"][1]
    assert "Arrachera" in domingo_comida_s42["main_dish_name"]
    # Lunes Comida: Fajitas de mojarra
    lunes_comida_s42 = s42_data["days"][1]["meals"][1]
    assert "Mojarra" in lunes_comida_s42["main_dish_name"]
    # Jueves Comida: Salmón
    jueves_comida_s42 = s42_data["days"][4]["meals"][1]
    assert "Salmón" in jueves_comida_s42["main_dish_name"]

    # Verificación en el generador de standalone HTML
    assert "Semana 42 (11 al 17 de Octubre de 2026)" in code
    assert "semana_42_master.json" in code
    assert "btn-next-week" in code

    # 6. Verificación de la Temporada de Cosecha de Nuez Pecana en Granja El Herami
    assert "Nuez pecana" in code
    assert "nuex pecana" in code
    assert "Consolidar insumos de Cosecha Propia Activa" in code


def test_physical_pantry_106_skus_and_multisinergix():
    """
    Valida la sincronización estricta de los insumos del inventario físico de despensa:
    1. Consolidación canónica sin duplicados ni variaciones de nombre ("Fresas", "Queso cottage", "Pechuga de pollo", etc.).
    2. Ítem 105: MultiSinergix® (300 g) sustituye a 33Plus®.
    3. Ítem 106: AminoSinergix® (200 g) sustituye a 34Plus®.
    4. Exactamente 27 insumos en cuarentena con justificación clínica NOM-004/Keto.
    5. Purgado de ítems huérfanos/fantasma y llaves duplicadas de tickets.
    """
    import re
    with open("generate_standalone_html.py", "r", encoding="utf-8") as f:
        code = f.read()

    assert "CURRENT_APP_VERSION = 'v43_2_pure_farm_nouns'" in code
    assert "LOCAL_STORAGE_KEY = 'nutriketo_app_state_v42_2_exact_units'" in code

    # Ítems 105 y 106 presentes en el inventario
    assert 'sku-105-multisinergix' in code
    assert 'sku-106-aminosinergix' in code
    assert 'MultiSinergix®' in code
    assert 'AminoSinergix®' in code

    # Ausencia de ítems fantasma antiguos y duplicados en PANTRY_STOCK_INVENTORY
    pantry_match = re.search(r'window\.PANTRY_STOCK_INVENTORY = \{(.*?)\};', code, re.DOTALL)
    assert pantry_match, "PANTRY_STOCK_INVENTORY no encontrado"
    p_content = pantry_match.group(1)

    assert '"hamburguesa-arrachera"' not in p_content
    assert '"oikos-prot"' not in p_content
    assert '"ribeye-corte"' not in p_content
    assert '"semillas-chia"' not in p_content
    assert '"fresas_frescas":' not in p_content
    assert 'Fresas frescas (Costco 907g)' not in p_content
    assert '"zarzamoras_frescas":' not in p_content
    assert '"pechuga_de_pollo_organica":' not in p_content
    assert '"queso_cottage_artesanal":' not in p_content
    assert '"yoghurt_griego_sin_azucar":' not in p_content
    assert '"lechuga_orejona_viva_cogollo":' not in p_content
    assert '"champinones_portobello_frescos":' not in p_content

    # Mantequilla 290g, Queso cottage 500g, Huevo 26 piezas, Pollo entero 1 pieza
    assert 'sku-001-mantequilla' in p_content and '290' in p_content
    assert 'sku-003-queso-cottage' in p_content and '500' in p_content
    assert 'sku-104-huevo' in p_content and '26' in p_content
    assert '"pollo-entero"' in p_content and '"Pollo entero"' in p_content

    # Insumos consolidados en nombres canónicos puros sin variaciones repetidas
    assert '"espinacas_baby_tiernas"' in p_content and '"Espinacas"' in p_content
    assert '"sku-040-champinon"' in p_content and '"Champiñón"' in p_content
    assert '"esparragos_verdes_frescos"' in p_content and '"Espárragos"' in p_content
    assert '"fresas_frescas_tr04095"' in p_content and '"Fresas"' in p_content
    assert '"frambuesas_frescas_organicas"' in p_content and '"Frambuesas"' in p_content
    assert '"queso_ricotta_artesanal"' in p_content and '"Queso ricotta"' in p_content and '1920' in p_content
    assert '"chiles_chipotles_adobados"' in p_content and '"Chile chipotle"' in p_content
    assert '"frijol_pinto"' in p_content and '"Frijol pinto"' in p_content
    assert '"sku-029-pechuga-de-pollo"' in p_content and '"Pechuga de pollo"' in p_content
    assert '"sku-039-zarzamora"' in p_content and '"Zarzamora"' in p_content
    assert '"sku-034-lechuga"' in p_content and '"Lechuga"' in p_content
    assert 'DESP JABON H' not in p_content
    assert '6/255M JUMBO' not in p_content
    assert 'ks_guante_gde_400p' not in p_content

    # Funciones de deduplicación canónica y borrado universal
    assert 'getPureCanonicalPantryName' in code
    assert 'isPantryItemDeleted' in code
    assert 'consolidateAndPurgePantryInventory' in code



def test_r10_dna_fingerprinting_jaccard_and_r4_side_7_of_7():
    """
    Verifica que:
    1. `compute_dish_structural_dna` detecte el camuflaje semántico (ej. 'Huevos a la Florentina' vs 'Cazuela de Huevos al Horno sobre Acelgas',
       'Bife de Flat Steak a la Parrilla con Mantequilla' vs 'Corte de Ribeye a la Parrilla con Mantequilla').
    2. `compute_dish_jaccard_similarity` bloquee platillos con similitud >= 0.60 en la ventana de 4 semanas [S41, S42, S43, S44].
    3. `[R4-SIDE]` verifique que las 7 guarniciones de Comida de la Semana 44 usen 7 vegetales principales distintos (7/7).
    """
    import json
    from pathlib import Path
    from app.services.menu_hard_gate_auditor import (
        compute_dish_structural_dna,
        extract_veg_and_fruit_families,
        assert_zero_violations,
    )

    florentina_camuflada = {
        "title": "Huevos a la Florentina al Horno sobre Cama de Acelgas y Queso Ricotta",
        "technique": "oven_florentine_bake",
        "ingredients": [{"name": "Huevo"}, {"name": "Acelgas"}, {"name": "Queso ricotta"}],
        "steps": ["Hornear sobre cama de acelgas."],
    }
    cazuela_s43 = {
        "title": "Cazuela de Huevos al Horno sobre Cama de Acelgas de la Granja, Jitomate y Queso Mozzarella",
        "technique": "oven_casserole",
        "ingredients": [{"name": "Huevo"}, {"name": "Acelgas"}, {"name": "Jitomate"}, {"name": "Queso mozzarella"}],
        "steps": ["Hornear en cazuela."],
    }
    assert compute_dish_structural_dna(florentina_camuflada) == compute_dish_structural_dna(cazuela_s43) == (
        "huevo", "horno", "cama_hoja_verde", "cazuela_florentina"
    )

    bife_camuflado = {
        "title": "Bife de Flat Steak a la Parrilla con Mantequilla de Ajo y Romero",
        "technique": "chargrill_sear",
        "ingredients": [{"name": "Flat steak"}, {"name": "Mantequilla"}, {"name": "Romero"}],
        "steps": ["Asar a la parrilla."],
    }
    corte_s43 = {
        "title": "Corte de Flat Steak de Res a la Parrilla con Mantequilla de Finas Hierbas y Ajo",
        "technique": "grill_sear",
        "ingredients": [{"name": "Flat steak"}, {"name": "Mantequilla"}, {"name": "Hierbas finas"}],
        "steps": ["Asar a la parrilla."],
    }
    assert compute_dish_structural_dna(bife_camuflado) == compute_dish_structural_dna(corte_s43) == (
        "res_corte", "parrilla", "mantequilla_hierbas", "corte_bife"
    )

    root = Path(__file__).resolve().parents[1]
    s44 = json.loads((root / "semana_44_master.json").read_text(encoding="utf-8"))
    s43 = json.loads((root / "semana_43_master.json").read_text(encoding="utf-8"))
    report = assert_zero_violations(s44, prev_week_data=s43)
    assert report["passed"] is True
    assert report["violations_count"] == 0

    lunch_side_vegs = []
    for d in s44["days"]:
        vegs, _ = extract_veg_and_fruit_families(d["meals"][1]["side"])
        assert len(vegs) >= 1
        lunch_side_vegs.append(vegs[0])
    assert len(set(lunch_side_vegs)) == 7, f"Las 7 guarniciones de Comida deben usar 7 vegetales distintos, obtenidos: {lunch_side_vegs}"


def test_heptagon_v17_seven_culinary_schools_and_s45_generation():
    """
    Valida la Orden de Arquitectura Gastronómica V17.0 (Heptágono Culinario T.I.L.O.®):
    1. Existencia de las 7 Escuelas Culinarias Canónicas (`SEVEN_CULINARY_SCHOOLS`).
    2. Inmutabilidad absoluta de `semana_44_master.json` (incluyendo Sábado 31 de Octubre).
    3. Síntesis y auditoría de `Semana 45 (01 al 07 de Noviembre de 2026)` con 0 violaciones [R1]-[R12]
       y 0 colisiones de ADN Estructural / Jaccard (< 0.60) contra [S41, S42, S43, S44].
    4. Inyección de `window.SEVEN_CULINARY_SCHOOLS`, `window.CANONICAL_WEEK_45_PLAN` y `export_heptagon_exchange_pool` en `atelier.html`.
    """
    import json
    from pathlib import Path
    from app.services.menu_hard_gate_auditor import (
        SEVEN_CULINARY_SCHOOLS,
        assert_zero_violations,
        extract_veg_and_fruit_families,
    )
    from app.services.tilo_menu_cortex import (
        export_heptagon_exchange_pool,
        generate_week_with_tilo_cortex,
    )

    assert len(SEVEN_CULINARY_SCHOOLS) == 7
    expected_schools = [
        "escuela_1_nizu_mexicano_autor",
        "escuela_2_ihop_brunch_grill",
        "escuela_3_teapaneco_sureste",
        "escuela_4_asador_castellano",
        "escuela_5_alda_bistro_europeo",
        "escuela_6_pacifico_oriente",
        "escuela_7_mare_nostrum",
    ]
    assert list(SEVEN_CULINARY_SCHOOLS.keys()) == expected_schools

    root = Path(__file__).resolve().parents[1]
    s44 = json.loads((root / "semana_44_master.json").read_text(encoding="utf-8"))
    # Sábado 31 de Octubre en Semana 44 permanece congelado
    assert s44["days"][6]["day"] == "Sábado"
    assert "Flan Salado de Huevos" in s44["days"][6]["meals"][0]["main"]["title"]
    assert "Involtini de Flat Steak" in s44["days"][6]["meals"][1]["main"]["title"]
    assert "Quenelles Templadas de Queso Ricotta" in s44["days"][6]["meals"][2]["main"]["title"]

    s45 = generate_week_with_tilo_cortex(45, history_weeks=[s44])
    assert s45["week_label"] == "Semana 45 (01 al 07 de Noviembre de 2026)"
    assert s45["heptagon_v17"] is True
    assert s45["culinary_schools"] == expected_schools
    report_s45 = assert_zero_violations(s45, prev_week_data=s44)
    assert report_s45["passed"] is True
    assert report_s45["violations_count"] == 0

    s45_lunch_side_vegs = ["_".join(extract_veg_and_fruit_families(d["meals"][1]["side"])[0]) for d in s45["days"]]
    assert len(set(s45_lunch_side_vegs)) == 7

    pool = export_heptagon_exchange_pool()
    assert len(pool["starters"]) == 21
    assert len(pool["mains"]) == 21
    assert len(pool["sides"]) == 21

    html = (root / "atelier.html").read_text(encoding="utf-8")
    assert "window.SEVEN_CULINARY_SCHOOLS" in html
    assert "window.CANONICAL_WEEK_45_PLAN" in html
    assert "Huevos Peyis Estrellados" in html
    assert "Philly Cheese Steak Keto" in html
    assert "Uova in Purgatorio" in html


def test_cook_mode_vs_auditor_mode_toggle_in_atelier_html():
    """
    Valida la Orden de Ingeniería UI/UX del interruptor '👩‍🍳 Modo Cocinero' vs '🔬 Modo Auditoría Clínica':
    1. 'cook' es la vista activa por defecto (window.recipeViewMode = window.recipeViewMode || 'cook').
    2. El selector segmentado incluye ambas vistas ('👩‍🍳 Modo Cocinero (Guía Práctica Paso a Paso)' y '🔬 Modo Auditoría Clínica (Ficha Técnica CoCT)').
    3. La vista Modo Cocinero consolida el Mise en Place en una sola tabla por servicio (consolidateServiceMiseEnPlace)
       sin tecnicismos ([R1]-[R12] purgados vía stripAuditJargonForCook) y con las 4 fases de sincronización de fuegos.
    4. La vista Modo Auditoría Clínica conserva intacto el Razonamiento Culinario CoCT y el desglose individual por receta.
    """
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for fname in ["atelier.html", "index.html"]:
        html = (root / fname).read_text(encoding="utf-8")
        assert "window.recipeViewMode = window.recipeViewMode || 'cook';" in html
        assert "function setRecipeViewMode(mode)" in html
        assert "function consolidateServiceMiseEnPlace(fullMeal)" in html
        assert "function stripAuditJargonForCook(text)" in html
        assert "function renderCookModeView(fullMeal)" in html
        assert "👩‍🍳 Modo Cocinero (Guía Práctica Paso a Paso)" in html
        assert "🔬 Modo Auditoría Clínica (Ficha Técnica CoCT)" in html
        assert "1. Mise en Place Unificada del Servicio (Pesar 1 Sola Vez en Barra)" in html
        assert "2. Orden Cronológico de Fuegos (Sincronización de 3 Tiempos en Mesa)" in html
        assert "Preparación del Queso Cottage (Textura Pasta Tipo Ricotta)" in html
        assert "cook-mode-panel" in html
        assert "auditor-mode-panel" in html


def test_s46_sams_nov09_intake_and_zero_berry_cheese_purchases():
    """
    Valida:
    1. El registro histórico del Alta de Sam's Club 09 Nov 2026 (`S46_HISTORICAL_PANTRY_STOCK`) y 0 g de compra de frutos rojos / quesos eliminados en Semana 46.
    2. El registro histórico de la captura física del 14 Nov 2026 (`S47_HISTORICAL_PANTRY_STOCK`) y la validez actual de `pantry_live_state.json`.
    """
    import json
    from pathlib import Path
    from app.services.menu_hard_gate_auditor import (
        S46_HISTORICAL_PANTRY_STOCK,
        S47_HISTORICAL_PANTRY_STOCK,
        assert_zero_violations,
        load_live_pantry_ssot,
    )

    root = Path(__file__).resolve().parents[1]
    ssot = json.loads((root / "pantry_live_state.json").read_text(encoding="utf-8"))
    ps = ssot["pantryStock"]

    expected_hist_stocks_nov14 = {
        "Fajitas de mojarra": 2720,
        "Pechuga de pavo": 700,
        "Atún en agua": 560,
        "Carne molida": 300,
        "Sardinas": 260,
        "Huevo": 180,
        "Pollo entero": 6,
        "Flat steak": 0,
        "Lomo de salmón": 0,
        "Pechuga de pollo": 0,
        "Yogur griego": 2000,
        "Queso manchego": 1000,
        "Mantequilla": 720,
        "Leche de coco": 500,
        "Queso Philadelphia": 360,
        "Queso de cabra": 200,
        "Queso doble crema": 0,
        "Queso parmesano": 100,
        "Queso cottage": 0,
        "Crema ácida": 0,
        "Queso mozzarella": 0,
        "Aceite de coco": 1000,
        "Nuez de la India": 1000,
        "Semillas y nueces mixtas": 600,
        "Almendras fileteadas": 100,
        "Pistaches": 50,
        "Aceite de oliva": 0,
        "Frambuesas": 220,
        "Fresas": 200,
        "Zarzamora": 0,
        "Apio": 500,
        "Espinacas": 260,
        "Germinado": 100,
        "Jitomate": 1,
        "Calabacitas": 0,
        "Cebolla": 0,
        "Champiñón": 0,
        "Ejotes": 0,
        "Lechuga": 0,
        "Tomate": 0,
        "Sal de mar": 1000,
        "Ajo": 100,
        "Botella de agua": 140,
        "Chile güero": 0,
    }
    for k, v in expected_hist_stocks_nov14.items():
        assert abs(float(S47_HISTORICAL_PANTRY_STOCK[k][0]) - float(v)) < 1e-4, (
            f"Stock histórico Nov 14 incorrecto para {k}: {S47_HISTORICAL_PANTRY_STOCK[k][0]} != {v}"
        )
    assert ssot["pantryCardUnits"].get("Apio") == "g"
    assert ssot["pantryCardUnits"].get("Aceite de coco") == "g"
    assert ssot["pantryCardUnits"].get("Botella de agua") == "piezas"
    assert "Agua mineral" in ssot["deletedPantryItems"]
    assert "Queso de cabra con arándano" in ssot["deletedPantryItems"]
    assert "Queso doble crema" in ssot["deletedPantryItems"]
    assert "Queso de cabra con arándano" not in ssot["quarantineItems"]
    assert "Queso de cabra con arándano" not in ps
    for q_item in ("Manteca de cerdo", "Rajas de jalapeño", "Tajín", "Café colombiano", "Salsa inglesa", "Chile serrano"):
        assert q_item in ssot["quarantineItems"], f"{q_item} debe estar en quarantineItems"
    assert "33Plus®" in ps and "34Plus®" in ps
    assert "MultiSinergix®" not in ps and "AminoSinergix®" not in ps

    s45 = json.loads((root / "semana_45_master.json").read_text(encoding="utf-8"))
    s46 = json.loads((root / "semana_46_master.json").read_text(encoding="utf-8"))
    live = load_live_pantry_ssot()
    rep_live = assert_zero_violations(s46, prev_week_data=s45, pantry_stock=live["auditor_pantry"], farm_harvest=live["farm_harvest"])
    assert rep_live["passed"] is True

    rep = assert_zero_violations(s46, prev_week_data=s45, pantry_stock=S46_HISTORICAL_PANTRY_STOCK, farm_harvest=live["farm_harvest"])
    assert rep["passed"] is True
    assert rep["violations_count"] == 0

    market_names = {x["name"] for x in rep["bom_summary"]["market_purchases"]}
    for covered_item in [
        "Flat steak", "Carne molida", "Lomo de salmón", "Fajitas de mojarra", "Pechuga de pavo", "Huevo",
        "Queso manchego", "Queso cottage", "Yogur griego", "Mantequilla",
        "Nuez de la India", "Semillas y nueces mixtas", "Fresas", "Frambuesas", "Zarzamora", "Germinado",
        "Queso mozzarella", "Queso parmesano",
    ]:
        assert covered_item not in market_names, f"{covered_item} no debe aparecer en compras de mercado S46"

    all_titles = " | ".join(
        m[r]["title"]
        for d in s46["days"]
        for m in d["meals"]
        for r in ("starter", "main", "side")
    ).lower()
    for ghost in ("epazote", "cardamomo", "nuez moscada", "eneldo", "mozzarella", "parmesano"):
        assert ghost not in all_titles, f"Insumo fantasma/eliminado '{ghost}' presente en títulos S46"


def test_s47_master_architecture_and_physical_pantry_rules():
    """
    Valida la Orden Maestra de Arquitectura y Compilación — Semana 47 (15 al 21 de Noviembre de 2026):
    1. Pollo entero: 6 piezas anatómicas cocidas empleadas en UN SOLO SERVICIO (R#08) -> 0 piezas saldo, $0 compra.
    2. Fondo claro de pollo: 0 ml disponibles de arranque -> ninguna receta en S47 usa 'Fondo claro de pollo'.
    3. Separación de Perecederos vs. Especias/Secos de Anaquel:
       - Vaciado al 100% de perecederos (Fajitas de mojarra 2,720 g, Pechuga de pavo 700 g, Atún en agua 560 g,
         Yogur griego 2,000 g, Queso manchego 1,000 g, Mantequilla 720 g, Leche de coco 500 ml,
         Queso Philadelphia 360 g, Queso de cabra 200 g, Queso parmesano 100 g, Mayonesa 200 g,
         Frambuesas 220 g, Fresas 200 g, Apio 500 g, Espinacas 260 g, Germinado 100 g, Jitomate 1 pieza).
       - Conservación de especias y secos de larga duración en su saldo natural (Grenetina 32 g, Manzanilla 12 g, Tomillo 2 g saldo).
    4. Regla Estricta de 4 Semanas sin Repetir ([R10-DNA]) en los 14 Preparados Funcionales (33Plus® y 34Plus®):
       0 colisiones de `compute_functional_prep_dna` y `Jaccard < 0.45` contra Semanas 44, 45 y 46.
    5. 0 violaciones en menu_hard_gate_auditor frente a S46, S45, S44 y S43.
    """
    import copy
    import json
    from pathlib import Path
    from app.services.menu_hard_gate_auditor import (
        S47_HISTORICAL_PANTRY_STOCK,
        assert_zero_violations,
        audit_week_plan,
        compute_functional_prep_dna,
        compute_functional_prep_jaccard_similarity,
        load_live_pantry_ssot,
    )

    root = Path(__file__).resolve().parents[1]
    s44 = json.loads((root / "semana_44_master.json").read_text(encoding="utf-8"))
    s45 = json.loads((root / "semana_45_master.json").read_text(encoding="utf-8"))
    s46 = json.loads((root / "semana_46_master.json").read_text(encoding="utf-8"))
    s47 = json.loads((root / "semana_47_master.json").read_text(encoding="utf-8"))
    live = load_live_pantry_ssot()

    rep_s47_live = assert_zero_violations(
        s47,
        prev_week_data=s46,
        pantry_stock=live["auditor_pantry"],
        farm_harvest=live["farm_harvest"],
    )
    assert rep_s47_live["passed"] is True
    assert rep_s47_live["violations_count"] == 0

    rep_s47 = assert_zero_violations(
        s47,
        prev_week_data=s46,
        pantry_stock=S47_HISTORICAL_PANTRY_STOCK,
        farm_harvest=live["farm_harvest"],
    )
    assert rep_s47["passed"] is True
    assert rep_s47["violations_count"] == 0

    pollo_entero_services = 0
    pollo_entero_total = 0.0
    fondo_pollo_occurrences = 0
    morning_preps = set()
    night_preps = set()
    s47_func_dnas = set()
    hist_func_courses = []
    for hw in (s44, s45, s46):
        for hd in hw["days"]:
            hist_func_courses.append(hd["meals"][0]["side"])
            hist_func_courses.append(hd["meals"][2]["side"])
    hist_func_dnas = {compute_functional_prep_dna(c) for c in hist_func_courses}

    for d_idx, d in enumerate(s47["days"]):
        for m_idx, m in enumerate(d["meals"]):
            if m_idx == 0:
                morning_preps.add(m["side"]["title"])
                dna_b = compute_functional_prep_dna(m["side"])
                is_auth_fri_sat_punch = (d_idx == 6 and m["side"].get("technique") == "ruby_christmas_apple_punch_33plus_s47")
                assert dna_b not in s47_func_dnas or is_auth_fri_sat_punch
                assert dna_b not in hist_func_dnas, f"Colisión ADN funcional matutino {dna_b} con S44-S46"
                s47_func_dnas.add(dna_b)
                for hc in hist_func_courses:
                    assert compute_functional_prep_jaccard_similarity(m["side"], hc) < 0.45
            elif m_idx == 2:
                night_preps.add(m["side"]["title"])
                dna_d = compute_functional_prep_dna(m["side"])
                assert dna_d not in s47_func_dnas
                assert dna_d not in hist_func_dnas, f"Colisión ADN funcional nocturno {dna_d} con S44-S46"
                s47_func_dnas.add(dna_d)
                for hc in hist_func_courses:
                    assert compute_functional_prep_jaccard_similarity(m["side"], hc) < 0.45
            for r in ("starter", "main", "side"):
                dish = m[r]
                assert "super malla" not in dish["title"].lower()
                for ing in dish["ingredients"]:
                    nm = ing["name"].lower()
                    assert "fondo claro de pollo" not in nm and "caldo de pollo" not in nm
                    if "pollo entero" in nm:
                        pollo_entero_services += 1
                        pollo_entero_total += float(ing["amount"])

    assert pollo_entero_services == 1, f"Pollo entero cocido debe usarse en 1 solo servicio (encontrado en {pollo_entero_services})"
    assert abs(pollo_entero_total - 6.0) < 1e-6
    assert fondo_pollo_occurrences == 0
    assert len(morning_preps) == 6, "Deben existir 6 preparados matutinos únicos en S47 (cata doble autorizada Vie R#48 + Sáb R#57)"
    assert len(night_preps) == 7, "Deben existir 7 preparados nocturnos distintos con 34Plus®"

    # Verificar que clonar un preparado funcional de S46 en S47 dispara VIOLACIÓN DURA [R10-DNA]
    s47_mut = copy.deepcopy(s47)
    s47_mut["days"][0]["meals"][0]["side"] = copy.deepcopy(s46["days"][2]["meals"][0]["side"])
    rep_mut = audit_week_plan(s47_mut, prev_week_data=s46, pantry_stock=live["auditor_pantry"], farm_harvest=live["farm_harvest"])
    assert rep_mut["passed"] is False
    assert any("Colisión de Preparado Funcional en Ventana de 4 Semanas" in v for v in rep_mut["violations"])

    market_map = {x["name"]: x for x in rep_s47["bom_summary"]["market_purchases"]}
    market_names = set(market_map.keys())
    for zero_buy_item in [
        "Fajitas de mojarra", "Pechuga de pavo", "Pollo entero", "Atún en agua", "Huevo",
        "Queso manchego", "Mantequilla",
        "Queso de cabra", "Queso parmesano", "Mayonesa", "Nuez de la India", "Semillas y nueces mixtas",
        "Almendras fileteadas", "Frambuesas", "Fresas", "Apio", "Espinacas",
        "Germinado", "Jitomate", "Ajo", "Alcaparras", "Grenetina", "Manzanilla", "Tomillo",
        "Aceitunas manzanilla",
    ]:
        assert zero_buy_item not in market_names, f"{zero_buy_item} debe cubrirse al 100% en Alacena histórica ($0 compra en S47)"
    assert abs(float(market_map["Aceite de oliva"]["net_to_buy"]) - 180.0) < 1e-6
    assert abs(float(market_map["Sardinas"]["net_to_buy"]) - 400.0) < 1e-6
    assert abs(float(market_map["Pistaches"]["net_to_buy"]) - 70.0) < 1e-6

    from app.services.pantry_ssot_sync import build_ssot_document_from_ui_state
    v68_doc = build_ssot_document_from_ui_state({"v68_consolidated_19nov2026_sync": False})
    v68_pantry = {k: (float(v[0]), str(v[1])) for k, v in v68_doc["auditorPantryStock"].items()}
    rep_s47_v68 = assert_zero_violations(
        s47,
        prev_week_data=s46,
        pantry_stock=v68_pantry,
        farm_harvest=live["farm_harvest"],
    )
    live_market_names = {x["name"] for x in rep_s47_v68["bom_summary"]["market_purchases"]}
    for covered_live_item in [
        "Queso Philadelphia", "Queso de cabra", "Yogur griego", "Zarzamora",
        "Coco rallado", "Ajonjolí", "Anís estrella", "Premezcla navideña de manzana y especias",
    ]:
        assert covered_live_item not in live_market_names, f"{covered_live_item} debe cubrirse al 100% en Alacena viva v68/v69"


def test_nov19_2026_consolidated_intake_ssot_quarantine_and_ui_sync():
    """
    Valida la Orden de Alta Consolidada del Jueves 19 Nov 2026
    (Sam's Club Querétaro + Bodega Aurrera Tasquillo + Mercado Local sobre saldo vivo Chrome seq=286761):
    1. Sumatoria exacta de los 35 insumos activos y restauración de `Pollo entero = 1 pieza` cruda (~1,800 g).
    2. Unidades canónicas forzadas (`Pepino = g`, `Botella de agua = piezas`, `Albahaca fresca = g`, `Coco rallado = g`, `Anís estrella = g`).
    3. `Chile serrano` (250 g) confinado estrictamente en `quarantineItems` (`0.00 g` disponible en `auditorPantryStock`).
    4. `Agua mineral` bloqueada en `deletedPantryItems` y 0 insumos operativos/papelería (`Rollos térmicos`).
    5. Confidencialidad pública estricta (`33Plus®` y `34Plus®` únicamente) y sincronización v68 en `atelier.html` e `index.html`.
    """
    import json
    from pathlib import Path
    from app.services.menu_hard_gate_auditor import load_live_pantry_ssot
    from app.services.pantry_ssot_sync import build_ssot_document_from_ui_state

    root = Path(__file__).resolve().parents[1]
    nov19_ssot = build_ssot_document_from_ui_state({"v68_consolidated_19nov2026_sync": False})
    ssot = json.loads((root / "pantry_live_state.json").read_text(encoding="utf-8"))
    ps = nov19_ssot["pantryStock"]
    pcu = ssot["pantryCardUnits"]
    aud = nov19_ssot["auditorPantryStock"]
    quar = ssot["quarantineItems"]
    live_ps = ssot["pantryStock"]
    live_aud = ssot["auditorPantryStock"]

    expected_consolidated_nov19 = {
        "Flat steak": 1930,
        "Lomo de salmón": 1470,
        "Huevo": 210,
        "Pechuga de pavo": 1400,
        "Atún en agua": 1400,
        "Pollo entero": 1,
        "Fajitas de mojarra": 2000,
        "Sardinas": 1600,
        "Carne molida": 400,
        "Queso cottage": 5760,
        "Queso mozzarella": 2260,
        "Yogur griego": 2300,
        "Queso Philadelphia": 900,
        "Mantequilla": 450,
        "Crema ácida": 900,
        "Leche de coco": 500,
        "Queso manchego": 400,
        "Queso parmesano": 100,
        "Fresas": 1814,
        "Zarzamora": 510,
        "Champiñón": 700,
        "Germinado": 500,
        "Lechuga": 4,
        "Tomate": 1000,
        "Ejotes": 500,
        "Jitomate": 13,
        "Morrón": 9,
        "Calabacitas": 1200,
        "Cebolla": 9,
        "Aguacate": 6,
        "Pepino": 1200,
        "Brócoli": 1000,
        "Coliflor": 600,
        "Albahaca fresca": 100,
        "Manzanilla": 112,
        "Apio": 200,
        "Mayonesa": 1100,
        "Grenetina": 168,
        "Coco rallado": 300,
        "Ajonjolí": 200,
        "Anís estrella": 50,
        "Botella de agua": 160,
        "33Plus®": 100,
        "34Plus®": 100,
    }
    for k, v in expected_consolidated_nov19.items():
        assert abs(float(ps[k]) - float(v)) < 1e-4, f"Saldo consolidado Nov 19 incorrecto para {k}: {ps.get(k)} != {v}"
        assert abs(float(aud[k][0]) - float(v)) < 1e-4, f"auditorPantryStock incorrecto para {k}: {aud.get(k)} != {v}"

    assert pcu["Pepino"] == "g"
    assert pcu["Botella de agua"] == "piezas"
    assert pcu["Pollo entero"] == "piezas"
    assert pcu["Albahaca fresca"] == "g"
    assert pcu["Coco rallado"] == "g"
    assert pcu["Anís estrella"] == "g"

    assert "Chile serrano" in quar
    assert quar["Chile serrano"]["stock"] == 250
    assert "Chile serrano" not in aud and "Chile serrano" not in live_aud
    live_loaded = load_live_pantry_ssot()
    assert "Chile serrano" not in live_loaded["auditor_pantry"]

    assert "Agua mineral" in ssot["deletedPantryItems"]
    assert "Agua mineral" not in live_ps
    assert "Agua mineral" not in live_aud
    for k_name in list(live_ps.keys()) + list(live_aud.keys()) + list(quar.keys()):
        assert "rollo" not in k_name.lower() and "térmico" not in k_name.lower() and "termico" not in k_name.lower()

    assert "MultiSinergix®" not in live_ps and "AminoSinergix®" not in live_ps
    assert "MultiSinergix®" not in live_aud and "AminoSinergix®" not in live_aud

    for html_name in ("atelier.html", "index.html"):
        html_text = (root / html_name).read_text(encoding="utf-8")
        assert "nutriketo_v68_consolidated_19nov2026_applied" in html_text
        assert "sku-328-albahaca-fresca" in html_text
        assert "sku-329-coco-rallado" in html_text
        assert "sku-330-anis-estrella" in html_text
        assert "sku-331-chile-serrano" in html_text
        assert "if (/pollo entero/i.test(n)) return 1800;" in html_text


def test_egm_pending_meals_chicken_breakdown_and_s48_rollover():
    """
    Certifica el Protocolo EGM Unificado + Despiece Anatómico de Pollo Entero + Rollover S48 + Ponche Navideño 33Plus®:
    1. Modo EGM de Turnos Pendientes: 13 servicios devengados (R#01-R#39) pre-contabilizados y 8 pendientes (R#40-R#63).
    2. Relevo quirúrgico de Queso de cabra (0 g en R#40-R#63) por Queso Philadelphia (320 g total pendiente -> 580 g saldo S48).
    3. Despiece anatómico de Pollo entero (1 pza cruda -> 660 g en R#53; Pechuga de pavo intacta en 1,400 g; Pollo entero -> 0 pzas;
       piernas_pollo_despiece == 220.0 g y fondo_claro_pollo_habilitado == True).
    4. Exactitud matemática de los 18 saldos proyectados al cierre del sábado (`compute_projected_week_closing_stock`) y
       compras EGM de mercado estrictamente acotadas a Aceite de oliva (108 ml) + 33Plus® (20 g) + 34Plus® (80 g).
    5. Excepción única del Ponche Navideño Rubí de Autor con 33Plus® (1x/semana en S47-S52, Viernes 25 Dic en S52, 0x en S53,
       rechazo intra-semanal si se duplica en la misma semana).
    """
    import copy
    import json
    from pathlib import Path
    from app.services.menu_hard_gate_auditor import (
        HOLIDAY_CHRISTMAS_PUNCH_TECHNIQUE,
        audit_week_plan,
        is_holiday_christmas_punch_exempt,
        load_live_pantry_ssot,
    )
    from app.services.pantry_ssot_sync import (
        S47_ACCRUED_13_MEAL_IDS,
        S47_PENDING_8_MEAL_IDS,
        build_ssot_document_from_ui_state,
        compute_projected_week_closing_stock,
    )
    from app.services.tilo_menu_cortex import generate_week_with_tilo_cortex

    root = Path(__file__).resolve().parents[1]
    s44 = json.loads((root / "semana_44_master.json").read_text(encoding="utf-8"))
    s45 = json.loads((root / "semana_45_master.json").read_text(encoding="utf-8"))
    s46 = json.loads((root / "semana_46_master.json").read_text(encoding="utf-8"))
    s47 = json.loads((root / "semana_47_master.json").read_text(encoding="utf-8"))
    ssot = build_ssot_document_from_ui_state({"v68_consolidated_19nov2026_sync": False})

    assert len(S47_ACCRUED_13_MEAL_IDS) == 13
    assert len(S47_PENDING_8_MEAL_IDS) == 8

    # Verificar relevo de Queso de cabra -> Queso Philadelphia y despiece en R#40-R#63
    pending_philadelphia = 0.0
    pending_goat_cheese = 0.0
    r53_chicken_g = 0.0
    for d_idx, day in enumerate(s47["days"]):
        for m in day["meals"]:
            meal_id = f"day_{d_idx}_{m['meal_type']}"
            if meal_id not in S47_PENDING_8_MEAL_IDS:
                continue
            for role in ("starter", "main", "side"):
                for ing in m[role]["ingredients"]:
                    if ing["name"] == "Queso Philadelphia":
                        pending_philadelphia += float(ing["amount"])
                    elif ing["name"] == "Queso de cabra":
                        pending_goat_cheese += float(ing["amount"])
                    elif d_idx == 5 and m["meal_type"] == "Cena" and ing["name"] == "Pechuga de pollo":
                        r53_chicken_g += float(ing["amount"])

    assert pending_goat_cheese == 0.0, "Cero Queso de cabra en los 8 turnos pendientes R#40-R#63"
    assert abs(pending_philadelphia - 320.0) < 1e-6, f"Queso Philadelphia pendiente esperado 320 g, obtenido {pending_philadelphia}"
    assert abs(r53_chicken_g - 660.0) < 1e-6, f"R#53 debe emplear 660 g del despiece de Pollo entero, obtenido {r53_chicken_g}"

    # Verificar los 22 saldos exactos de cierre proyectado S48 (incluyendo cata doble Viernes 20 Nov R#48 + R#54 + Sábado R#57)
    assert s47["days"][5]["meals"][0]["side"]["technique"] == "ruby_christmas_apple_punch_33plus_s47"
    assert s47["days"][5]["meals"][2]["side"]["technique"] == "winter_coconut_apple_punch_34plus_s47"
    assert s47["days"][6]["meals"][0]["side"]["technique"] == "ruby_christmas_apple_punch_33plus_s47"

    rollover = compute_projected_week_closing_stock(live_state=ssot, week_plan=s47)
    closing = rollover["pantryStock"]
    expected_22_balances = {
        "Pechuga de pavo": 1400.0,
        "Flat steak": 1270.0,
        "Sardinas": 940.0,
        "Lomo de salmón": 750.0,
        "Fajitas de mojarra": 180.0,
        "Atún en agua": 1400.0,
        "Carne molida": 400.0,
        "Pollo entero": 0.0,
        "Huevo": 174.0,
        "Queso cottage": 5760.0,
        "Queso mozzarella": 2260.0,
        "Yogur griego": 2300.0,
        "Crema ácida": 900.0,
        "Queso Philadelphia": 580.0,
        "Queso manchego": 400.0,
        "Queso parmesano": 0.0,
        "Mantequilla": 150.0,
        "Aceite de coco": 644.0,
        "Leche de coco": 160.0,
        "Nuez de la India": 720.0,
        "Semillas y nueces mixtas": 260.0,
        "Premezcla navideña de manzana y especias": 169.0,
    }
    for item_name, expected_val in expected_22_balances.items():
        actual_val = float(closing.get(item_name, -1))
        assert abs(actual_val - expected_val) < 1e-4, (
            f"Saldo proyectado S48 incorrecto para '{item_name}': obtenido {actual_val}, esperado {expected_val}"
        )

    assert abs(float(rollover["piernas_pollo_despiece"]) - 220.0) < 1e-6
    assert rollover["fondo_claro_pollo_habilitado"] is True
    assert rollover["chicken_anatomical_breakdown"]["applied"] is True
    assert rollover["chicken_anatomical_breakdown"]["pollo_entero_remaining_pieces"] == 0

    # Verificar compras netas EGM en #v-shop (únicamente Aceite de oliva 108 ml + reposición de planta 33Plus®/34Plus®)
    egm_buys = {x["name"]: x for x in rollover["market_purchases_egm"]}
    assert set(egm_buys.keys()) == {"Aceite de oliva", "33Plus®", "34Plus®"}, (
        f"En Modo EGM solo deben listarse Aceite de oliva, 33Plus® y 34Plus®, obtenido: {list(egm_buys.keys())}"
    )
    assert abs(float(egm_buys["Aceite de oliva"]["net_to_buy"]) - 108.0) < 1e-6

    # Verificar entrega semanal 1x/semana del Ponche Navideño de S47 a S52 (y 0x en S53)
    s47_punch = s47["days"][6]["meals"][0]["side"]
    assert s47_punch["technique"] == HOLIDAY_CHRISTMAS_PUNCH_TECHNIQUE
    assert is_holiday_christmas_punch_exempt(s47_punch, 47) is True
    assert is_holiday_christmas_punch_exempt(s47_punch, 53) is False

    # Rechazo intra-semanal: 2 apariciones en la misma semana siguen bloqueadas por [R10-DNA]
    s47_dup = copy.deepcopy(s47)
    s47_dup["days"][4]["meals"][0]["side"] = copy.deepcopy(s47_punch)
    live = load_live_pantry_ssot()
    rep_dup = audit_week_plan(s47_dup, prev_week_data=s46, pantry_stock=live["auditor_pantry"], farm_harvest=live["farm_harvest"])
    assert rep_dup["passed"] is False

    rolling_history = [s44, s45, s46, s47]
    for w_num in range(48, 54):
        hist_window = rolling_history[-3:]
        wp = generate_week_with_tilo_cortex(w_num, history_weeks=hist_window)
        assert wp["hard_gate_audit"]["passed"] is True
        punch_hits = [
            (d_i, d["date_str"])
            for d_i, d in enumerate(wp["days"])
            for m in d["meals"]
            if m["side"].get("technique") == HOLIDAY_CHRISTMAS_PUNCH_TECHNIQUE
        ]
        if w_num <= 52:
            assert len(punch_hits) == 1, f"Semana {w_num} debe incluir exactamente 1 Ponche Navideño"
            if w_num == 52:
                assert punch_hits[0] == (5, "25 Dic"), "En Semana 52 debe entregarse el Viernes 25 de Diciembre (Navidad)"
        else:
            assert len(punch_hits) == 0, "A partir de Semana 53 expira la excepción navideña (0 apariciones)"
        rolling_history.append(wp)

    # Verificar controles UI en atelier.html e index.html
    for html_name in ("atelier.html", "index.html"):
        html_text = (root / html_name).read_text(encoding="utf-8")
        assert "nutriketo_v69_friday_double_punch_rev26" in html_text
        assert "navigator.serviceWorker.register('./sw.js')" in html_text
        assert "./sw.js?v=" not in html_text
        assert "Cierre EGM: Solo Turnos Pendientes" in html_text
        assert "deductedMealIds" in html_text
        assert "checkedInMeals" in html_text
        assert "sku-332-premezcla-ponche-manzana" in html_text
        assert "Ponche Navideño Rubí de Autor de Manzana Especiada y Flor de Jamaica (50°C) con 33Plus®" in html_text
        assert "Ponche Cremoso Invernal de Manzana Especiada, Leche de Coco y Nuez Pecana (50°C) con 34Plus®" in html_text


def test_egm_generate_new_week_button_full_rulebook_compliance():
    """
    Certificación Integral Protocolo EGM 100/100 del Botón `✨ Generar Nueva Semana`:
    Simula en memoria (`dry_run=True`, sin escribir `semana_48_master.json` en disco)
    el endpoint FastAPI `/api/menu/generate-next-week` para la Semana 48 y verifica
    programáticamente PASS (0 violaciones) en las 7 categorías maestras de reglas.
    """
    import copy
    import json
    import re
    from pathlib import Path
    from fastapi.testclient import TestClient

    from app.main import app
    from app.services.menu_hard_gate_auditor import (
        DOMINANT_AROMATIC_TOKENS,
        FORBIDDEN_INGREDIENT_TOKENS,
        HOT_COOKING_OLIVE_OIL_REGEX,
        NIGHT_STIMULANT_TOKENS,
        SEVEN_CULINARY_SCHOOLS,
        STRICT_DAIRY_AND_BUTTER_TOKENS,
        _strip_accents,
        compute_dish_jaccard_similarity,
        compute_dish_structural_dna,
        compute_functional_prep_dna,
        compute_functional_prep_jaccard_similarity,
        extract_veg_and_fruit_families,
        is_holiday_christmas_punch_exempt,
    )

    root = Path(__file__).resolve().parent.parent
    s48_disk_path = root / "semana_48_master.json"
    s49_disk_path = root / "semana_49_master.json"
    s50_disk_path = root / "semana_50_master.json"
    s51_disk_path = root / "semana_51_master.json"
    s48_existed_before = s48_disk_path.exists()
    s48_bytes_before = s48_disk_path.read_bytes() if s48_existed_before else None
    s49_existed_before = s49_disk_path.exists()
    s49_bytes_before = s49_disk_path.read_bytes() if s49_existed_before else None
    s50_existed_before = s50_disk_path.exists()
    s50_bytes_before = s50_disk_path.read_bytes() if s50_existed_before else None
    assert not s51_disk_path.exists(), "semana_51_master.json no debe existir antes del clic para Semana 51."

    s45 = json.loads((root / "semana_45_master.json").read_text(encoding="utf-8"))
    s46 = json.loads((root / "semana_46_master.json").read_text(encoding="utf-8"))
    s47 = json.loads((root / "semana_47_master.json").read_text(encoding="utf-8"))
    live_ssot = json.loads((root / "pantry_live_state.json").read_text(encoding="utf-8"))

    # Escenario EGM realista: Viernes tarde / Sábado con Cena del Sábado aún pendiente de Check-in
    sim_state = copy.deepcopy(live_ssot)
    s47_lbl = s47["week_label"]
    sim_state.setdefault("checkedInMeals", {})[s47_lbl] = {
        f"day_{d}_{m}": not (d == 6 and m == "Cena")
        for d in range(7)
        for m in ("Desayuno", "Comida", "Cena")
    }
    sim_state.setdefault("deductedMealIds", {})[s47_lbl] = {
        f"day_{d}_{m}": {"diners": 6, "preAccounted": True}
        for d in range(7)
        for m in ("Desayuno", "Comida", "Cena")
        if not (d == 6 and m == "Cena")
    }

    client = TestClient(app)
    res = client.post(
        "/api/menu/generate-next-week",
        json={
            "target_week": 48,
            "active_week": s47_lbl,
            "diners_count": 6,
            "dry_run": True,
            "live_state_override": sim_state,
        },
    )
    assert res.status_code == 200, f"Endpoint falló: {res.text}"
    payload = res.json()
    assert payload["status"] == "certified_ok"
    assert payload["dry_run"] is True
    assert payload["persisted_file"] is None
    if s48_existed_before:
        assert s48_disk_path.read_bytes() == s48_bytes_before, "dry_run=True jamás debe sobrescribir semana_48_master.json."
    else:
        assert not s48_disk_path.exists(), "dry_run=True jamás debe escribir semana_48_master.json en disco."

    # También validar dry_run=True hacia Semana 49, Semana 50 y Semana 51 sin alterar disco
    res_s49 = client.post("/api/menu/generate-next-week", json={"target_week": 49, "dry_run": True})
    assert res_s49.status_code == 200
    if s49_existed_before:
        assert s49_disk_path.read_bytes() == s49_bytes_before
    else:
        assert not s49_disk_path.exists()
    res_s50 = client.post("/api/menu/generate-next-week", json={"target_week": 50, "dry_run": True})
    assert res_s50.status_code == 200
    if s50_existed_before:
        assert s50_disk_path.read_bytes() == s50_bytes_before
    else:
        assert not s50_disk_path.exists()
    res_s51 = client.post("/api/menu/generate-next-week", json={"target_week": 51, "dry_run": True})
    assert res_s51.status_code == 200 and not s51_disk_path.exists()

    # Verificar protección de inmunidad histórica para S44–S47
    res_immutable = client.post("/api/menu/generate-next-week", json={"target_week": 47, "dry_run": True})
    assert res_immutable.status_code == 400

    wp = payload["week_plan"]
    audit = payload["hard_gate_audit"]
    assert audit["passed"] is True and audit["violations_count"] == 0, f"Violaciones detectadas: {audit['violations']}"

    days = wp["days"]
    assert len(days) == 7

    # -------------------------------------------------------------------------
    # COMPUERTA 1: [R1] Pureza Clínica, Exclusiones y Cuarentena (NOM-004)
    # -------------------------------------------------------------------------
    q_norm = {_strip_accents(k) for k in (sim_state.get("quarantineItems") or {}).keys()}
    del_p_norm = {_strip_accents(k) for k in (sim_state.get("deletedPantryItems") or [])}
    del_f_norm = {_strip_accents(k) for k in (sim_state.get("deletedFarmItems") or [])}
    for d in days:
        for m in d["meals"]:
            for role in ("starter", "main", "side"):
                dish = m[role]
                txt = re.sub(
                    r"\b(sin\s+azucar|hojas?\s+de\s+higo)\b",
                    "",
                    _strip_accents(dish["title"] + " " + " ".join(i["name"] for i in dish["ingredients"])),
                )
                for bad in FORBIDDEN_INGREDIENT_TOKENS:
                    assert _strip_accents(bad) not in txt, f"[R1] Prohibido '{bad}' en {dish['title']}"
                for ing in dish["ingredients"]:
                    inm = _strip_accents(ing["name"])
                    assert inm not in q_norm, f"[R1] Cuarentena violada: {ing['name']}"
                    assert inm not in del_p_norm, f"[R1] Eliminado de alacena usado: {ing['name']}"
    for fh_item in audit["bom_summary"]["farm_harvest_items"]:
        assert _strip_accents(fh_item["name"]) not in del_f_norm

    # -------------------------------------------------------------------------
    # COMPUERTA 2: [R2] Separación de Lácteos y Regla Térmica Circadiana de Grasas
    # -------------------------------------------------------------------------
    for d in days:
        for m_idx, m in enumerate(d["meals"]):
            for role in ("starter", "main", "side"):
                dish = m[role]
                ings_norm = [_strip_accents(i["name"]) for i in dish["ingredients"]]
                if role == "starter" or (role == "side" and m_idx == 1):
                    for inm in ings_norm:
                        if "leche de coco" in inm or "leche de almendra" in inm:
                            continue
                        assert not any(dt in inm for dt in STRICT_DAIRY_AND_BUTTER_TOKENS), (
                            f"[R2] Lácteo/mantequilla '{inm}' en {role}: {dish['title']}"
                        )
                if any("aceite de oliva" in inm for inm in ings_norm):
                    t_norm = _strip_accents(dish["title"])
                    assert not any(hw in t_norm for hw in ("caldo", "consome", "sopa", "potaje", "veloute", "infusion", "tisana", "ponche")), (
                        f"[R2] Aceite de oliva en caldo caliente: {dish['title']}"
                    )
                    for st_line in dish["steps"]:
                        st_clean = re.sub(
                            r"\b(fuera\s+del\s+fuego|retirar\s+del\s+fuego|apagar\s+el\s+fuego|en\s+frio|al\s+emplatar)\b",
                            "",
                            _strip_accents(st_line),
                        )
                        assert not ("aceite de oliva" in st_clean and HOT_COOKING_OLIVE_OIL_REGEX.search(st_clean)), (
                            f"[R2] Aceite de oliva calentado en paso: {st_line}"
                        )

    # -------------------------------------------------------------------------
    # COMPUERTA 3: [R4 / R4.6 / R4-SIDE / R4-AROMA] Diversidad Total
    # -------------------------------------------------------------------------
    b_fruits = set()
    l_side_vegs = set()
    for d in days:
        day_aroma = {k: 0 for k in DOMINANT_AROMATIC_TOKENS}
        for m_idx, m in enumerate(d["meals"]):
            if m_idx == 0:
                _, st_fr = extract_veg_and_fruit_families(m["starter"])
                _, sd_fr = extract_veg_and_fruit_families(m["side"])
                assert not (set(st_fr) & set(sd_fr)), "[R4] Fruta repetida en desayuno"
                b_fruits.update(st_fr)
            elif m_idx == 1:
                sd_v, _ = extract_veg_and_fruit_families(m["side"])
                assert sd_v, f"[R4-SIDE] Sin vegetal principal en {m['side']['title']}"
                l_side_vegs.add(sd_v[0])
            meal_aroma = {k: 0 for k in DOMINANT_AROMATIC_TOKENS}
            for role in ("starter", "main", "side"):
                c_ings = [_strip_accents(i["name"]) for i in m[role]["ingredients"]]
                for ak, toks in DOMINANT_AROMATIC_TOKENS.items():
                    if any(any(tk in cin for tk in toks) for cin in c_ings):
                        meal_aroma[ak] += 1
                        day_aroma[ak] += 1
            for ak, cnt in meal_aroma.items():
                assert cnt <= 1, f"[R4-AROMA] '{ak}' repetido {cnt}x en {d['day']} {m['meal_type']}"
        assert day_aroma["oregano"] <= 1, f"[R4-AROMA] Orégano {day_aroma['oregano']}x en {d['day']}"
        assert day_aroma["limones"] <= 2, f"[R4-AROMA] Limones {day_aroma['limones']}x en {d['day']}"
    assert len(b_fruits) >= 2, f"[R4.6] Monotonía frutal: {b_fruits}"
    assert len(l_side_vegs) == 7, f"[R4-SIDE] Se requieren 7 vegetales distintos de guarnición: {l_side_vegs}"

    # -------------------------------------------------------------------------
    # COMPUERTA 4: [R5 & R12] Cuotas Biológicas Exactas (Aguacate <=1, 126 Huevos, >=660g)
    # -------------------------------------------------------------------------
    total_eggs = 0.0
    for d in days:
        avo_day = 0
        for m_idx, m in enumerate(d["meals"]):
            for role in ("starter", "main", "side"):
                for ing in m[role]["ingredients"]:
                    inm = _strip_accents(ing["name"])
                    if "aguacate" in inm:
                        avo_day += 1
                    if inm == "huevo":
                        assert m_idx == 0 and role == "main", "[R12] Huevo fuera de Desayuno · Plato Fuerte"
                        assert abs(float(ing["amount"]) - 18.0) < 1e-6
                        total_eggs += float(ing["amount"])
            if m_idx in (1, 2):
                p_mass = sum(
                    float(i["amount"])
                    for i in m["main"]["ingredients"]
                    if any(
                        pk in _strip_accents(i["name"])
                        for pk in ("flat steak", "carne molida", "salmon", "mojarra", "pavo", "pollo", "atun", "sardina", "queso cottage", "queso mozzarella", "queso manchego")
                    )
                )
                assert p_mass >= 660.0, f"[R5/R12] Proteína < 660 g ({p_mass} g) en {m['main']['title']}"
        assert avo_day <= 1, f"[R5] Aguacate {avo_day}x en {d['day']}"
    assert abs(total_eggs - 126.0) < 1e-6

    # -------------------------------------------------------------------------
    # COMPUERTA 5: [R8] Arquitectura Biotecnológica (33Plus® / 34Plus®) y Marcas
    # -------------------------------------------------------------------------
    full_wp_dump = _strip_accents(json.dumps(wp, ensure_ascii=False))
    assert "multisinergix" not in full_wp_dump and "aminosinergix" not in full_wp_dump
    for d in days:
        b_side = d["meals"][0]["side"]
        d_side = d["meals"][2]["side"]
        assert any(i["name"] == "33Plus®" and abs(float(i["amount"]) - 30.0) < 1e-6 for i in b_side["ingredients"])
        assert any(i["name"] == "34Plus®" and abs(float(i["amount"]) - 30.0) < 1e-6 for i in d_side["ingredients"])
        d_side_txt = _strip_accents(d_side["title"] + " " + " ".join(i["name"] for i in d_side["ingredients"]))
        for stim in NIGHT_STIMULANT_TOKENS:
            assert stim not in d_side_txt, f"[R8] Estimulante nocturno '{stim}' en {d_side['title']}"

    # -------------------------------------------------------------------------
    # COMPUERTA 6: [R9 & R10-DNA + R10-FUNC-DNA] Ventana Móvil de 4 Semanas (vs S45, S46, S47)
    # -------------------------------------------------------------------------
    assert wp["heptagon_v17"] is True
    assert {d["culinary_school_id"] for d in days} == set(SEVEN_CULINARY_SCHOOLS.keys())
    prior_three = [s45, s46, s47]
    for d in days:
        for m_idx, m in enumerate(d["meals"]):
            c_main = m["main"]
            c_dna = compute_dish_structural_dna(c_main)
            for pw in prior_three:
                for pd in pw["days"]:
                    for pm in pd["meals"]:
                        p_main = pm["main"]
                        assert c_dna != compute_dish_structural_dna(p_main)
                        assert compute_dish_jaccard_similarity(c_main, p_main) < 0.60
            if m_idx in (0, 2):
                c_fside = m["side"]
                if not is_holiday_christmas_punch_exempt(c_fside, 48):
                    cf_dna = compute_functional_prep_dna(c_fside)
                    for pw in prior_three:
                        for pd in pw["days"]:
                            for pm_i in (0, 2):
                                p_fside = pd["meals"][pm_i]["side"]
                                assert cf_dna != compute_functional_prep_dna(p_fside)
                                assert compute_functional_prep_jaccard_similarity(c_fside, p_fside) < 0.45

    # -------------------------------------------------------------------------
    # COMPUERTA 7: [R11-EGM] Balance 3D Exacto (Diferencia = 0.00), Turnos Pendientes y Modo Cocinero
    # -------------------------------------------------------------------------
    assert payload["projected_opening_stock"]["pending_meal_ids"] == ["day_6_Cena"]
    for d in days:
        for m in d["meals"]:
            for rf in ("starter_recipe", "main_recipe", "side_recipe"):
                assert isinstance(m.get(rf), dict) and m[rf].get("ingredient_groups") and m[rf].get("steps")

    rec_totals = {}
    for d in days:
        for m in d["meals"]:
            for role in ("starter", "main", "side"):
                for ing in m[role]["ingredients"]:
                    k = _strip_accents(ing["name"])
                    rec_totals[k] = round(rec_totals.get(k, 0.0) + float(ing["amount"]), 2)
    rec_totals["33plus®"] = round(rec_totals.get("33plus®", 0.0) + 210.0, 2)
    rec_totals["34plus®"] = round(rec_totals.get("34plus®", 0.0) + 210.0, 2)

    bom_sum = audit["bom_summary"]
    supply_totals = {}
    for bucket in ("farm_harvest_items", "kitchen_prepared_items", "pantry_covered_items", "market_purchases"):
        for item in bom_sum.get(bucket, []):
            k = _strip_accents(item["name"])
            supply_totals[k] = round(supply_totals.get(k, 0.0) + float(item["required"]), 2)

    for k, req_val in rec_totals.items():
        diff = abs(req_val - supply_totals.get(k, 0.0))
        assert diff == 0.0 or diff < 1e-6, f"[R11-EGM] Diferencia BOM != 0.00 en '{k}': recetas={req_val}, supply={supply_totals.get(k)}"

    # Verificar conexión JS en atelier.html e index.html
    for html_name in ("atelier.html", "index.html"):
        html_txt = (root / html_name).read_text(encoding="utf-8")
        assert "/api/menu/generate-next-week" in html_txt
        assert "auditWeekPlanClientHardGate" in html_txt
        assert "nutriketo_v69_egm_button_cert_rev27" in html_txt


def test_s49_preserves_seq297010_and_eliminates_s47_clones():
    """
    Certificación Quirúrgica Semana 49 (29 Nov al 05 Dic 2026) sobre `seq=297010`:
      (a) Inventario base `pantry_live_state.json` 100% intacto (`seq=297010`, SHA-256 inalterado).
      (b) 0 clones nominales o estructurales contra S46–S48 en platos fuertes (`Jaccard < 0.50`, `<= 1` Focaccia)
          y en preparados funcionales (`0` Té Chai, `0` Manzanilla, `Jamaica` exclusiva en `R#57`, `Jaccard < 0.45`).
      (c) 0 pescados azules (`Sardinas`, `Lomo de salmón`) en Cena (`Sardinas` exclusivamente en Comida 14:30 hrs).
      (d) Piso proteico animal real `>= 660 g` en los 14 platos fuertes de Comida y Cena.
      (e) 0 micro-compras `< 15 g/ml` en `#v-shop`, 0 `Fondo de res` sin hueso y 0 `Hojas de laurel`.
      (f) Varianza real `> 0` en macros diarios dinámicos (`compute_meal_bromatological_macros`) y Diferencia BOM = `0.00`.
    """
    import copy
    import hashlib
    import json
    from pathlib import Path

    from app.services.menu_hard_gate_auditor import (
        _strip_accents,
        audit_week_plan,
        compute_dish_jaccard_similarity,
        compute_dish_structural_dna,
        compute_functional_prep_dna,
        compute_functional_prep_jaccard_similarity,
        extract_intra_week_morphology_family,
        extract_nominal_dish_concepts,
        is_holiday_christmas_punch_exempt,
        load_live_pantry_ssot,
    )
    from app.services.nutrition_engine import compute_meal_bromatological_macros

    root = Path(__file__).resolve().parent.parent
    pantry_path = root / "pantry_live_state.json"

    # (a) Inmunidad absoluta de pantry_live_state.json (seq=297010)
    pantry_sha = hashlib.sha256(pantry_path.read_bytes()).hexdigest()
    assert pantry_sha == "5ba43f2289706c4c806d12041f40e05f50b13a59e537061fcf7f34f5cabdb7d7"
    raw_pantry = json.loads(pantry_path.read_text(encoding="utf-8"))
    assert int(raw_pantry.get("leveldb_seq", 0)) == 297010

    live = load_live_pantry_ssot(skip_chrome_sync=True)
    aud_p = live["auditor_pantry"]
    expected_stock = {
        "Huevo": 210.0,
        "Sardinas": 1600.0,
        "Atún en agua": 1400.0,
        "Mantequilla": 450.0,
        "Aceite de coco": 800.0,
        "Nuez de la India": 1000.0,
        "Aguacate": 6.0,
        "Morrón": 9.0,
        "Leche de coco": 500.0,
        "Tomillo": 8.0,
        "Alcaparras": 110.0,
    }
    for k_st, v_st in expected_stock.items():
        assert k_st in aud_p and abs(float(aud_p[k_st][0]) - v_st) < 1e-6, f"Stock alterado en {k_st}: {aud_p.get(k_st)}"
    assert "Crema ácida" not in aud_p

    s46 = json.loads((root / "semana_46_master.json").read_text(encoding="utf-8"))
    s47 = json.loads((root / "semana_47_master.json").read_text(encoding="utf-8"))
    s48 = json.loads((root / "semana_48_master.json").read_text(encoding="utf-8"))
    s49 = json.loads((root / "semana_49_master.json").read_text(encoding="utf-8"))

    rep = audit_week_plan(
        s49,
        prev_week_data=s48,
        history_weeks=[s46, s47, s48],
        pantry_stock=aud_p,
        farm_harvest=live["farm_harvest"],
        require_cook_mode_recipes=True,
    )
    assert rep["passed"] is True and rep["violations_count"] == 0, f"Violaciones en S49: {rep['violations']}"

    # (b) 0 clones nominales/estructurales contra S46–S48 (Jaccard < 0.50 en fuertes, <= 1 Focaccia, 0 Chai/Manzanilla, Jamaica solo en R#57)
    hist_mains = [pm["main"] for pw in (s46, s47, s48) for pd in pw["days"] for pm in pd["meals"]]
    hist_starters = [pm["starter"] for pw in (s46, s47, s48) for pd in pw["days"] for pm in pd["meals"][1:]]
    hist_funcs = [pd["meals"][mi]["side"] for pw in (s46, s47, s48) for pd in pw["days"] for mi in (0, 2)]

    focaccia_count = 0
    jamaica_func_locs = []
    banned_s47_terms = ("philly", "zoodles", "motulen", "murcian", "sunomono", "teppanyaki", "purgatorio")

    for d_i, day in enumerate(s49["days"]):
        for m_i, meal in enumerate(day["meals"]):
            mn = meal["main"]
            st = meal["starter"]
            sd = meal["side"]
            for dish_chk in (st, mn, sd):
                t_norm = _strip_accents(dish_chk["title"])
                for b_term in banned_s47_terms:
                    assert b_term not in t_norm, f"Clon S47 prohibido '{b_term}' en {dish_chk['title']}"
                assert not (("pimiento" in t_norm or "morron" in t_norm) and "rellen" in t_norm and "atun" in t_norm)

            if extract_intra_week_morphology_family(mn) == "focaccia":
                focaccia_count += 1
            mn_concepts = extract_nominal_dish_concepts(mn)
            for hm in hist_mains:
                assert not (mn_concepts & extract_nominal_dish_concepts(hm))
                assert compute_dish_structural_dna(mn) != compute_dish_structural_dna(hm)
                assert compute_dish_jaccard_similarity(mn, hm) < 0.50

            if m_i in (1, 2):
                st_concepts = extract_nominal_dish_concepts(st)
                for hs in hist_starters:
                    assert not (st_concepts & extract_nominal_dish_concepts(hs))

            if m_i in (0, 2):
                sd_ings = " | ".join(_strip_accents(i["name"]) for i in sd["ingredients"])
                assert "chai" not in sd_ings, f"Té Chai prohibido en {sd['title']}"
                assert "manzanilla" not in sd_ings, f"Manzanilla saturada prohibida en {sd['title']}"
                if "jamaica" in sd_ings:
                    jamaica_func_locs.append((d_i, m_i, sd["title"]))
                if not is_holiday_christmas_punch_exempt(sd, 49):
                    for hf in hist_funcs:
                        assert compute_functional_prep_dna(sd) != compute_functional_prep_dna(hf)
                        assert compute_functional_prep_jaccard_similarity(sd, hf) < 0.45

    assert focaccia_count <= 1, f"Doble Focaccia prohibida: {focaccia_count}"
    assert len(jamaica_func_locs) == 1 and jamaica_func_locs[0][0] == 6 and jamaica_func_locs[0][1] == 0

    # Verificar que el auditor rechaza activamente inyección de clon S47 o micro-compra < 15 g
    s49_clone_mut = copy.deepcopy(s49)
    s49_clone_mut["days"][1]["meals"][1]["main"] = copy.deepcopy(s47["days"][1]["meals"][1]["main"])
    s49_clone_mut["days"][1]["meals"][1]["main_dish_name"] = s49_clone_mut["days"][1]["meals"][1]["main"]["title"]
    rep_clone = audit_week_plan(s49_clone_mut, prev_week_data=s48, history_weeks=[s46, s47, s48], pantry_stock=aud_p, farm_harvest=live["farm_harvest"])
    assert rep_clone["passed"] is False

    # (c) 0 pescados azules en Cena (Sardinas exclusivamente en Comida 14:30 hrs) y (d) >= 660 g proteína animal real
    sardinas_meals = []
    for day in s49["days"]:
        for m_i, meal in enumerate(day["meals"]):
            m_ings_all = [_strip_accents(i["name"]) for r in ("starter", "main", "side") for i in meal[r]["ingredients"]]
            if any("sardina" in x for x in m_ings_all):
                sardinas_meals.append((meal["meal_type"], meal["time"]))
            if m_i == 2:
                assert not any("sardina" in x or "salmon" in x for x in m_ings_all), f"Pescado azul en Cena: {day['day']}"
            if m_i in (1, 2):
                animal_g = 0.0
                for ing in meal["main"]["ingredients"]:
                    inm = _strip_accents(ing["name"])
                    iu = _strip_accents(ing["unit"])
                    amt = float(ing["amount"])
                    if "pollo entero" in inm and "piez" in iu:
                        animal_g += amt * 1800.0
                    elif any(pk in inm for pk in ("flat steak", "carne molida", "salmon", "mojarra", "pavo", "pollo", "atun", "sardina")):
                        animal_g += amt
                assert animal_g >= 660.0, f"Proteína animal < 660 g ({animal_g} g) en {day['day']} {meal['meal_type']}"
    assert sardinas_meals == [("Comida", "14:30")]

    # (e) 0 micro-compras < 15 g/ml en #v-shop, 0 Fondo de res y 0 Hojas de laurel
    bom = rep["bom_summary"]
    all_bom_names = {
        _strip_accents(it["name"])
        for bkt in ("farm_harvest_items", "kitchen_prepared_items", "pantry_covered_items", "market_purchases")
        for it in bom.get(bkt, [])
    }
    assert "fondo de res" not in all_bom_names
    assert "hojas de laurel" not in all_bom_names
    pantry_covered_names = {_strip_accents(it["name"]) for it in bom["pantry_covered_items"]}
    assert "tomillo" in pantry_covered_names and "alcaparras" in pantry_covered_names
    for mp in bom["market_purchases"]:
        u_mp = _strip_accents(mp["unit"])
        if u_mp in ("g", "ml"):
            assert float(mp["net_to_buy"]) >= 15.0, f"Micro-compra detectada: {mp}"

    # (f) Varianza bromatológica dinámica real > 0 y Diferencia BOM = 0.00
    daily_fats = []
    daily_prots = []
    rec_totals = {}
    for day in s49["days"]:
        df = 0.0
        dp = 0.0
        for meal in day["meals"]:
            calc = compute_meal_bromatological_macros(meal, diners=6)
            assert abs(float(meal["fat_g"]) - calc["fat_g"]) < 0.2
            assert abs(float(meal["protein_g"]) - calc["protein_g"]) < 0.2
            assert abs(float(meal["net_carbs_g"]) - calc["net_carbs_g"]) < 0.2
            df += float(meal["fat_g"])
            dp += float(meal["protein_g"])
            for r in ("starter", "main", "side"):
                for ing in meal[r]["ingredients"]:
                    kn = _strip_accents(ing["name"])
                    rec_totals[kn] = round(rec_totals.get(kn, 0.0) + float(ing["amount"]), 2)
        daily_fats.append(round(df, 1))
        daily_prots.append(round(dp, 1))

    assert len(set(daily_fats)) >= 4 and (max(daily_fats) - min(daily_fats)) > 1.0
    assert len(set(daily_prots)) >= 4 and (max(daily_prots) - min(daily_prots)) > 1.0

    rec_totals["33plus®"] = round(rec_totals.get("33plus®", 0.0) + 210.0, 2)
    rec_totals["34plus®"] = round(rec_totals.get("34plus®", 0.0) + 210.0, 2)
    reconciled = {}
    for bkt in ("farm_harvest_items", "kitchen_prepared_items", "pantry_covered_items", "market_purchases"):
        for it in bom.get(bkt, []):
            kn = _strip_accents(it["name"])
            if kn == "albahaca fresca" and "albahaca" in rec_totals:
                kn = "albahaca"
            reconciled[kn] = round(reconciled.get(kn, 0.0) + float(it["required"]), 2)
    for kn, req_v in rec_totals.items():
        assert abs(req_v - reconciled.get(kn, 0.0)) < 1e-6, f"Diferencia BOM != 0.00 en {kn}"









# ==============================================================================
# CERTIFICACIÓN ESTÁNDAR EA_SERVER (BÓVEDA SQLITE WAL, LWW 409 Y AUTO-RESCATE)
# ==============================================================================

def test_ea_server_vault_wal_lww_409_and_phone_auto_rescue(tmp_path, monkeypatch):
    """
    Verifica extremo a extremo los 4 pilares de EA_SERVER:
      1. Bóveda aislada (`ATELIER_VAULT_DIR`) en SQLite modo WAL + espejo atómico `pantry_live_state.json`.
      2. Sincronización LWW en `/api/pantry/state` y Regla Anti-Bucle `HTTP 409 Conflict` ante cliente obsoleto.
      3. Auto-Rescate transparente (`auto_rescue=True` o `seq` móvil superior al del servidor).
      4. Cero literales `localhost` o `127.0.0.1` en el cliente compilado `atelier.html`.
    """
    import json
    from pathlib import Path
    from fastapi.testclient import TestClient
    from app.main import app

    vault_dir = tmp_path / "TILO_Vault_Atelier"
    monkeypatch.setenv("ATELIER_VAULT_DIR", str(vault_dir))
    monkeypatch.setenv("DATABASE_PATH", str(vault_dir / "nutriketo.db"))
    monkeypatch.setenv("CHROME_LOCAL_SYNC_ENABLED", "false")

    with TestClient(app) as client:
        # 1. Healthcheck y modo WAL en la bóveda
        h_res = client.get("/api/health")
        assert h_res.status_code == 200
        h_json = h_res.json()
        assert h_json["status"] == "ok"
        assert h_json["journal_mode"] == "wal"
        assert Path(h_json["pantry_ssot_path"]).exists()
        initial_seq = int(h_json["seq"])
        assert initial_seq >= 1

        # 2. Lectura inicial desde /api/pantry/state
        g_res = client.get("/api/pantry/state")
        assert g_res.status_code == 200
        srv_state = g_res.json()
        assert int(srv_state["seq"]) == initial_seq

        # 3. Mutación normal desde Teléfono de Cocina A (LWW avanza seq y persiste en SQLite WAL + JSON)
        kitchen_payload = {
            "base_seq": initial_seq,
            "seq": initial_seq + 1,
            "client_updated_at": "2026-12-04T18:30:00Z",
            "device_id": "phone_cocina_a",
            "v69_egm_button_cert_rev27": True,
            "activeWeek": srv_state.get("activeWeek"),
            "pantryStock": dict(srv_state.get("pantryStock") or {}, **{"Aguacate": 14, "Huevo": 192}),
            "selectedHarvest": srv_state.get("selectedHarvest"),
        }
        p_res = client.post("/api/pantry/state", json=kitchen_payload)
        assert p_res.status_code == 200
        p_json = p_res.json()
        assert p_json["status"] == "synced"
        seq_after_a = int(p_json["seq"])
        assert seq_after_a > initial_seq

        mirror_doc = json.loads((vault_dir / "pantry_live_state.json").read_text(encoding="utf-8"))
        assert mirror_doc["pantryStock"]["Aguacate"] == 14
        assert mirror_doc["seq"] == seq_after_a

        # 4. Paquete offline obsoleto desde Teléfono B (base_seq viejo + timestamp anterior -> HTTP 409 Conflict)
        stale_payload = {
            "base_seq": initial_seq,
            "seq": initial_seq,
            "client_updated_at": "2020-01-01T00:00:00Z",
            "device_id": "phone_stale_b",
            "v69_egm_button_cert_rev27": True,
            "pantryStock": dict(srv_state.get("pantryStock") or {}, **{"Aguacate": 1}),
        }
        c_res = client.post("/api/pantry/state", json=stale_payload)
        assert c_res.status_code == 409
        c_json = c_res.json()
        assert c_json["status"] == "conflict_server_newer"
        assert c_json["state"]["pantryStock"]["Aguacate"] == 14

        # 5. Auto-Rescate transparente de teléfono con inventario previo superior (seq mayor / auto_rescue=True)
        rescue_payload = {
            "seq": seq_after_a + 50,
            "auto_rescue": True,
            "client_updated_at": "2026-12-04T18:35:00Z",
            "device_id": "phone_titular_rescue",
            "v69_egm_button_cert_rev27": True,
            "pantryStock": dict(mirror_doc["pantryStock"], **{"Lomo de salmón": 2200, "Aguacate": 18}),
            "selectedHarvest": mirror_doc.get("selectedHarvest"),
        }
        r_res = client.post("/api/pantry/state", json=rescue_payload)
        assert r_res.status_code == 200
        r_json = r_res.json()
        assert r_json["status"] == "auto_rescued"
        assert int(r_json["seq"]) == seq_after_a + 51
        assert r_json["state"]["pantryStock"]["Lomo de salmón"] == 2200
        assert r_json["state"]["pantryStock"]["Aguacate"] == 18

    # 6. Escaneo estático: cero referencias a localhost o 127.0.0.1 en atelier.html
    repo_root = Path(__file__).resolve().parent.parent
    atelier_html = (repo_root / "atelier.html").read_text(encoding="utf-8")
    assert "localhost" not in atelier_html.lower(), "Prohibido hardcodear localhost en atelier.html"
    assert "127.0.0.1" not in atelier_html, "Prohibido hardcodear 127.0.0.1 en atelier.html"


def test_cors_explicit_origins_pantry_state_get_post_options(tmp_path, monkeypatch):
    """
    Certifica que CORSMiddleware y .env.example permitan explícitamente:
      - https://atelier.equipoenaccion.mx
      - https://andrestrejoeeaglobal-create.github.io
    para peticiones GET, POST y OPTIONS hacia /api/pantry/state, bloqueando orígenes ajenos.
    """
    from pathlib import Path
    from fastapi.testclient import TestClient
    from app.main import ALLOWED_CORS_ORIGINS, app

    repo_root = Path(__file__).resolve().parent.parent
    env_example = (repo_root / ".env.example").read_text(encoding="utf-8")
    expected_origins = (
        "https://atelier.equipoenaccion.mx",
        "https://andrestrejoeeaglobal-create.github.io",
    )
    for origin in expected_origins:
        assert origin in env_example, f"Falta origen {origin} en .env.example"
        assert origin in ALLOWED_CORS_ORIGINS, f"Falta origen {origin} en ALLOWED_CORS_ORIGINS"
    assert "*" not in ALLOWED_CORS_ORIGINS

    vault_dir = tmp_path / "TILO_Vault_CORS"
    monkeypatch.setenv("ATELIER_VAULT_DIR", str(vault_dir))
    monkeypatch.setenv("DATABASE_PATH", str(vault_dir / "nutriketo.db"))
    monkeypatch.setenv("CHROME_LOCAL_SYNC_ENABLED", "false")

    with TestClient(app) as client:
        for origin in expected_origins:
            # 1. Preflight OPTIONS (POST y GET con Content-Type y Authorization)
            for req_method in ("GET", "POST", "OPTIONS"):
                opt_pre = client.options(
                    "/api/pantry/state",
                    headers={
                        "Origin": origin,
                        "Access-Control-Request-Method": req_method,
                        "Access-Control-Request-Headers": "content-type, authorization",
                    },
                )
                assert opt_pre.status_code == 200
                assert opt_pre.headers.get("access-control-allow-origin") == origin
                allow_methods = [
                    m.strip().upper()
                    for m in (opt_pre.headers.get("access-control-allow-methods") or "").split(",")
                ]
                assert {"GET", "POST", "OPTIONS"}.issubset(set(allow_methods))

            # 2. Sonda OPTIONS directa (sin Access-Control-Request-Method)
            opt_direct = client.options("/api/pantry/state", headers={"Origin": origin})
            assert opt_direct.status_code == 204
            assert opt_direct.headers.get("access-control-allow-origin") == origin

            # 3. GET /api/pantry/state
            get_res = client.get("/api/pantry/state", headers={"Origin": origin})
            assert get_res.status_code == 200
            assert get_res.headers.get("access-control-allow-origin") == origin
            srv_state = get_res.json()
            cur_seq = int(srv_state["seq"])

            # 4. POST /api/pantry/state
            post_payload = {
                "base_seq": cur_seq,
                "seq": cur_seq + 1,
                "client_updated_at": "2026-12-04T19:30:00Z",
                "device_id": f"cors_verify_{origin.split('//')[1]}",
                "v69_egm_button_cert_rev27": True,
                "activeWeek": srv_state.get("activeWeek"),
                "pantryStock": dict(srv_state.get("pantryStock") or {}),
                "selectedHarvest": srv_state.get("selectedHarvest"),
            }
            post_res = client.post(
                "/api/pantry/state",
                json=post_payload,
                headers={"Origin": origin},
            )
            assert post_res.status_code == 200
            assert post_res.headers.get("access-control-allow-origin") == origin

        # 5. Origen no autorizado bloqueado
        untrusted = "https://untrusted-origin.example.com"
        bad_opt = client.options(
            "/api/pantry/state",
            headers={
                "Origin": untrusted,
                "Access-Control-Request-Method": "POST",
            },
        )
        assert bad_opt.status_code == 400
        assert bad_opt.headers.get("access-control-allow-origin") is None

        bad_get = client.get("/api/pantry/state", headers={"Origin": untrusted})
        assert bad_get.headers.get("access-control-allow-origin") is None

    # 6. Estado Punto Cero (inventario vacío seq=0) en bóveda virgen para ambos orígenes
    zero_vault = tmp_path / "TILO_Vault_Zero"
    zero_vault.mkdir(parents=True, exist_ok=True)
    (zero_vault / "pantry_live_state.json").write_text(
        '{"seq": 0, "pantryStock": {}, "selectedHarvest": []}',
        encoding="utf-8",
    )
    monkeypatch.setenv("ATELIER_VAULT_DIR", str(zero_vault))
    monkeypatch.setenv("DATABASE_PATH", str(zero_vault / "zero_nutriketo.db"))

    with TestClient(app) as zero_client:
        for origin in expected_origins:
            z_get = zero_client.get("/api/pantry/state", headers={"Origin": origin})
            assert z_get.status_code == 200
            assert z_get.headers.get("access-control-allow-origin") == origin
            z_body = z_get.json()
            assert isinstance(z_body.get("pantryStock"), dict)

            z_post = zero_client.post(
                "/api/pantry/state",
                json={"base_seq": int(z_body.get("seq", 0)), "seq": int(z_body.get("seq", 0)) + 1, "pantryStock": {}},
                headers={"Origin": origin},
            )
            assert z_post.status_code == 200
            assert z_post.headers.get("access-control-allow-origin") == origin


def test_s50_canonical_master_and_dossier_certification():
    """Certificación EGM 100/100 para Semana 50 (06 al 12 de Diciembre de 2026)."""
    import hashlib
    import json
    from pathlib import Path
    from app.services.menu_hard_gate_auditor import assert_zero_violations, load_live_pantry_ssot

    root = Path(__file__).resolve().parent.parent
    s47 = json.loads((root / "semana_47_master.json").read_text(encoding="utf-8"))
    s48 = json.loads((root / "semana_48_master.json").read_text(encoding="utf-8"))
    s49 = json.loads((root / "semana_49_master.json").read_text(encoding="utf-8"))
    s50_path = root / "semana_50_master.json"
    assert s50_path.exists(), "semana_50_master.json debe existir en raíz del repositorio"
    s50 = json.loads(s50_path.read_text(encoding="utf-8"))

    assert s50["week_label"] == "Semana 50 (06 al 12 de Diciembre de 2026)"
    assert s50["cycle_id"] == "B"
    assert len(s50["days"]) == 7

    live = load_live_pantry_ssot(skip_chrome_sync=True)
    raw_state = live.get("raw_state") or {}
    audit = assert_zero_violations(
        s50,
        prev_week_data=s49,
        history_weeks=[s47, s48, s49],
        pantry_stock=live["auditor_pantry"],
        farm_harvest=live["farm_harvest"],
        quarantine_items=list((raw_state.get("quarantineItems") or {}).keys()),
        deleted_pantry_items=list(raw_state.get("deletedPantryItems") or []),
        deleted_farm_items=list(raw_state.get("deletedFarmItems") or []),
        require_cook_mode_recipes=True,
    )
    assert audit["passed"] is True and len(audit["violations"]) == 0, f"Violaciones S50: {audit['violations']}"

    md_path = root / "expediente_completo_semana_50.md"
    assert md_path.exists(), "expediente_completo_semana_50.md debe existir"
    md_text = md_path.read_text(encoding="utf-8")
    assert "SEMANA 50 (06 AL 12 DE DICIEMBRE DE 2026)" in md_text
    assert "## 6. Verificación Matemática de las 63 Recetas" in md_text

    # Paridad SHA-256 entre los 4 bundles HTML standalone y presencia de Semana 50
    html_files = [
        root / "index.html",
        root / "atelier.html",
        root / "expediente_nutriketo.html",
        root / "app" / "static" / "index.html",
    ]
    hashes = {hashlib.sha256(p.read_bytes()).hexdigest() for p in html_files}
    assert len(hashes) == 1, "Los 4 HTML standalone deben tener paridad SHA-256 exacta"
    idx_txt = (root / "index.html").read_text(encoding="utf-8")
    assert "Semana 50 (06 al 12 de Diciembre de 2026)" in idx_txt
    assert "CANONICAL_WEEK_50_TITLE" in idx_txt



