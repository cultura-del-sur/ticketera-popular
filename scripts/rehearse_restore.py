#!/usr/bin/env python3
"""Compare one PostgreSQL dump with a restore into a newly created database.

Credentials come only from environment variables. This script never restores
into, truncates, or drops a pre-existing database. Synthetic local mode uses
the project's PostgreSQL container for pg_dump/pg_restore client binaries.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo


REQUIRED_TABLES = ("checkout_order", "checkout_ticket", "door_access_admission")
OPTIONAL_TABLES = (
    "payments_paymentattempt", "payments_notificationoutbox",
    "door_access_pendingbuyerdooradmission", "cash_sales_cashsale",
    "cash_sales_cashadmission",
)
SAFE_CONTAINER = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$")


class RehearsalError(Exception):
    pass


def _connection_info(dsn):
    info = conninfo_to_dict(dsn)
    if not all(info.get(name) for name in ("host", "port", "user", "dbname")):
        raise RehearsalError("Los DSN deben declarar host, port, user y dbname.")
    return info


def _check_targets(source, admin, *, synthetic):
    if admin["dbname"] != "postgres":
        raise RehearsalError("La conexión administradora debe usar la base de mantenimiento postgres.")
    if synthetic:
        if not source["dbname"].startswith("ticketera_rehearsal_src_"):
            raise RehearsalError("El origen sintético debe ser creado por este ensayo.")
        if source["host"] not in ("localhost", "127.0.0.1") or admin["host"] not in ("localhost", "127.0.0.1"):
            raise RehearsalError("El modo sintético solo acepta PostgreSQL local.")
    elif (source["host"], source["port"]) == (admin["host"], admin["port"]):
        raise RehearsalError("Origen y destino deben usar clústeres distintos fuera del modo sintético.")


def _dsn_with_db(info, name):
    return make_conninfo(**{**info, "dbname": name})


def _new_database(admin, name):
    with psycopg.connect(_dsn_with_db(admin, "postgres"), autocommit=True, connect_timeout=5) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone()
        if exists:
            raise RehearsalError("La base aislada generada ya existe; no se modificó.")
        conn.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(name)))


def _drop_created_database(admin, name):
    with psycopg.connect(_dsn_with_db(admin, "postgres"), autocommit=True, connect_timeout=5) as conn:
        conn.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


def _fingerprints(conn):
    result = {}
    for table in (*REQUIRED_TABLES, *OPTIONAL_TABLES):
        if conn.execute("SELECT to_regclass(%s)", (f"public.{table}",)).fetchone()[0] is None:
            if table in REQUIRED_TABLES:
                raise RehearsalError(f"Falta una tabla requerida: {table}.")
            continue
        hasher = hashlib.sha256()
        count = 0
        query = sql.SQL("SELECT to_jsonb(t)::text FROM {} t ORDER BY id::text").format(sql.Identifier(table))
        with conn.cursor() as cursor:
            cursor.execute(query)
            for (record,) in cursor:
                encoded = record.encode("utf-8")
                hasher.update(len(encoded).to_bytes(8, "big"))
                hasher.update(encoded)
                count += 1
        result[table] = {"count": count, "sha256": hasher.hexdigest()}
    return result


def _tool_env(info):
    env = os.environ.copy()
    for name in ("PGHOST", "PGPORT", "PGUSER", "PGPASSWORD", "PGDATABASE", "PGSSLMODE", "PGSSLROOTCERT"):
        env.pop(name, None)
    for key, name in (("host", "PGHOST"), ("port", "PGPORT"), ("user", "PGUSER"),
                      ("password", "PGPASSWORD"), ("sslmode", "PGSSLMODE"),
                      ("sslrootcert", "PGSSLROOTCERT")):
        if info.get(key):
            env[name] = str(info[key])
    return env


def _run_tool(tool, *, dbname, info, archive, snapshot=None, container=None):
    if container:
        command = ["docker", "exec", "-i", container, tool, "-U", info["user"], "-d", dbname]
    else:
        if not shutil.which(tool):
            raise RehearsalError(f"Falta el cliente PostgreSQL {tool} en PATH.")
        command = [tool, "--dbname", dbname]
    if tool == "pg_dump":
        command.extend(["--format=custom", "--no-owner", "--no-acl", f"--snapshot={snapshot}"])
        with archive.open("wb") as output:
            result = subprocess.run(command, stdout=output, stderr=subprocess.PIPE,
                                    env=_tool_env(info), timeout=300, check=False)
    else:
        command.extend(["--exit-on-error", "--no-owner", "--no-acl"])
        with archive.open("rb") as input_file:
            result = subprocess.run(command, stdin=input_file, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE, env=_tool_env(info), timeout=300, check=False)
    if result.returncode:
        # pg_dump/pg_restore stderr may include hostnames or credentials.
        raise RehearsalError(f"{tool} falló (código {result.returncode}); revisar el entorno aislado.")


def _seed_synthetic(source):
    with psycopg.connect(_dsn_with_db(source, source["dbname"]), autocommit=True, connect_timeout=5) as conn:
        for table in (*REQUIRED_TABLES, "cash_sales_cashsale", "cash_sales_cashadmission"):
            conn.execute(sql.SQL("CREATE TABLE {} (id uuid PRIMARY KEY, synthetic_state text NOT NULL)").format(sql.Identifier(table)))
            conn.execute(sql.SQL("INSERT INTO {} (id, synthetic_state) VALUES (%s, %s)").format(sql.Identifier(table)),
                         (uuid.uuid4(), "synthetic-only"))


def rehearse(*, source, admin, evidence_path, container=None, synthetic=False):
    _check_targets(source, admin, synthetic=synthetic)
    run_id = uuid.uuid4().hex[:12]
    restored_name = f"ticketera_rehearsal_restore_{run_id}"
    started = time.monotonic()
    created = False
    report = {"run_id": run_id, "kind": "synthetic-local" if synthetic else "isolated-restore",
              "started_at": datetime.now(timezone.utc).isoformat(), "result": "failed",
              "restored_database": restored_name, "source_label": "synthetic-local" if synthetic else os.environ.get("TICKETERA_REHEARSAL_SOURCE_LABEL", "unspecified"),
              "tables": {}, "cleanup": "pending"}
    try:
        with tempfile.TemporaryDirectory(prefix="ticketera-restore-") as directory:
            archive = Path(directory) / "snapshot.dump"
            archive.parent.chmod(0o700)
            with psycopg.connect(_dsn_with_db(source, source["dbname"]), autocommit=True, connect_timeout=5) as source_conn:
                source_conn.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
                snapshot = source_conn.execute("SELECT pg_export_snapshot()").fetchone()[0]
                expected = _fingerprints(source_conn)
                _run_tool("pg_dump", dbname=source["dbname"], info=source,
                          archive=archive, snapshot=snapshot, container=container)
                source_conn.execute("COMMIT")
            _new_database(admin, restored_name)
            created = True
            _run_tool("pg_restore", dbname=restored_name, info=admin,
                      archive=archive, container=container)
            with psycopg.connect(_dsn_with_db(admin, restored_name), connect_timeout=5) as restored:
                actual = _fingerprints(restored)
            report["tables"] = {table: {"source": fingerprint, "restored": actual.get(table),
                                        "match": actual.get(table) == fingerprint}
                                for table, fingerprint in expected.items()}
            if expected != actual:
                raise RehearsalError("La restauración no coincide con el snapshot de origen.")
            report["result"] = "passed"
    except (RehearsalError, psycopg.Error, subprocess.TimeoutExpired) as error:
        report["failure_class"] = type(error).__name__
    finally:
        if created:
            try:
                _drop_created_database(admin, restored_name)
                report["cleanup"] = "created-database-dropped"
            except psycopg.Error:
                report["cleanup"] = "manual-cleanup-required"
                report["result"] = "failed"
        else:
            report["cleanup"] = "no-restored-database-created"
        report["duration_seconds"] = round(time.monotonic() - started, 3)
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        with evidence_path.open("x", encoding="utf-8") as evidence:
            json.dump(report, evidence, ensure_ascii=False, indent=2, sort_keys=True)
            evidence.write("\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True, help="New JSON evidence path; never overwritten.")
    parser.add_argument("--synthetic-local", action="store_true", help="Create and remove a local synthetic source DB.")
    parser.add_argument("--local-container", help="Local PostgreSQL container for client binaries; synthetic mode only.")
    args = parser.parse_args()
    if args.local_container and (not args.synthetic_local or not SAFE_CONTAINER.fullmatch(args.local_container)):
        parser.error("--local-container requires --synthetic-local and a simple container name")
    if args.evidence.exists():
        parser.error("The evidence path already exists; choose a new path before starting the rehearsal")
    admin_dsn = os.environ.get("TICKETERA_REHEARSAL_ADMIN_DSN")
    if not admin_dsn:
        parser.error("Set TICKETERA_REHEARSAL_ADMIN_DSN in the environment")
    try:
        admin = _connection_info(admin_dsn)
        if args.synthetic_local:
            if not args.local_container:
                parser.error("Synthetic mode requires --local-container")
            source = {**admin, "dbname": f"ticketera_rehearsal_src_{uuid.uuid4().hex[:12]}"}
            _check_targets(source, admin, synthetic=True)
            _new_database(admin, source["dbname"])
            try:
                _seed_synthetic(source)
                report = rehearse(source=source, admin=admin, evidence_path=args.evidence,
                                  container=args.local_container, synthetic=True)
            finally:
                _drop_created_database(admin, source["dbname"])
        else:
            source_dsn = os.environ.get("TICKETERA_REHEARSAL_SOURCE_DSN")
            if not source_dsn:
                parser.error("Set TICKETERA_REHEARSAL_SOURCE_DSN in the environment")
            source = _connection_info(source_dsn)
            report = rehearse(source=source, admin=admin, evidence_path=args.evidence)
    except (RehearsalError, psycopg.Error) as error:
        print(f"Ensayo no iniciado: {type(error).__name__}. Verificá configuración aislada.", file=sys.stderr)
        return 2
    print(f"Resultado: {report['result']} · evidencia: {args.evidence}")
    return 0 if report["result"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
