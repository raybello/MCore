"""Login, tokens, roles and the control lock (SW-ORC-R31, R32; SW-UI-R03).

Users live in `users.yaml` (username, role, PBKDF2-SHA256 hash with a per-user salt, 240 000 iterations). Tokens
are random 256-bit bearer tokens with a 12 h expiry, revocable at logout. Roles: viewer < operator < engineer.

Control lock: one controlling session at a time; viewers are unlimited. A session asks for control; if nobody holds
it the lock is granted; if someone does, the holder is asked and has 10 s to refuse, and the lock passes if the
holder does not answer or has been disconnected for ≥ 5 s. An engineer may force a take-over (logged).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ITER = 240_000
ROLES = {"viewer": 0, "operator": 1, "engineer": 2}
TOKEN_TTL_S = 12 * 3600
TAKEOVER_WAIT_S = 10.0
STALE_S = 5.0


def hash_password(pw: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, ITER)
    return f"pbkdf2_sha256${ITER}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        algo, it, salt, dk = stored.split("$")
    except ValueError:
        return False
    if algo != "pbkdf2_sha256":
        return False
    calc = hashlib.pbkdf2_hmac("sha256", pw.encode(), base64.b64decode(salt), int(it))
    return hmac.compare_digest(calc, base64.b64decode(dk))


@dataclass
class Session:
    token: str
    user: str
    role: str
    expires: float
    last_seen: float = field(default_factory=time.time)
    client: str = ""


@dataclass
class TakeoverRequest:
    by: str
    at: float
    forced: bool = False


class Auth:
    def __init__(self, users: dict[str, dict]):
        self.users = users
        self.sessions: dict[str, Session] = {}
        self.lock_holder: str | None = None     # token
        self.pending: TakeoverRequest | None = None
        self.log: list[dict] = []

    @classmethod
    def from_file(cls, path: Path) -> "Auth":
        data = yaml.safe_load(path.read_text()) if path.exists() else {}
        return cls((data or {}).get("users", {}))

    @staticmethod
    def write_user(path: Path, user: str, password: str, role: str) -> None:
        if role not in ROLES:
            raise ValueError(f"role must be one of {list(ROLES)}")
        data = (yaml.safe_load(path.read_text()) if path.exists() else None) or {"users": {}}
        data["users"][user] = {"role": role, "hash": hash_password(password)}
        path.write_text(yaml.safe_dump(data))

    # ---- sessions
    def login(self, user: str, password: str, client: str = "") -> Session | None:
        u = self.users.get(user)
        if not u or not verify_password(password, u["hash"]):
            self.log.append({"t": time.time(), "event": "login_failed", "user": user})
            return None
        s = Session(secrets.token_urlsafe(32), user, u["role"], time.time() + TOKEN_TTL_S, client=client)
        self.sessions[s.token] = s
        self.log.append({"t": time.time(), "event": "login", "user": user})
        return s

    def logout(self, token: str) -> None:
        self.sessions.pop(token, None)
        if self.lock_holder == token:
            self.lock_holder = None

    def session(self, token: str | None) -> Session | None:
        s = self.sessions.get(token or "")
        if s is None or s.expires < time.time():
            if s is not None:
                self.logout(s.token)
            return None
        s.last_seen = time.time()
        return s

    def has_role(self, s: Session, role: str) -> bool:
        return ROLES[s.role] >= ROLES[role]

    # ---- control lock
    def holder(self) -> Session | None:
        return self.sessions.get(self.lock_holder or "")

    def acquire(self, s: Session, force: bool = False) -> dict:
        now = time.time()
        h = self.holder()
        if h is None or h.token == s.token:
            self.lock_holder = s.token
            self.pending = None
            self._log("granted", s)
            return {"granted": True, "holder": s.user}
        if force:
            if not self.has_role(s, "engineer"):
                return {"granted": False, "reason": "only an engineer may force a take-over"}
            self.lock_holder, self.pending = s.token, None
            self._log("forced", s, previous=h.user)
            return {"granted": True, "holder": s.user, "forced": True}
        if now - h.last_seen >= STALE_S:
            self.lock_holder, self.pending = s.token, None
            self._log("taken_stale", s, previous=h.user)
            return {"granted": True, "holder": s.user, "previous_stale": True}
        if self.pending and self.pending.by == s.token and now - self.pending.at >= TAKEOVER_WAIT_S:
            self.lock_holder, self.pending = s.token, None
            self._log("taken_no_answer", s, previous=h.user)
            return {"granted": True, "holder": s.user}
        if not self.pending or self.pending.by != s.token:
            self.pending = TakeoverRequest(s.token, now)
            self._log("requested", s, holder=h.user)
        return {"granted": False, "pending": True, "holder": h.user,
                "retry_after_s": round(TAKEOVER_WAIT_S - (now - self.pending.at), 1)}

    def respond(self, s: Session, allow: bool) -> dict:
        if self.lock_holder != s.token or not self.pending:
            return {"ok": False}
        req = self.sessions.get(self.pending.by)
        if allow and req:
            self.lock_holder = req.token
            self._log("handed_over", req, previous=s.user)
        else:
            self._log("refused", s)
        self.pending = None
        return {"ok": True, "holder": self.holder().user if self.holder() else None}

    def release(self, s: Session) -> None:
        if self.lock_holder == s.token:
            self.lock_holder = None
            self._log("released", s)

    def _log(self, event: str, s: Session, **kw) -> None:
        self.log.append({"t": time.time(), "event": f"control_{event}", "user": s.user, **kw})
