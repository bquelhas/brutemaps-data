#!/usr/bin/env python3
"""Testes do build GO Hub: retry dos downloads e isolamento de falhas por rede."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import build


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class BuildTest(unittest.TestCase):
    def test_fetch_url_retry(self):
        chamadas = []

        def fake_urlopen(req, timeout=None):
            chamadas.append(timeout)
            if len(chamadas) == 1:
                raise TimeoutError("lento")
            return _Resp(b"PK\x03\x04dados")

        with mock.patch.object(build.urllib.request, "urlopen", side_effect=fake_urlopen), \
                mock.patch.object(build.time, "sleep"):
            data = build.fetch_url("https://exemplo/zip", build.UA, timeout=45, attempts=2, what="teste")
        self.assertEqual(data, b"PK\x03\x04dados")
        self.assertEqual(chamadas, [45, 45])

    def test_fetch_url_esgota_tentativas(self):
        with mock.patch.object(build.urllib.request, "urlopen", side_effect=TimeoutError("lento")), \
                mock.patch.object(build.time, "sleep"):
            with self.assertRaises(TimeoutError):
                build.fetch_url("https://exemplo/zip", build.UA, timeout=45, attempts=3, what="teste")

    def test_fonte_inalterada(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "smtuc").mkdir()
            (td / "smtuc" / "fonte.json").write_text(json.dumps({
                "url": "https://exemplo/a.zip", "filesize": 10,
                "checksum": {"type": "sha1", "value": "abc"}, "last_modified": "2026-11-17",
            }))
            net = {"id": "smtuc"}
            with mock.patch.object(build, "GTFS", td):
                self.assertTrue(build.fonte_inalterada(net, {
                    "url": "https://exemplo/a.zip", "filesize": 10,
                    "checksum": {"type": "sha1", "value": "abc"}, "last_modified": "2026-11-17",
                }))
                self.assertFalse(build.fonte_inalterada(net, {
                    "url": "https://exemplo/a.zip", "filesize": 10,
                    "checksum": {"type": "sha1", "value": "abc"}, "last_modified": "2026-12-01",
                }))

    def test_main_nao_aborta_as_outras_redes(self):
        feitas = []

        def fake_build(net, cache):
            if net["id"] == "falha":
                raise TimeoutError("fonte em baixo")
            feitas.append(net["id"])

        with mock.patch.dict(build.NETWORKS, {"falha": {"id": "falha"}, "ok": {"id": "ok"}}, clear=True), \
                mock.patch.object(build, "build_network", side_effect=fake_build), \
                mock.patch.object(sys, "argv", ["build.py"]):
            with self.assertRaises(SystemExit) as cm:
                build.main()
        self.assertEqual(str(cm.exception), "1")
        self.assertEqual(feitas, ["ok"])


if __name__ == "__main__":
    unittest.main()
