"""Opt-in local integration test. Starts an isolated, password-protected cluster."""

import os
import secrets
import shutil
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote

import psycopg

from coach import store
from coach.common import Problem


@unittest.skipUnless(
    os.getenv("TEST_LOCAL_POSTGRES") == "1",
    "set TEST_LOCAL_POSTGRES=1 with PostgreSQL tools on PATH",
)
class Postgres(unittest.TestCase):
    def test_transaction_and_isolation(self):
        with tempfile.TemporaryDirectory(prefix="fc_pg_") as tmp:
            root = Path(tmp)
            pw = secrets.token_urlsafe(24)
            password = root / "init-password"
            password.write_text(pw, encoding="ascii")
            cluster = str(root / "cluster")

            def run(argv):
                subprocess.run(argv, check=True, stdout=subprocess.DEVNULL, timeout=40)

            run(
                [
                    shutil.which("initdb"),
                    "-D",
                    cluster,
                    "--encoding=UTF8",
                    "--locale=C",
                    "-U",
                    "coach",
                    "--auth=scram-sha-256",
                    "--pwfile",
                    str(password),
                ]
            )
            password.unlink()
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            pgctl = shutil.which("pg_ctl")
            run(
                [
                    pgctl,
                    "-D",
                    cluster,
                    "-l",
                    str(root / "server.log"),
                    "-o",
                    f"-h 127.0.0.1 -p {port}",
                    "-w",
                    "start",
                ]
            )
            try:
                url = f"postgresql://coach:{quote(pw)}@127.0.0.1:{port}/postgres"
                original = psycopg.connect

                def loopback_connect(dsn, **opts):
                    self.assertEqual(opts.pop("sslmode"), "require")
                    return original(dsn, sslmode="disable", **opts)

                with (
                    patch.dict(os.environ, {"DATABASE_URL": url}),
                    patch("coach.store.psycopg.connect", loopback_connect),
                ):
                    a, b = [store.identify(store.create()) for _ in range(2)]
                    rev, state = store.read(a)
                    state["feedback"] = "test feedback"
                    store.save(a, rev, state)
                    self.assertEqual(store.read(a)[1]["feedback"], "test feedback")
                    self.assertFalse(store.read(b)[1]["feedback"])
                    with self.assertRaises(Problem):
                        store.save(a, rev, state)
                    store.reserve_call(a)
                    store.reserve_call(a)
                with original(url) as db:
                    self.assertIsNone(
                        db.execute(
                            "SELECT to_regclass('public.fc_sessions')"
                        ).fetchone()[0]
                    )
                    self.assertEqual(
                        db.execute(
                            "SELECT count(*) FROM fincoach_private.fc_sessions"
                        ).fetchone()[0],
                        2,
                    )
            finally:
                run([pgctl, "-D", cluster, "-m", "fast", "-w", "stop"])
