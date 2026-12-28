"""Use disposable catalogs and a fixed clock. No real logs or browser state."""

from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SOURCE = Path(__file__).resolve().parents[1] / "scripts" / "workflow_store.py"
SPEC = importlib.util.spec_from_file_location("workflow_store", SOURCE)
store = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(store)
DAY = 86_400_000
NOW = 100 * DAY


def snapshot(changed=NOW, done=False):
    return dict(changed=changed, done=done, entries=[
        ["", "", "win", "cmd", "private command", "early"],
        ["", "", "win", "mark", "Build check", "early"],
        ["", "", "vm", "", "private output", "live"],
        ["", "", "win", "mark", "Later section", "live"],
    ])


class WorkflowStoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="tandem-history-")
        self.addCleanup(tmp.cleanup)
        work = Path(tmp.name).resolve()
        self.root = work / "private preferences"
        self.folder = work / "local run"
        self.folder.mkdir()
        clock = patch.object(store, "_now", return_value=NOW)
        self.clock = clock.start()
        self.addCleanup(clock.stop)

    def test_catalog_is_private_stable_and_newest_first(self):
        self.assertEqual(store.get_catalog(self.root), {"days": 30, "sessions": []})
        data = snapshot()
        key = store.register(self.root, self.folder, data)
        store.set_star(self.root, key, True)
        self.assertEqual(store.register(self.root, self.folder, data), key)
        other = self.folder / "other"
        other.mkdir()
        data["entries"] = data["entries"][:1]
        second = store.register(self.root, other, data)
        store.update(self.root, self.folder, snapshot(NOW + 1, done=True))
        self.assertEqual(store.get_folder(self.root, key), self.folder)
        self.assertEqual(store.get_catalog(self.root)["sessions"], [
            dict(id=key, title="Build check", changed=NOW + 1, done=True, starred=True),
            dict(id=second, title="Untitled session", changed=NOW, done=False, starred=False),
        ])
        catalog = (self.root / "workflows.sqlite3").read_bytes()
        for value in (b"private command", b"private output", b"Later section"):
            self.assertNotIn(value, catalog)

    def test_only_unstarred_finished_entries_expire_and_files_survive(self):
        original = self.folder / "TandemTerminal.js"
        original.write_bytes(b"unchanged")
        key = store.register(self.root, self.folder, snapshot(done=True))
        active = self.folder / "live"
        active.mkdir()
        live = store.register(self.root, active, snapshot())
        store.set_days(self.root, 7)
        self.assertEqual(len(store.get_catalog(self.root, NOW + 7 * DAY)["sessions"]), 2)
        self.clock.return_value = NOW + 7 * DAY + 1
        self.assertEqual([row["id"] for row in store.get_catalog(self.root)["sessions"]], [live])
        store.update(self.root, self.folder, snapshot(self.clock.return_value))
        with self.assertRaises(ValueError):
            store.get_folder(self.root, key)
        with self.assertRaises(ValueError):
            store.set_star(self.root, key, True)
        self.assertEqual(original.read_bytes(), b"unchanged")
        self.assertEqual(list(self.folder.iterdir()).count(original), 1)
        self.assertEqual(len(store.get_catalog(self.root)["sessions"]), 1)

    def test_old_log_gets_time_to_star_and_reads_do_not_extend_retention(self):
        data = snapshot(1, done=True)
        store.set_days(self.root, 1)
        key = store.register(self.root, self.folder, data)
        self.clock.return_value = NOW + DAY
        self.assertEqual(store.get_catalog(self.root)["sessions"][0]["changed"], 1)
        self.clock.return_value += 1
        self.assertEqual(store.get_catalog(self.root)["sessions"], [])
        key = store.register(self.root, self.folder, data)
        store.set_star(self.root, key, True)
        self.clock.return_value += 40 * DAY
        self.assertEqual(store.get_folder(self.root, key), self.folder)
        store.set_star(self.root, key, False)
        self.assertEqual(store.get_catalog(self.root), {"days": 1, "sessions": []})

    def test_invalid_settings_ids_and_separate_profiles(self):
        key = store.register(self.root, self.folder, snapshot())
        for value in (True, 0, 2, 31, 7.0, "1"):
            with self.assertRaises(ValueError):
                store.set_days(self.root, value)
        for value in (1, "false", None):
            with self.assertRaises(ValueError):
                store.set_star(self.root, key, value)
        for value in (None, "", str(self.folder), "../other"):
            with self.assertRaises(ValueError):
                store.get_folder(self.root, value)
        self.assertEqual(store.get_catalog(self.root)["days"], 30)
        with self.assertRaises(ValueError):
            store.get_folder(self.root / "isolated", key)

    def test_concurrent_writers_preserve_stars_and_progress(self):
        def register(index):
            folder = self.folder / str(index)
            folder.mkdir()
            return store.register(self.root, folder, snapshot())

        with ThreadPoolExecutor(max_workers=4) as pool:
            keys = list(pool.map(register, range(8)))
            jobs = []
            for index, key in enumerate(keys):
                jobs.append(pool.submit(store.set_star, self.root, key, True))
                jobs.append(pool.submit(store.update, self.root, self.folder / str(index),
                                        snapshot(NOW + index, done=True)))
            for job in jobs:
                job.result()
        rows = store.get_catalog(self.root)["sessions"]
        self.assertEqual([row["id"] for row in rows], keys[::-1])
        self.assertTrue(all(row["starred"] and row["done"] for row in rows))
