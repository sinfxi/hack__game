from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from app.servers_catalog import (
    SERVER_CATALOG,
    server_defense,
    server_heat_delta,
    server_power,
    server_spec,
    server_upgrade_cost,
    server_upgrade_hacks,
)

Team = Literal["hacker", "police"]
SHIELD_TIERS = (0, 10, 50, 80)
MAX_HEAT = 100
RESTRICT_LOSSES = 20          # 20 باخت پیاپی
RESTRICT_MINUTES = 20         # 20 دقیقه محدودیت چت در گروه (بدون اخراج)
MAX_SERVER_LEVEL = 5

# code: (Label, base_power, heat, base_reward_bytes, base_xp)
METHODS: dict[str, tuple[str, int, int, int, int]] = {
    "phone":   ("Phone Hack",   12, 14, 28, 18),
    "infil":   ("Infiltration", 18, 20, 48, 28),
    "ddos":    ("DDoS",         16, 24, 42, 26),
    "trojan":  ("Trojan",       22, 20, 68, 35),
    "ransom":  ("Ransomware",   28, 26, 95, 44),
    "spark":   ("Spark",        34, 30, 135, 56),
}

# code: (Label, price_B, kind, value)
# kind == "shield" → value درصد سپر؛ در غیر این صورت value=kode آیتم موجودی است
SHOP_ITEMS: dict[str, tuple[str, int, str, int | str]] = {
    "cooler":   ("Cooler Pack",  120, "consumable", "cooler"),
    "malware":  ("Malware Kit",  180, "consumable", "malware"),
    "exploit":  ("Exploit Kit",  260, "consumable", "exploit"),
    "shield10": ("Shield 10%",   150, "shield", 10),
    "shield50": ("Shield 50%",   450, "shield", 50),
    "shield80": ("Shield 80%",   900, "shield", 80),
}

PART_COST_BASE = {"cpu": 120, "cooler": 90, "network": 110, "storage": 100, "firewall": 130, "tracker": 115}
PART_NAMES = {
    "cpu": "CPU", "cooler": "Cooler", "network": "Network",
    "storage": "Storage", "firewall": "Firewall", "tracker": "Tracker",
}


@dataclass(frozen=True)
class AttackResult:
    ok: bool
    message: str
    success: bool = False
    bytes_delta: int = 0
    xp_delta: int = 0
    heat_delta: int = 0
    restricted: bool = False
    defender_restricted: bool = False


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def xp_needed(level: int) -> int:
    """XP لازم برای ارتقا از `level` به `level + 1`."""
    return 100 * level


def apply_xp(user, xp: int) -> bool:
    """XP را اضافه و سطح‌ها را طی می‌کند؛ True یعنی Level بالا رفت."""
    if xp <= 0:
        return False
    old_level = user.level
    user.xp += xp
    while user.xp >= xp_needed(user.level):
        user.xp -= xp_needed(user.level)
        user.level += 1
    return user.level > old_level


def part_upgrade_cost(part: str, current_level: int) -> int:
    return PART_COST_BASE.get(part, 120) * current_level


def part_upgrade_hacks(part: str, current_level: int) -> int:
    return 2 * current_level


def reactor_output(reactor_level: int) -> int:
    """بازده رآکتور در هر ساعت: 200 B/h در سطح 1، +15% به ازای هر سطح."""
    return round(200 * (1.15 ** (reactor_level - 1)))


def reactor_upgrade_cost(current_level: int) -> int:
    return 400 * current_level


def reactor_upgrade_hacks(current_level: int) -> int:
    return 10 * current_level


def server_requirements(
    spec,
    user_level: int,
    total_hacks: int,
    owned_codes: set[str] | None = None,
) -> list[str]:
    """چک‌لیست شرایط خرید/ساخت سرور؛ خالی یعنی مجاز است."""
    reasons: list[str] = []
    if user_level < spec.req_level:
        reasons.append(f"Lv{spec.req_level}+")
    if total_hacks < spec.req_hacks:
        reasons.append(f"{spec.req_hacks} هک")
    if spec.requires and owned_codes is not None and spec.requires not in owned_codes:
        reasons.append(f"نیاز: {server_spec(spec.requires).name_fa}")
    if owned_codes is not None and spec.code in owned_codes:
        reasons.append("already owned")
    return reasons


def server_attack_bonus(spec, server_level: int, parts, has_malware: bool, has_exploit: bool = False) -> int:
    """بونوس قدرت حمله از نوع/لول سرور + قطعات کارگاه + بدافزار."""
    bonus = server_power(spec, server_level)
    bonus += parts.cpu * 3 + (parts.network - 1) * 2 + (parts.tracker - 1)
    if has_malware:
        bonus += 8
    if has_exploit:
        bonus += 10
    return bonus


def server_defense_bonus(spec, server_level: int, parts) -> int:
    """دفاع اضافی ناشی از نوع/لول سرور و Storage؛ Firewall در فرمول اصلی حساب شده است."""
    return server_defense(spec, server_level) + (parts.storage - 1)


