# Atelier Gastronómico T.I.L.O. — Estándar Institucional `EA_SERVER`

Plataforma omnicanal de planificación cetogénica clínica, comandas en **Modo Cocinero**, control tridimensional de alacena y cosecha (**Granja El Herami**) para **Equipo en Acción®**.

---

## Arquitectura en `EA_SERVER` (Windows Server 2019)

* **Backend API:** `FastAPI + Uvicorn` (`Python 3.12`) gestionado como servicio nativo Windows mediante **NSSM** (`TILO-Atelier-API`) en `127.0.0.1:8002`.
* **Capa de Proxy:** **Caddy** en `:8402` + **IIS Reverse Proxy** (`Application Pool = AlwaysRunning`, `Idle Time-out = 0`) expuesto bajo subdominio institucional en `equipoenaccion.mx`.
* **Bóveda Transaccional SSOT:** `C:\TILO\Vaults\Atelier\` con **SQLite en modo `WAL`** (`nutriketo.db`, tabla `ssot_vault_state` + bitácora `ssot_vault_revisions`) y espejo atómico `pantry_live_state.json`.
* **Respaldo Nocturno (`02:00 AM`):** Integrado a `TILO-Nightly-Vault-Backup` hacia `C:\TILO\Backups\Atelier\` y `D:\TILO\Backups\Atelier\` usando `sqlite3.Connection.backup()` en caliente y manifiesto `SHA-256`.
* **Sincronización Automática PC-Móvil (`RULE-2026-CROSS-DEVICE-MIRROR-001`):**
  * Rutas `100 %` relativas (`/api/pantry/state`, `/api/menu/generate-next-week`, `/api/health`) — cero URLs `localhost` quemadas.
  * Cola local `Offline-First` (`syncPending`), banner `CloudOff` (`#FFCC00` / `#0F172A`), reconexión automática (`online`, `visibilitychange`, `focus`), resolución **Last-Write-Wins** (`seq` / `updated_at` UTC) con Regla Anti-Bucle `HTTP 409 Conflict` y **Auto-Rescate transparente** de dispositivos con inventario local previo.

---

## Estructura de Despliegue

| Archivo | Propósito |
|---|---|
| `.env.example` | Plantilla de variables de entorno para `EA_SERVER` (`127.0.0.1:8002` y `C:\TILO\Vaults\Atelier`) |
| `deploy/Install-AtelierNssmService.ps1` | Instalador idempotente del entorno `.venv` (`Python 3.12`), Bóveda y servicio NSSM |
| `deploy/Caddyfile.atelier` | Configuración de proxy interno Caddy en `:8402` -> `127.0.0.1:8002` |
| `deploy/iis/web.config` | Reglas URL Rewrite + ARR e inicialización activa para IIS |
| `deploy/Configure-AtelierIIS.ps1` | Script PowerShell para crear el Application Pool `AlwaysRunning` y el sitio IIS |
| `deploy/Invoke-TiloVaultBackup.ps1` | Respaldo caliente `SQLite WAL` + espejo JSON verificado con `SHA-256` en `C:` y `D:` |
| `deploy/Register-TiloNightlyVaultBackup.ps1` | Registro/integración en la tarea programada `TILO-Nightly-Vault-Backup` (`02:00 AM`) |
| `deploy/CHECKLIST_EA_SERVER_IIS_DNS.md` | Guía paso a paso de puesta en producción DNS, TLS, IIS, Caddy, NSSM y Bóveda |

---

## Desarrollo y Verificación Local

```powershell
python -m pip install -r requirements.txt
python generate_standalone_html.py
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```
