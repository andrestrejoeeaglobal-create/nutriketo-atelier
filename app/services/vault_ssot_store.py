# -*- coding: utf-8 -*-
"""
Bóveda Transaccional SSOT — Estándar Institucional EA_SERVER (Windows Server 2019)
===================================================================================
Gestiona la persistencia atómica dual en `C:\\TILO\\Vaults\\Atelier\\` (configurable vía
`ATELIER_VAULT_DIR`):
  1. Tabla autoritativa `ssot_vault_state` + bitácora `ssot_vault_revisions` en SQLite `WAL`.
  2. Espejo automático en disco `pantry_live_state.json` escrito de forma atómica (`.tmp` + `os.replace`)
     listo para la rutina nocturna `TILO-Nightly-Vault-Backup` (02:00 AM en C: y D:).
  3. Resolución Last-Write-Wins (LWW) por `updated_at` UTC del servidor / `seq` + soporte nativo
     de `HTTP 409 Conflict` (Regla Anti-Bucle) y Auto-Rescate transparente de teléfonos con `seq` mayor.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from app.config import settings
from app.database import _db_lock, get_db, init_db
from app.logger import logger


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_iso_epoch(ts_str: Optional[str]) -> Optional[float]:
    if not ts_str or not isinstance(ts_str, str):
        return None
    clean = ts_str.strip()
    if not clean:
        return None
    try:
        if clean.endswith("Z"):
            clean = clean[:-1] + "+00:00"
        dt = datetime.fromisoformat(clean)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        return None


def _atomic_write_json(target_path: Path, data: Dict[str, Any]) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target_path.with_suffix(target_path.suffix + ".tmp")
    text = json.dumps(data, ensure_ascii=False, indent=2)
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(str(tmp_path), str(target_path))


def _compute_state_sha256(doc: Dict[str, Any]) -> str:
    payload_copy = {k: v for k, v in doc.items() if k != "sha256"}
    canonical = json.dumps(payload_copy, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def ensure_vault_initialized() -> Dict[str, Any]:
    """
    Garantiza que el directorio de bóveda, la tabla SQLite WAL `ssot_vault_state`
    y el espejo `pantry_live_state.json` existan y estén sincronizados al arrancar.
    """
    with _db_lock:
        init_db()
        ssot_path = settings.get_pantry_ssot_path()
        repo_seed_path = settings.PROJECT_ROOT / "pantry_live_state.json"

        with get_db() as conn:
            row = conn.execute("SELECT seq, updated_at, sha256_hash, state_json FROM ssot_vault_state WHERE id = 1").fetchone()
            if row is not None:
                try:
                    db_doc = json.loads(row["state_json"])
                except Exception:
                    db_doc = {}

                # Si el espejo JSON fue actualizado directamente en disco con un seq mayor (ej. migración local), absorberlo
                if ssot_path.exists():
                    try:
                        disk_doc = json.loads(ssot_path.read_text(encoding="utf-8"))
                        disk_seq = int(disk_doc.get("seq") or disk_doc.get("leveldb_seq") or 0)
                        db_seq = int(row["seq"] or 0)
                        if disk_seq > db_seq:
                            now_utc = str(disk_doc.get("updated_at") or _utc_now_iso())
                            disk_doc["seq"] = disk_seq
                            disk_doc["leveldb_seq"] = disk_seq
                            sha = _compute_state_sha256(disk_doc)
                            disk_doc["sha256"] = sha
                            conn.execute(
                                """
                                UPDATE ssot_vault_state
                                SET seq = ?, updated_at = ?, device_id = ?, sha256_hash = ?, state_json = ?
                                WHERE id = 1
                                """,
                                (disk_seq, now_utc, "disk_seed_sync", sha, json.dumps(disk_doc, ensure_ascii=False)),
                            )
                            _atomic_write_json(ssot_path, disk_doc)
                            return disk_doc
                    except Exception as exc:
                        logger.warning(f"No se pudo reconciliar espejo en disco {ssot_path}: {exc}")

                if not ssot_path.exists() and db_doc:
                    _atomic_write_json(ssot_path, db_doc)
                return db_doc

            # Primera inicialización de la Bóveda (ej. primer despliegue en C:\TILO\Vaults\Atelier\)
            seed_doc: Dict[str, Any] = {}
            if ssot_path.exists():
                try:
                    seed_doc = json.loads(ssot_path.read_text(encoding="utf-8"))
                except Exception:
                    seed_doc = {}
            if not seed_doc and repo_seed_path.exists():
                try:
                    seed_doc = json.loads(repo_seed_path.read_text(encoding="utf-8"))
                except Exception:
                    seed_doc = {}

            init_seq = max(1, int(seed_doc.get("seq") or seed_doc.get("leveldb_seq") or 1))
            now_utc = _utc_now_iso()
            seed_doc["seq"] = init_seq
            seed_doc["leveldb_seq"] = init_seq
            seed_doc.setdefault("updated_at", now_utc)
            sha = _compute_state_sha256(seed_doc)
            seed_doc["sha256"] = sha

            conn.execute(
                """
                INSERT INTO ssot_vault_state (id, seq, updated_at, client_updated_at, device_id, sha256_hash, state_json)
                VALUES (1, ?, ?, ?, ?, ?, ?)
                """,
                (init_seq, seed_doc["updated_at"], seed_doc["updated_at"], "vault_bootstrap", sha, json.dumps(seed_doc, ensure_ascii=False)),
            )
            conn.execute(
                """
                INSERT INTO ssot_vault_revisions (seq, updated_at, device_id, sync_mode, sha256_hash)
                VALUES (?, ?, ?, ?, ?)
                """,
                (init_seq, seed_doc["updated_at"], "vault_bootstrap", "bootstrap", sha),
            )
            _atomic_write_json(ssot_path, seed_doc)
            return seed_doc


def get_authoritative_ssot_state() -> Dict[str, Any]:
    return ensure_vault_initialized()


def get_vault_health_summary() -> Dict[str, Any]:
    doc = ensure_vault_initialized()
    wal_mode = "unknown"
    with get_db() as conn:
        r = conn.execute("PRAGMA journal_mode;").fetchone()
        if r:
            wal_mode = str(r[0]).lower()
    return {
        "status": "ok",
        "service": "atelier-tilo-ea-server",
        "vault_dir": str(settings.get_vault_dir()),
        "database_path": settings.get_database_path(),
        "pantry_ssot_path": str(settings.get_pantry_ssot_path()),
        "journal_mode": wal_mode,
        "seq": int(doc.get("seq") or doc.get("leveldb_seq") or 0),
        "updated_at": doc.get("updated_at"),
        "sha256": doc.get("sha256"),
        "active_week": doc.get("activeWeek"),
    }


def apply_ssot_state_mutation(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Aplica una mutación entrante desde PC o móvil con:
      - Auto-rescate transparente cuando el cliente trae `auto_rescue=True` o `incoming_seq > server_seq`.
      - Resolución Last-Write-Wins (LWW) gobernada por el servidor (`updated_at` ISO UTC + `seq` monótono).
      - Retorno `conflict=True` (para `HTTP 409 Conflict`) cuando llega un paquete offline obsoleto
        (`base_seq < server_seq` y `client_updated_at < server_updated_at`), deteniendo bucles de reintento.
    """
    from app.services.menu_hard_gate_auditor import save_live_pantry_ssot

    with _db_lock:
        current_doc = ensure_vault_initialized()
        server_seq = int(current_doc.get("seq") or current_doc.get("leveldb_seq") or 0)
        server_updated_at = str(current_doc.get("updated_at") or "")
        server_epoch = _parse_iso_epoch(server_updated_at)

        incoming_seq = int(payload.get("seq") or payload.get("leveldb_seq") or 0)
        base_seq_raw = payload.get("base_seq")
        base_seq = int(base_seq_raw) if base_seq_raw is not None and str(base_seq_raw).lstrip("-").isdigit() else None
        auto_rescue = bool(payload.get("auto_rescue")) or (
            incoming_seq > server_seq and (base_seq is None or base_seq != server_seq)
        )
        device_id = str(payload.get("device_id") or "web_client")[:120]
        client_updated_at = str(payload.get("client_updated_at") or payload.get("updatedAt") or "")
        client_epoch = _parse_iso_epoch(client_updated_at)

        if not auto_rescue and base_seq is not None and base_seq < server_seq:
            if client_epoch is not None and server_epoch is not None and client_epoch + 0.5 < server_epoch:
                return {
                    "conflict": True,
                    "status": "conflict_server_newer",
                    "seq": server_seq,
                    "updated_at": server_updated_at,
                    "sha256": current_doc.get("sha256"),
                    "state": current_doc,
                }

        ssot_path = settings.get_pantry_ssot_path()
        live_snap_path = settings.get_live_snapshot_path()
        _atomic_write_json(live_snap_path, payload)

        ssot_res = save_live_pantry_ssot(payload, target_path=ssot_path)
        merged = dict(ssot_res.get("raw_state") or {})

        new_seq = max(server_seq, incoming_seq) + 1
        now_utc = _utc_now_iso()
        merged["seq"] = new_seq
        merged["leveldb_seq"] = new_seq
        merged["updated_at"] = now_utc
        merged["client_updated_at"] = client_updated_at or now_utc
        merged["device_id"] = device_id
        merged["sync_mode"] = "auto_rescue" if auto_rescue else "lww_sync"
        sha = _compute_state_sha256(merged)
        merged["sha256"] = sha

        _atomic_write_json(ssot_path, merged)

        with get_db() as conn:
            conn.execute(
                """
                UPDATE ssot_vault_state
                SET seq = ?, updated_at = ?, client_updated_at = ?, device_id = ?, sha256_hash = ?, state_json = ?
                WHERE id = 1
                """,
                (new_seq, now_utc, merged["client_updated_at"], device_id, sha, json.dumps(merged, ensure_ascii=False)),
            )
            conn.execute(
                """
                INSERT INTO ssot_vault_revisions (seq, updated_at, device_id, sync_mode, sha256_hash)
                VALUES (?, ?, ?, ?, ?)
                """,
                (new_seq, now_utc, device_id, merged["sync_mode"], sha),
            )
            # Sincronizar tabla relacional pantry_inventory para consultas SQL directas y auditoría
            pantry_stock = merged.get("pantryStock") or {}
            pantry_units = merged.get("pantryCardUnits") or {}
            for item_name, raw_qty in pantry_stock.items():
                try:
                    qty_f = float(raw_qty)
                except Exception:
                    qty_f = 0.0
                unit_s = str(pantry_units.get(item_name) or "g")
                conn.execute(
                    """
                    INSERT INTO pantry_inventory (item_name, quantity, unit, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(item_name) DO UPDATE SET
                        quantity = excluded.quantity,
                        unit = excluded.unit,
                        updated_at = excluded.updated_at
                    """,
                    (str(item_name), qty_f, unit_s, now_utc),
                )

        return {
            "conflict": False,
            "status": "auto_rescued" if auto_rescue else "synced",
            "seq": new_seq,
            "updated_at": now_utc,
            "sha256": sha,
            "items_count": len(ssot_res.get("auditor_pantry", {})),
            "state": merged,
        }
