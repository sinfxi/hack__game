from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Team(str, enum.Enum):
    hacker = "hacker"
    police = "police"


class User(Base):
    __tablename__ = "users"

    tg_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str | None] = mapped_column(String(64), index=True)
    display_name: Mapped[str] = mapped_column(String(128), default="agent")
    team: Mapped[Team | None] = mapped_column(Enum(Team, native_enum=False), nullable=True)
    level: Mapped[int] = mapped_column(Integer, default=1)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    bytes_balance: Mapped[int] = mapped_column(Integer, default=500)  # in-game currency
    score: Mapped[int] = mapped_column(Integer, default=0)
    wealth: Mapped[int] = mapped_column(Integer, default=500)
    shield_pct: Mapped[int] = mapped_column(Integer, default=0)  # 0/10/50/80
    firewall_level: Mapped[int] = mapped_column(Integer, default=1)
    server_level: Mapped[int] = mapped_column(Integer, default=1)
    heat: Mapped[int] = mapped_column(Integer, default=0)  # 0-100
    consecutive_losses: Mapped[int] = mapped_column(Integer, default=0)
    chat_restricted_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    blocked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_seen: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_group_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    active_server_code: Mapped[str] = mapped_column(String(48), default="home_pc")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class GroupMember(Base):
    __tablename__ = "group_members"
    __table_args__ = (UniqueConstraint("group_id", "user_id", name="uq_group_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    group_id: Mapped[int] = mapped_column(BigInteger, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), index=True)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class AttackLog(Base):
    __tablename__ = "attack_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attacker_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), index=True)
    defender_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), index=True)
    method: Mapped[str] = mapped_column(String(32))
    server_code: Mapped[str] = mapped_column(String(48), default="home_pc")
    success: Mapped[bool] = mapped_column(Boolean, default=False)
    bytes_delta: Mapped[int] = mapped_column(Integer, default=0)  # attacker perspective
    xp_delta: Mapped[int] = mapped_column(Integer, default=0)
    note: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class InventoryItem(Base):
    __tablename__ = "inventory"
    __table_args__ = (UniqueConstraint("user_id", "item_code", name="uq_inventory_item"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), index=True)
    item_code: Mapped[str] = mapped_column(String(32))
    qty: Mapped[int] = mapped_column(Integer, default=0)


class ServerParts(Base):
    __tablename__ = "server_parts"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), primary_key=True)
    cpu: Mapped[int] = mapped_column(Integer, default=1)
    cooler: Mapped[int] = mapped_column(Integer, default=1)
    network: Mapped[int] = mapped_column(Integer, default=1)
    storage: Mapped[int] = mapped_column(Integer, default=1)
    firewall: Mapped[int] = mapped_column(Integer, default=1)
    tracker: Mapped[int] = mapped_column(Integer, default=1)


class UserServer(Base):
    """یک سرور فردی ساخته/خریداری‌شده از کاتالوگ جهانی؛ هر سرور قابلیت اجرای حمله دارد."""
    __tablename__ = "user_servers"
    __table_args__ = (UniqueConstraint("user_id", "code", name="uq_user_server_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), index=True)
    code: Mapped[str] = mapped_column(String(48), index=True)
    level: Mapped[int] = mapped_column(Integer, default=1)  # 1..5
    heat: Mapped[int] = mapped_column(Integer, default=0)   # 0..100; Heat مختص همین سرور است
    total_attacks: Mapped[int] = mapped_column(Integer, default=0)
    built_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Reactor(Base):
    __tablename__ = "reactors"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), primary_key=True)
    level: Mapped[int] = mapped_column(Integer, default=1)
    output_per_hour: Mapped[int] = mapped_column(Integer, default=200)
    last_collected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    total_mined: Mapped[int] = mapped_column(Integer, default=0)


class PoliceAction(Base):
    __tablename__ = "police_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    officer_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), index=True)
    suspect_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), index=True)
    success: Mapped[bool] = mapped_column(Boolean, default=False)
    note: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
