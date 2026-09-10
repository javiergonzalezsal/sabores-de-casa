from __future__ import annotations

import bcrypt


def hashear_password(plano: str) -> str:
    return bcrypt.hashpw(plano.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verificar_password(plano: str, password_hash: str) -> bool:
    if not plano or not password_hash:
        return False
    try:
        return bcrypt.checkpw(plano.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False
