import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from mdsuite_cli.main import main


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        for app in ("bible", "calendar", "habits", "money", "prayer"):
            (self.root / app).mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, app, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([f"--{app}", str(self.root / app), app, *args])
        self.assertEqual(code, 0)
        return json.loads(out.getvalue()) if out.getvalue().strip() else None

    def test_prayer_roundtrip(self):
        it = self.run_cli("prayer", "add", "--title", "Família", "--type", "request")
        self.assertEqual(it["title"], "Família")
        self.assertTrue((self.root / "prayer" / "items" / f"{it['id']}.md").exists())
        self.run_cli("prayer", "answer", it["id"], "Deus respondeu", "--verdict", "positive")
        self.assertEqual(self.run_cli("prayer", "get", it["id"])["answer"], "Deus respondeu")

    def test_calendar(self):
        ev = self.run_cli("calendar", "add", "--title", "Dentista", "--start", "2026-12-15T09:00",
                          "--end", "2026-12-15T10:00")
        self.assertEqual(len(self.run_cli("calendar", "list", "--start", "2026-12-01", "--end", "2026-12-31")), 1)
        self.run_cli("calendar", "delete", ev["id"])

    def test_habits_and_money(self):
        t = self.run_cli("habits", "task-add", "--title", "Ler", "--points", "5", "--recurrence", "DAILY")
        self.run_cli("habits", "complete", t["id"])
        self.run_cli("money", "account-add", "Conta")
        self.run_cli("money", "add", "Conta", "--date", "2026-12-01", "--note", "Mercado", "--amount", "12.5",
                     "--group", "Comida")
        self.assertTrue(self.run_cli("money", "summary", "Conta", "2026"))




if __name__ == "__main__":
    unittest.main()
