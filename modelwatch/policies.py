"""Optional durable drift policy administration for the lab deployment."""

import hashlib
import hmac
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api")
EXPIRY = 3600


class Policy(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=80, pattern=r"^\S(.*\S)?$")]
    alpha: Annotated[float, Field(gt=0, le=.05)]
    minimum_effect: Annotated[float, Field(ge=.01, le=1)]


class SignIn(BaseModel):
    password: Annotated[str, Field(min_length=1, max_length=128)]


@contextmanager
def connect():
    path = os.getenv("POLICY_DB")
    if not path:
        raise HTTPException(404, "Saved policies are disabled.")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as database, database:
        database.row_factory = sqlite3.Row
        database.execute("CREATE TABLE IF NOT EXISTS policies (id INTEGER PRIMARY KEY, "
                         "name TEXT NOT NULL, alpha REAL NOT NULL, minimum_effect REAL NOT NULL)")
        yield database


def operator_password() -> str:
    password = os.getenv("OPERATOR_PASSWORD", "")
    if len(password) < 16 or not os.getenv("POLICY_DB"):
        raise HTTPException(404, "Operator sign-in is disabled.")
    return password


def seal(password: str, expires: str) -> str:
    return hmac.new(password.encode(), f"modelwatch/operator/{expires}".encode(), hashlib.sha256).hexdigest()


def operator(authorization: Annotated[str, Header()] = ""):
    password = operator_password()
    payload, _, signature = authorization.removeprefix("Bearer ").partition(".")
    if (not authorization.startswith("Bearer ") or not payload.isascii()
            or not payload.isdecimal() or len(payload) > 12
            or int(payload) < time.time()
            or not hmac.compare_digest(signature.encode(), seal(password, payload).encode())):
        raise HTTPException(401, "Sign in as an operator.")


@router.post("/operator/login")
def login(data: SignIn):
    password = operator_password()
    if not hmac.compare_digest(data.password.encode(), password.encode()):
        raise HTTPException(401, "Incorrect operator password.")
    expires = str(int(time.time()) + EXPIRY)
    return {"token": f"{expires}.{seal(password, expires)}", "expires_in": EXPIRY}


@router.get("/policies")
def list_policies():
    if not os.getenv("POLICY_DB"):
        return []
    with connect() as database:
        return [dict(row) for row in database.execute("SELECT * FROM policies ORDER BY id")]


def get_policy(policy_id: int | None) -> Policy | None:
    if policy_id is None:
        return None
    with connect() as database:
        row = database.execute("SELECT * FROM policies WHERE id = ?", (policy_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Policy does not exist.")
    return Policy(**dict(row))


@router.post("/policies", status_code=201, dependencies=[Depends(operator)])
def create_policy(policy: Policy):
    with connect() as database:
        cursor = database.execute("INSERT INTO policies(name, alpha, minimum_effect) VALUES (?, ?, ?)",
                                  (policy.name, policy.alpha, policy.minimum_effect))
    return {"id": cursor.lastrowid, **policy.model_dump()}


@router.put("/policies/{policy_id}", dependencies=[Depends(operator)])
def update_policy(policy_id: int, policy: Policy):
    with connect() as database:
        result = database.execute("UPDATE policies SET name = ?, alpha = ?, minimum_effect = ? WHERE id = ?",
                                  (policy.name, policy.alpha, policy.minimum_effect, policy_id))
        if not result.rowcount:
            raise HTTPException(404, "Policy does not exist.")
    return {"id": policy_id, **policy.model_dump()}


@router.delete("/policies/{policy_id}", status_code=204, dependencies=[Depends(operator)])
def delete_policy(policy_id: int):
    with connect() as database:
        if not database.execute("DELETE FROM policies WHERE id = ?", (policy_id,)).rowcount:
            raise HTTPException(404, "Policy does not exist.")
