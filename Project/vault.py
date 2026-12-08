"""Kho cục bộ. SQLite chỉ nhận dữ liệu đã được mã hóa và xác thực."""

import json
import os
import secrets
import sqlite3
import string
from contextlib import closing
from dataclasses import asdict, dataclass
from pathlib import Path
from uuid import uuid4

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id


MAGIC = b"KHO\x01"
SALT_SIZE = 16
NONCE_SIZE = 12
HEADER_SIZE = len(MAGIC) + SALT_SIZE
MAX_BLOB = 8 * 1024 * 1024
OPEN_ERROR = "Không mở được kho. Hãy kiểm tra mật khẩu và tính toàn vẹn của tệp."
GROUPS = {
    "Chữ thường": string.ascii_lowercase,
    "Chữ hoa": string.ascii_uppercase,
    "Chữ số": string.digits,
    "Ký hiệu": string.punctuation,
}


class VaultError(Exception):
    """Thông báo có thể hiển thị cho người dùng."""


@dataclass(frozen=True)
class Account:
    id: str
    service: str
    username: str
    password: str


def generate_password(length, group_names):
    groups = [chars for name, chars in GROUPS.items() if name in group_names]
    if not groups or not 12 <= length <= 128:
        raise VaultError("Chọn ít nhất một nhóm ký tự và độ dài từ 12 đến 128.")
    alphabet = "".join(groups)
    while True:
        value = "".join(secrets.choice(alphabet) for _ in range(length))
        if all(any(char in group for char in value) for group in groups):
            return value


def derive_key(password, salt):
    return Argon2id(salt=salt, length=32, iterations=3, lanes=4,
                    memory_cost=64 * 1024).derive(password.encode("utf-8"))


def seal(accounts, key, header):
    plaintext = json.dumps([asdict(item) for item in accounts], ensure_ascii=False,
                           separators=(",", ":")).encode("utf-8")
    if len(plaintext) + HEADER_SIZE + NONCE_SIZE + 16 > MAX_BLOB:
        raise VaultError("Kho vượt giới hạn 8 MiB.")
    nonce = secrets.token_bytes(NONCE_SIZE)
    return header + nonce + AESGCM(key).encrypt(nonce, plaintext, header)


def unseal(blob, password):
    if not isinstance(blob, bytes) or not blob.startswith(MAGIC):
        raise VaultError(OPEN_ERROR)
    if not HEADER_SIZE + NONCE_SIZE + 16 <= len(blob) <= MAX_BLOB:
        raise VaultError(OPEN_ERROR)
    header = blob[:HEADER_SIZE]
    key = derive_key(password, header[len(MAGIC):])
    nonce = blob[HEADER_SIZE:HEADER_SIZE + NONCE_SIZE]
    try:
        raw = AESGCM(key).decrypt(nonce, blob[HEADER_SIZE + NONCE_SIZE:], header)
        rows = json.loads(raw)
        if not isinstance(rows, list):
            raise ValueError
        accounts = [Account(**row) for row in rows]
        if any(not all(isinstance(v, str) and v for v in asdict(a).values())
               for a in accounts) or len({a.id for a in accounts}) != len(accounts):
            raise ValueError
    except (InvalidTag, ValueError, TypeError, RecursionError):
        raise VaultError(OPEN_ERROR) from None
    return key, accounts


def connect(path, mode):
    uri = Path(path).resolve().as_uri() + "?mode=" + mode
    db = sqlite3.connect(uri, uri=True, timeout=2)
    db.execute("PRAGMA trusted_schema = OFF")
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_BLOB + 1024)
    return db


def create_file(path, blob):
    path = Path(path)
    # Reserve the name exclusively, including when two instances create a vault.
    with path.open("xb"):
        pass
    try:
        with closing(connect(path, "rw")) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE vault (id INTEGER PRIMARY KEY CHECK (id=1), data BLOB NOT NULL)")
            db.execute("INSERT INTO vault VALUES (1, ?)", (blob,))
    except (OSError, sqlite3.Error):
        path.unlink(missing_ok=True)
        raise


class Vault:
    def __init__(self, path, blob, key, accounts):
        self.path = Path(path)
        self._blob = blob
        self._key = key
        self._accounts = accounts

    @classmethod
    def create(cls, path, password):
        if len(password) < 12:
            raise VaultError("Mật khẩu chính cần ít nhất 12 ký tự.")
        salt = secrets.token_bytes(SALT_SIZE)
        key = derive_key(password, salt)
        blob = seal([], key, MAGIC + salt)
        create_file(path, blob)
        return cls(path, blob, key, [])

    @classmethod
    def open(cls, path, password):
        try:
            with closing(connect(path, "ro")) as db:
                row = db.execute("SELECT data FROM vault WHERE id=1").fetchone()
        except sqlite3.Error:
            raise VaultError(OPEN_ERROR) from None
        if not row:
            raise VaultError(OPEN_ERROR)
        key, accounts = unseal(row[0], password)
        return cls(path, row[0], key, accounts)

    @classmethod
    def restore(cls, backup, destination, password):
        with Path(backup).open("rb") as stream:
            blob = stream.read(MAX_BLOB + 1)
        key, accounts = unseal(blob, password)
        create_file(destination, blob)
        return cls(destination, blob, key, accounts)

    def lock(self):
        self._key = None
        self._accounts.clear()
        self._blob = b""

    def _require_open(self):
        if self._key is None:
            raise VaultError("Kho đang khóa.")

    def search(self, query=""):
        self._require_open()
        word = query.strip().casefold()
        return [a for a in self._accounts if word in a.service.casefold()
                or word in a.username.casefold()]

    def _save(self, accounts):
        self._require_open()
        blob = seal(accounts, self._key, self._blob[:HEADER_SIZE])
        with closing(connect(self.path, "rw")) as db, db:
            result = db.execute("UPDATE vault SET data=? WHERE id=1 AND data=?",
                                (blob, self._blob))
            if result.rowcount != 1:
                raise VaultError("Kho đã thay đổi ở phiên khác. Hãy khóa và mở lại.")
        self._blob, self._accounts = blob, accounts

    def put(self, service, username, password, account_id=None):
        self._require_open()
        service, username = service.strip(), username.strip()
        if not (service and username and password):
            raise VaultError("Nhập đủ dịch vụ, tên đăng nhập và mật khẩu.")
        entry = Account(account_id or uuid4().hex, service, username, password)
        if account_id is None:
            accounts = [*self._accounts, entry]
        else:
            if not any(a.id == account_id for a in self._accounts):
                raise VaultError("Tài khoản không còn trong kho.")
            accounts = [entry if a.id == account_id else a for a in self._accounts]
        self._save(accounts)
        return entry.id

    def delete(self, account_id):
        self._require_open()
        accounts = [a for a in self._accounts if a.id != account_id]
        if len(accounts) == len(self._accounts):
            raise VaultError("Tài khoản không còn trong kho.")
        self._save(accounts)

    def backup(self, path):
        self._require_open()
        # Export the same authenticated snapshot that is visible in this session.
        path = Path(path)
        with path.open("xb") as stream:
            try:
                stream.write(self._blob)
                stream.flush()
                os.fsync(stream.fileno())
            except OSError:
                stream.close()
                path.unlink(missing_ok=True)
                raise
