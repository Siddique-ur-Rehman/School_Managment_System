from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import User

hasher = PasswordHasher()


def admin_exists(engine) -> bool:
    with session_scope(engine) as session:
        return session.get(User, 1) is not None


def create_admin(engine, username: str, password: str) -> None:
    username = username.strip()
    if not username:
        raise ValueError("Enter a username.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")
    if admin_exists(engine):
        raise ValueError("An administrator already exists.")
    with session_scope(engine) as session:
        session.add(User(id=1, username=username, password_hash=hasher.hash(password)))


def login(engine, username: str, password: str) -> bool:
    with session_scope(engine) as session:
        user = session.scalar(select(User).where(User.username == username.strip()))
        if user is None:
            return False
        try:
            return hasher.verify(user.password_hash, password)
        except VerifyMismatchError:
            return False

def change_password(engine, old_password: str, new_password: str) -> None:
    if len(new_password) < 8:
        raise ValueError("New password must be at least 8 characters.")
    with session_scope(engine) as session:
        user = session.get(User, 1)
        try:
            hasher.verify(user.password_hash, old_password)
        except VerifyMismatchError:
            raise ValueError("Current password is wrong.") from None
        user.password_hash = hasher.hash(new_password)