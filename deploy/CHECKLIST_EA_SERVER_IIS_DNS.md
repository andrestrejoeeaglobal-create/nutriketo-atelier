# Checklist Institucional de Publicación en `EA_SERVER` (Windows Server 2019)
**Proyecto:** Atelier Gastronómico T.I.L.O. · Equipo en Acción®  
**Arquitectura:** `IIS Reverse Proxy (AlwaysRunning)` -> `Caddy (:8402)` -> `NSSM FastAPI/Uvicorn (127.0.0.1:8002)` -> `Bóveda C:\TILO\Vaults\Atelier\ (SQLite WAL + pantry_live_state.json)`

---

## 1. DNS y Certificado TLS (`equipoenaccion.mx`)
- [ ] Crear registro DNS `A` (o `CNAME`) para el subdominio (ej. `atelier.equipoenaccion.mx`) apuntando a la IP pública de `EA_SERVER`.
- [ ] Verificar propagación DNS:
  ```powershell
  Resolve-DnsName atelier.equipoenaccion.mx
  ```
- [ ] Vincular el certificado SSL/TLS vigente de `*.equipoenaccion.mx` (o emitir con `win-acme` / Caddy) en el binding `:443` del sitio IIS con **SNI habilitado**.

---

## 2. Clonación y Servicio Nativo NSSM (`127.0.0.1:8002`)
- [ ] Abrir PowerShell **como Administrador** en `EA_SERVER` y clonar el repositorio limpio:
  ```powershell
  New-Item -ItemType Directory -Force -Path C:\TILO\Apps | Out-Null
  Set-Location C:\TILO\Apps
  git clone https://github.com/andrestrejoeeaglobal-create/nutriketo-atelier.git Atelier
  Set-Location C:\TILO\Apps\Atelier
  ```
- [ ] Revisar `.env.example` (el instalador copia automáticamente `.env` si no existe, apuntando a `C:\TILO\Vaults\Atelier` y `127.0.0.1:8002`).
- [ ] Ejecutar el instalador idempotente del servicio NSSM (`Python 3.12`):
  ```powershell
  .\deploy\Install-AtelierNssmService.ps1
  ```
- [ ] Confirmar que `http://127.0.0.1:8002/api/health` responde `"status": "ok"` y `"journal_mode": "wal"`, y que en `C:\TILO\Vaults\Atelier\` existen `nutriketo.db`, `nutriketo.db-wal` y `pantry_live_state.json`.

---

## 3. Proxy Interno Caddy (`:8402`) e IIS Reverse Proxy (`AlwaysRunning`)
- [ ] Incorporar el bloque [deploy/Caddyfile.atelier](./Caddyfile.atelier) al `Caddyfile` de `EA_SERVER` y recargar Caddy; verificar `http://127.0.0.1:8402/api/health`.
- [ ] Confirmar en **IIS Manager -> Server -> Application Request Routing Cache -> Server Proxy Settings** que **Enable proxy** está marcado.
- [ ] Ejecutar el script de provisión IIS (configura Application Pool sin código administrado, `Start Mode = AlwaysRunning`, `Idle Time-out = 0`, `Preload Enabled = True` y `web.config` hacia `127.0.0.1:8402`):
  ```powershell
  .\deploy\Configure-AtelierIIS.ps1 -HostHeader "atelier.equipoenaccion.mx"
  ```
- [ ] Asociar en IIS el binding `https` (`443`, SNI `atelier.equipoenaccion.mx`) con el certificado TLS institucional.

---

## 4. Integración a `TILO-Nightly-Vault-Backup` (`02:00 AM` en `C:` y `D:`)
- [ ] Registrar (o anexar a la tarea existente) el respaldo caliente `SQLite WAL` + `SHA-256` en `C:\TILO\Backups\Atelier\` y `D:\TILO\Backups\Atelier\`:
  ```powershell
  .\deploy\Register-TiloNightlyVaultBackup.ps1
  ```
- [ ] Ejecutar una corrida manual de verificación inmediata:
  ```powershell
  .\deploy\Invoke-TiloVaultBackup.ps1
  ```
- [ ] Comprobar que se creó la carpeta con sello de tiempo y `SHA256SUMS.txt` tanto en `C:\TILO\Backups\Atelier\` como en `D:\TILO\Backups\Atelier\`.

---

## 5. Verificación Operativa PC-Móvil y Auto-Rescate del Teléfono Actual
- [ ] Abrir `https://atelier.equipoenaccion.mx` desde la PC y desde cualquier teléfono de cocina: confirmar carga inmediata y `GET /api/pantry/state` en `200 OK`.
- [ ] **Para absorber automáticamente los cambios que quedaron guardados hoy en el navegador del teléfono anterior (sin exportar archivos JSON):**
  - Si el teléfono tenía la sesión en el mismo dominio, basta con abrir `https://atelier.equipoenaccion.mx` (el cliente detecta el inventario previo y ejecuta `POST /api/pantry/state` con `auto_rescue: true`).
  - Si el teléfono guardó los cambios bajo el marcador anterior de `github.io`, abrir **una sola vez** en ese mismo teléfono:
    `https://andrestrejoeeaglobal-create.github.io/nutriketo-atelier/atelier.html?ea_server=https://atelier.equipoenaccion.mx`
    *(el cliente puentea automáticamente su `localStorage` hacia `EA_SERVER` vía `POST /api/pantry/state` y muestra el aviso de rescate completado; a partir de ese instante todos usan directamente `https://atelier.equipoenaccion.mx`).*
