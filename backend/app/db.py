import hashlib, sqlite3, secrets
from datetime import datetime, timezone
from .config import DB_PATH


def now():
    return datetime.now(timezone.utc).isoformat()


def connect():
    c = sqlite3.connect(
        DB_PATH, check_same_thread=False
    )  # One connection per request across FastAPI worker threads.
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def init_db():
    c = connect()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id TEXT NOT NULL, created_at TEXT NOT NULL, FOREIGN KEY(user_id) REFERENCES users(id));
    CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, name TEXT NOT NULL, owner_id TEXT, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS project_members(project_id TEXT, user_id TEXT, role TEXT NOT NULL, PRIMARY KEY(project_id,user_id), FOREIGN KEY(project_id) REFERENCES projects(id), FOREIGN KEY(user_id) REFERENCES users(id));
    CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY, project_id TEXT NOT NULL, file_name TEXT NOT NULL, file_path TEXT NOT NULL, doc_type TEXT, revision TEXT, content_hash TEXT NOT NULL, status TEXT NOT NULL, error TEXT, created_at TEXT NOT NULL, FOREIGN KEY(project_id) REFERENCES projects(id));
    CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY, document_id TEXT NOT NULL, project_id TEXT NOT NULL, ordinal INTEGER, page_or_section TEXT, section TEXT, text TEXT NOT NULL, embedding TEXT, created_at TEXT NOT NULL, FOREIGN KEY(document_id) REFERENCES documents(id));
    CREATE TABLE IF NOT EXISTS rfis(id TEXT PRIMARY KEY, project_id TEXT NOT NULL, subject TEXT, status TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, actor TEXT, action TEXT, target TEXT, payload TEXT, created_at TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS idx_chunks_project_doc ON chunks(project_id,document_id,ordinal);
    CREATE INDEX IF NOT EXISTS idx_documents_project ON documents(project_id,revision,status);
    CREATE INDEX IF NOT EXISTS idx_rfis_project ON rfis(project_id,updated_at);
    CREATE INDEX IF NOT EXISTS idx_audit_project ON audit(project_id,id);
    """)
    c.commit()
    c.close()


def password_hash(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1)
    return salt.hex() + ":" + digest.hex()


def verify_password(password, encoded):
    salt, digest = encoded.split(":")
    actual = hashlib.scrypt(
        password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1
    )
    return secrets.compare_digest(actual.hex(), digest)


init_db()