def resolve_attack(
    attacker,
    defender,
    method: str,
    *,
    attacker_parts,
    defender_parts,
    has_malware: bool = False,
    has_exploit: bool = False,
    attacker_server_code: str = "home_pc",
    attacker_server_level: int = 1,
    attacker_heat: int = 0,
    defender_server_code: str = "home_pc",
    defender_server_level: int = 1,
) -> AttackResult:
    """محاسبهٔ خالص نتیجهٔ حمله (بدون handshake با دیتابیس/تلگرام)."""
    method = method.lower().strip()
    if method not in METHODS:
        return AttackResult(False, "⛔ متد نامعتبر | /hack @user <phone|infil|ddos|trojan|ransom|spark>")

    label, base_power, base_heat, base_reward, base_xp = METHODS[method]
    atk_spec = server_spec(attacker_server_code)
    def_spec = server_spec(defender_server_code)

    t = datetime.utcnow()
    if attacker.blocked_until and attacker.blocked_until > t:
        attacker.consecutive_losses += 1
        restricted = attacker.consecutive_losses >= RESTRICT_LOSSES
        if restricted:
            attacker.consecutive_losses = 0
        return AttackResult(
            False, f"🚓 Payload مسدود | @{attacker.username or attacker.tg_id} توسط پلیس بلاک است.",
            restricted=restricted,
        )

    if attacker_heat >= MAX_HEAT:
        return AttackResult(False, f"🔥 Heat {attacker_heat}% ({atk_spec.name_fa}) | /cool یا /use <code>.")

    power = (
        base_power
        + attacker.level * 2
        + server_attack_bonus(atk_spec, attacker_server_level, attacker_parts, has_malware, has_exploit)
        + random.randint(-3, 3)
    )
    defense = (
        defender.level * 2
        + defender_parts.firewall * 4
        + defender.server_level * 2
        + defender_parts.cooler
        + defender_parts.tracker
        + server_defense_bonus(def_spec, defender_server_level, defender_parts)
        + (8 if defender.team and defender.team.value == "police" else 0)
    )

    heat_delta = max(4, server_heat_delta(atk_spec, base_heat) - (attacker_parts.cooler - 1) * 2)
    heat_after = min(MAX_HEAT, attacker_heat + heat_delta)
    target = f"@{defender.username or defender.tg_id}"

    # سپر پیش از نفوذ، Payload را با احتمال shield_pct% دفع می‌کند
    if defender.shield_pct in SHIELD_TIERS and defender.shield_pct > 0 and random.randint(1, 100) <= defender.shield_pct:
        attacker.consecutive_losses += 1
        restricted = attacker.consecutive_losses >= RESTRICT_LOSSES
        if restricted:
            attacker.consecutive_losses = 0
        loss = -round(base_reward * 0.30 * atk_spec.loot_mult)
        return AttackResult(
            True,
            f"🛡️ {label} دفع | {def_spec.name_fa} Shield {defender.shield_pct}% | IP هدف امن | {loss}B | Heat {heat_after}%",
            success=False, bytes_delta=loss, xp_delta=4, heat_delta=heat_delta, restricted=restricted,
        )

    prob = clamp(0.50 + (power - defense) / 120, 0.12, 0.90)
    success = random.random() < prob
    restricted = False
    defender_restricted = False

    if success:
        loot = round((base_reward + defender.level * 6) * atk_spec.loot_mult)
        xp = round(base_xp * atk_spec.loot_mult)
        attacker.consecutive_losses = 0
        defender.consecutive_losses += 1
        if defender.consecutive_losses >= RESTRICT_LOSSES:
            defender_restricted = True
            defender.consecutive_losses = 0
        up = f" ⬆️Lv{attacker.level}" if apply_xp(attacker, xp) else ""
        tools = [t for t, on in (("Malware", has_malware), ("Exploit", has_exploit)) if on]
        kit = f" | {'+'.join(tools)}" if tools else ""
        message = (
            f"✅ {label} موفق | {atk_spec.name_fa} → {target} ({def_spec.name_fa})"
            f"{kit} | +{loot}B +{xp}XP{up} | Heat {heat_after}%"
        )
        return AttackResult(
            True, message, success=True, bytes_delta=loot, xp_delta=xp,
            heat_delta=heat_delta, restricted=restricted, defender_restricted=defender_restricted,
        )

    loss = -round(base_reward * 0.35 * atk_spec.loot_mult)
    attacker.consecutive_losses += 1
    if attacker.consecutive_losses >= RESTRICT_LOSSES:
        restricted = True
        attacker.consecutive_losses = 0
    message = (
        f"⛔ {label} ناموفق | {atk_spec.name_fa} ⇢ {def_spec.name_fa} "
        f"| Firewall {defender_parts.firewall} / Shield {defender.shield_pct}% | {loss}B | Heat {heat_after}%"
    )
    return AttackResult(
        True, message, success=False, bytes_delta=loss, xp_delta=5,
        heat_delta=heat_delta, restricted=restricted, defender_restricted=defender_restricted,
    )


__all__ = [
    "Team", "SHIELD_TIERS", "MAX_HEAT", "RESTRICT_LOSSES", "RESTRICT_MINUTES",
    "MAX_SERVER_LEVEL", "METHODS", "SHOP_ITEMS", "PART_COST_BASE", "PART_NAMES",
    "SERVER_CATALOG", "AttackResult", "clamp", "xp_needed", "apply_xp", "part_upgrade_cost",
    "part_upgrade_hacks", "reactor_output", "reactor_upgrade_cost", "reactor_upgrade_hacks",
    "server_requirements", "server_attack_bonus", "server_defense_bonus", "resolve_attack",
    "server_spec", "server_power", "server_defense", "server_heat_delta",
    "server_upgrade_cost", "server_upgrade_hacks",
]
