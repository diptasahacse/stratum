"""Shortly: create short links and redirect them."""
import secrets
import sqlite3

ALPHABET = "abcdefghijkmnpqrstuvwxyz23456789"  # FR-0001: no look-alike characters (l, o, 0, 1)


class Shortly:
    def __init__(self, db=":memory:"):
        self.db = sqlite3.connect(db)
        self.db.execute("CREATE TABLE IF NOT EXISTS links (code TEXT PRIMARY KEY, url TEXT NOT NULL)")

    def shorten(self, url: str) -> str:
        if not url.startswith(("http://", "https://")):
            raise ValueError("only http(s) URLs can be shortened")  # FR-0001 AC2
        code = "".join(secrets.choice(ALPHABET) for _ in range(7))
        self.db.execute("INSERT INTO links VALUES (?, ?)", (code, url))
        return code

    def resolve(self, code: str):
        code = code.lower()  # WI-0002: phones capitalise the first letter
        row = self.db.execute("SELECT url FROM links WHERE code = ?", (code,)).fetchone()
        return row[0] if row else None  # FR-0002: unknown code -> None -> HTTP 404
