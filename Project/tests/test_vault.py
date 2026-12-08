import base64
import io
import logging
import secrets
import sqlite3
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from vault import GROUPS, HEADER_SIZE, MAGIC, NONCE_SIZE, OPEN_ERROR, Vault, VaultError, derive_key, generate_password


class VaultTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "demo.kho"
        self.master = secrets.token_urlsafe(24)
        self.vault = Vault.create(self.path, self.master)

    def blob(self, path=None):
        with closing(sqlite3.connect(path or self.path)) as db:
            return db.execute("SELECT data FROM vault").fetchone()[0]

    def test_master_policy_and_exclusive_creation(self):
        original = self.blob()
        for password in ("", "short"):
            with self.assertRaises(VaultError):
                Vault.create(self.path.with_suffix(".new"), password)
        with self.assertRaises(FileExistsError):
            Vault.create(self.path, self.master)
        self.assertEqual(original, self.blob())

    def test_salt_key_and_fresh_nonce(self):
        other = self.path.with_suffix(".other")
        Vault.create(other, self.master)
        initial, another = self.blob(), self.blob(other)
        salt = initial[len(MAGIC):HEADER_SIZE]
        self.assertEqual(len(salt), 16)
        self.assertNotEqual(salt, another[len(MAGIC):HEADER_SIZE])
        key = derive_key(self.master, salt)
        self.assertEqual(len(key), 32)
        self.assertNotEqual(key, derive_key(self.master, another[len(MAGIC):HEADER_SIZE]))
        entry_id = self.vault.put("Thư thử", "demo", "secret-fixture")
        first = self.blob()
        self.vault.put("Thư thử", "demo", "secret-fixture", entry_id)
        second = self.blob()
        self.assertEqual(first[:HEADER_SIZE], second[:HEADER_SIZE])
        self.assertNotEqual(first[HEADER_SIZE:HEADER_SIZE + NONCE_SIZE], second[HEADER_SIZE:HEADER_SIZE + NONCE_SIZE])

    def test_crud_search_and_persistence(self):
        first = self.vault.put("Hộp thư", "sinhvien", "demo-secret")
        second = self.vault.put("Cổng học tập", "attt-k23a", "second-secret")
        self.assertEqual([a.id for a in self.vault.search(" HỘP ")], [first])
        self.assertEqual([a.id for a in self.vault.search("K23A")], [second])
        self.assertEqual(self.vault.search("không khớp"), [])
        self.vault.put("Thư học tập", "sinhvien", "mới", first)
        self.vault.delete(second)
        self.vault.lock()
        reopened = Vault.open(self.path, self.master)
        self.assertEqual([(a.id, a.password) for a in reopened.search()], [(first, "mới")])

    def test_lock_rejects_access_and_mutations(self):
        self.vault.lock()
        for operation in (self.vault.search, lambda: self.vault.put("a", "b", "c"),
                          lambda: self.vault.delete("id"), lambda: self.vault.backup(self.path.with_suffix(".ksao"))):
            with self.assertRaises(VaultError):
                operation()

    def test_wrong_password_and_tampering(self):
        self.vault.put("Dịch vụ giả", "demo", "fixture")
        original = self.blob()
        with self.assertRaisesRegex(VaultError, OPEN_ERROR):
            Vault.open(self.path, self.master + "x")
        self.assertEqual(original, self.blob())
        for position in (0, len(MAGIC), HEADER_SIZE, HEADER_SIZE + NONCE_SIZE, -1):
            changed = bytearray(original)
            changed[position] ^= 1
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute("UPDATE vault SET data=?", (bytes(changed),))
            with self.assertRaisesRegex(VaultError, OPEN_ERROR):
                Vault.open(self.path, self.master)
            self.assertEqual(self.blob(), bytes(changed))

    def test_disk_and_log_do_not_contain_fixture_secrets(self):
        captured = io.StringIO()
        handler = logging.StreamHandler(captured)
        logger = logging.getLogger()
        old_level = logger.level
        logger.setLevel(logging.DEBUG)
        logger.addHandler(handler)
        self.addCleanup(logger.setLevel, old_level)
        self.addCleanup(logger.removeHandler, handler)
        values = [secrets.token_hex(20) for _ in range(3)]
        with redirect_stdout(captured), redirect_stderr(captured):
            self.vault.put(*values)
            with self.assertRaises(VaultError) as caught:
                Vault.open(self.path, self.master + "invalid")
        raw = self.path.read_bytes() + captured.getvalue().encode() + str(caught.exception).encode()
        key = derive_key(self.master, self.blob()[len(MAGIC):HEADER_SIZE])
        for value in [self.master.encode(), *(v.encode() for v in values), key,
                      key.hex().encode(), base64.b64encode(key)]:
            self.assertNotIn(value, raw)

    def test_encrypted_backup_restore_and_delete(self):
        original_id = self.vault.put("Cổng thử", "demo", "demo-pass")
        backup = self.path.with_suffix(".ksao")
        self.vault.backup(backup)
        self.assertEqual(backup.read_bytes(), self.blob())
        self.vault.delete(original_id)
        target = self.path.with_suffix(".restored")
        with self.assertRaises(VaultError):
            Vault.restore(backup, target, self.master + "x")
        self.assertFalse(target.exists())
        with self.assertRaises(FileExistsError):
            Vault.restore(backup, self.path, self.master)
        restored = Vault.restore(backup, target, self.master)
        self.assertEqual(restored.search()[0].id, original_id)
        self.assertEqual(Vault.open(target, self.master).search()[0].password, "demo-pass")
        self.assertEqual(Vault.open(self.path, self.master).search(), [])
        backup.write_bytes(backup.read_bytes()[:-1])
        with self.assertRaises(VaultError):
            Vault.restore(backup, self.path.with_suffix(".bad"), self.master)
        self.assertFalse(self.path.with_suffix(".bad").exists())

    def test_conflicting_writes_preserve_first_change(self):
        second = Vault.open(self.path, self.master)
        self.vault.put("Thư", "demo", "fixture")
        with self.assertRaisesRegex(VaultError, "phiên khác"):
            second.put("Lịch", "demo", "fixture")
        self.assertEqual(second.search(), [])
        self.assertEqual(Vault.open(self.path, self.master).search()[0].service, "Thư")

    def test_empty_fields_and_missing_record(self):
        for fields in ((" ", "user", "pass"), ("site", "", "pass"), ("site", "user", "")):
            with self.assertRaises(VaultError):
                self.vault.put(*fields)
        with self.assertRaises(VaultError):
            self.vault.delete("missing")
        with self.assertRaises(VaultError):
            self.vault.put("site", "user", "pass", "missing")
        self.assertEqual(self.vault.search(), [])


class GeneratorTests(unittest.TestCase):
    def test_every_group_combination_and_bounds(self):
        names = list(GROUPS)
        for mask in range(1, 1 << len(names)):
            selected = [name for i, name in enumerate(names) if mask & (1 << i)]
            for length in (12, 20, 128):
                result = generate_password(length, selected)
                self.assertEqual(len(result), length)
                self.assertLessEqual(set(result), set("".join(GROUPS[n] for n in selected)))
                for name in selected:
                    self.assertTrue(set(result).intersection(GROUPS[name]))
        for size, groups in ((11, names), (129, names), (20, [])):
            with self.assertRaises(VaultError):
                generate_password(size, groups)
