from types import SimpleNamespace
from unittest.mock import patch

from app.game import (
    METHODS,
    RESTRICT_LOSSES,
    SHOP_ITEMS,
    apply_xp,
    part_upgrade_cost,
    part_upgrade_hacks,
    reactor_output,
    resolve_attack,
    server_heat_delta,
    server_power,
    server_requirements,
    server_spec,
    server_upgrade_cost,
    xp_needed,
)
from app.servers_catalog import SERVER_CATALOG


def test_reactor_base_output():
    assert reactor_output(1) == 200
    assert reactor_output(2) > 200


def test_level_curve():
    assert xp_needed(1) == 100
    assert xp_needed(3) == 300


def test_apply_xp_levels_up():
    u = _user(level=1, xp=90)
    assert apply_xp(u, 20)
    assert u.level == 2 and u.xp == 10
    assert not apply_xp(u, 0)


def test_part_costs_scale():
    assert part_upgrade_cost("cpu", 2) == part_upgrade_cost("cpu", 2)
    assert part_upgrade_cost("cpu", 3) > part_upgrade_cost("cpu", 2)
    assert part_upgrade_hacks("firewall", 2) > part_upgrade_hacks("firewall", 1)


def test_catalogs():
    assert set(METHODS) == {"phone", "infil", "ddos", "trojan", "ransom", "spark"}
    assert {"shield10", "shield50", "shield80", "cooler", "malware"} <= set(SHOP_ITEMS)


def test_global_server_catalog():
    assert len(SERVER_CATALOG) >= 300
    assert {s.tier for s in SERVER_CATALOG.values()} == set(range(1, 21))
    assert "home_pc" in SERVER_CATALOG
    assert "civil_registry" in SERVER_CATALOG  # سرور ثبت احوال
    assert "nation_backbone" in SERVER_CATALOG
    assert SERVER_CATALOG["civil_registry"].name_fa == "سرور ثبت احوال"
    assert SERVER_CATALOG["civil_registry"].requires == "gov_portal"
    assert SERVER_CATALOG["nation_backbone"].requires == "civil_registry"
    # ۱۳ ریشهٔ DNS جهانی A..M
    for letter in "abcdefghijklm":
        assert f"root_{letter}" in SERVER_CATALOG
    # انواع شاخص سرورهای واقعی دنیا
    for code in ("home_router", "nas_storage", "ad_server", "db_cluster", "bank_core",
                 "stock_exchange", "deep_space_net", "exascale_ai_cluster"):
        assert code in SERVER_CATALOG


def test_server_catalog_integrity():
    for spec in SERVER_CATALOG.values():
        assert spec.code == spec.code.lower()
        assert len(spec.code) <= 48  # طول ستون‌های code در DB
        assert 1 <= spec.tier <= 20
        assert spec.req_level >= 1 and spec.req_hacks >= 0
        assert spec.cost_bytes >= 0 and spec.power >= 0 and spec.defense >= 0
        assert 0 < spec.heat_factor <= 2 and spec.loot_mult >= 1
        if spec.requires:
            assert spec.requires in SERVER_CATALOG
            assert spec.requires != spec.code
            assert SERVER_CATALOG[spec.requires].tier <= spec.tier
    # هر Tier حداقل یک سرور و هزینه‌ها در Tierهای بالاتر بزرگ‌تر است
    tier_min_cost = {t: min(s.cost_bytes for s in SERVER_CATALOG.values() if s.tier == t) for t in range(1, 21)}
    for tier in range(11, 21):
        assert tier_min_cost[tier] > tier_min_cost[tier - 1]


def test_server_scaling():
    spec = server_spec("civil_registry")
    assert server_power(spec, 3) > server_power(spec, 1)
    assert server_upgrade_cost(spec, 2) > server_upgrade_cost(spec, 1)
    assert server_heat_delta(spec, 20) > 0
    assert server_spec("unknown_code") == server_spec("home_pc")


def test_server_requirements():
    civil = server_spec("civil_registry")
    assert server_requirements(civil, 1, 0, set())  # locked
    assert not server_requirements(civil, 7, 45, {"gov_portal"})
    assert "already owned" in server_requirements(civil, 7, 45, {"gov_portal", "civil_registry"})
    assert any("gov_portal" in r for r in server_requirements(civil, 7, 45, set()))


def _user(**kw):
    base = dict(
        tg_id=1, username="tester", level=3, xp=0, bytes_balance=1000, score=0,
        shield_pct=0, firewall_level=1, server_level=1, heat=0,
        consecutive_losses=0, chat_restricted_until=None, blocked_until=None, team=None,
    )
    base.update(kw)
    return SimpleNamespace(**base)


def _parts(**kw):
    base = dict(cpu=1, cooler=1, network=1, storage=1, firewall=1, tracker=1)
    base.update(kw)
    return SimpleNamespace(**base)


def test_resolve_attack_server_modifiers():
    atk = _user()
    dfn = _user(tg_id=2, username="target")
    with patch("app.game.random.randint", return_value=0), patch("app.game.random.random", return_value=0.01):
        res = resolve_attack(
            atk, dfn, "infil",
            attacker_parts=_parts(), defender_parts=_parts(),
            attacker_server_code="civil_registry", attacker_server_level=3,
            defender_server_code="home_pc", defender_server_level=1,
        )
    assert res.ok and res.success
    assert "سرور ثبت احوال" in res.message
    assert res.heat_delta > 0


def test_resolve_attack_blocked_when_overheated():
    atk = _user()
    dfn = _user(tg_id=2)
    res = resolve_attack(
        atk, dfn, "infil", attacker_parts=_parts(), defender_parts=_parts(),
        attacker_server_code="civil_registry", attacker_heat=100,
    )
    assert not res.ok
    assert "Heat" in res.message


def test_resolve_attack_restricts_after_streak():
    from datetime import datetime, timedelta
    atk = _user(consecutive_losses=RESTRICT_LOSSES - 1)
    dfn = _user(tg_id=2, level=10, shield_pct=0)
    with patch("app.game.random.randint", return_value=0), patch("app.game.random.random", return_value=0.99):
        res = resolve_attack(
            atk, dfn, "phone",
            attacker_parts=_parts(), defender_parts=_parts(firewall=10),
        )
    assert res.ok and not res.success
    assert res.restricted
    assert atk.consecutive_losses == 0


def test_resolve_attack_police_active_block():
    atk = _user(blocked_until=datetime.utcnow() + timedelta(minutes=5))
    dfn = _user(tg_id=2)
    res = resolve_attack(atk, dfn, "infil", attacker_parts=_parts(), defender_parts=_parts())
    assert not res.ok
    assert "پلیس" in res.message
