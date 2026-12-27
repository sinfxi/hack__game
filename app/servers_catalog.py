from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ServerSpec:
    code: str
    name_fa: str
    label: str
    tier: int         
    cost_bytes: int
    req_level: int
    req_hacks: int
    power: int           
    heat_factor: float  
    loot_mult: float      
    defense: int     
    requires: str | None = None


def _s(code, name_fa, label, tier, cost, lvl, hacks, power, heat, loot, defense, requires=None) -> ServerSpec:
    return ServerSpec(code, name_fa, label, tier, cost, lvl, hacks, power, heat, loot, defense, requires)


SERVER_CATALOG: dict[str, ServerSpec] = {
    s.code: s for s in [
        # Tier 1 — شروع
        _s("home_pc",       "سرور خانگی",            "Home Node",        1, 0,     1, 0,   0, 1.00, 1.00, 0),
        _s("raspberry",     "خوشه رaspberry",        "Raspberry Hive",   1, 180,   1, 0,   2, 0.85, 1.02, 1),
        _s("old_vps",       "VPS ارزان",             "Budget VPS",       1, 350,   1, 1,   4, 0.95, 1.05, 2),
        _s("shared_host",   "هاست اشتراکی",          "Shared Hosting",   1, 240,   1, 0,   3, 0.95, 1.03, 1),

        # Tier 2
        _s("vps",           "VPS ابری",              "Cloud VPS",        2, 700,   2, 2,   7, 0.90, 1.08, 3),
        _s("dedicated",     "سرور اختصاصی راک",      "Dedicated Rack",   2, 1100,  2, 3,  10, 0.85, 1.10, 5),
        _s("gaming_node",   "سرور بازی",             "Gaming Node",      2, 900,   2, 2,   8, 1.05, 1.12, 3),
        _s("vpn_relay",     "رله VPN/پروکسی",        "VPN Relay",        2, 950,   2, 2,   6, 0.65, 1.06, 6),
        _s("ecommerce",     "سرور فروشگاه آنلاین",   "E-Commerce",       2, 1000,  2, 3,   9, 0.92, 1.12, 4),

        # Tier 3
        _s("cloud_k8s",     "خوشه Kubernetes",       "Cloud K8s",        3, 1800,  3, 5,  13, 0.82, 1.12, 7),
        _s("cdn_edge",      "گره لبه CDN",           "CDN Edge",         3, 2000,  3, 5,  12, 0.75, 1.14, 8),
        _s("dns_cluster",   "خوشه DNS",              "DNS Cluster",      3, 2200,  3, 6,  11, 0.70, 1.10, 10),
        _s("mail_relay",    "رله ایمیل/SMTP",        "Mail Relay",       3, 1600,  3, 4,  10, 0.80, 1.18, 6),
        _s("iot_botnet",    "مرکز فرمان Botnet IoT", "IoT Botnet C2",    3, 2400,  3, 7,  16, 1.15, 1.15, 4),
        _s("call_center",   "مرکز تماس / IVR",       "Call Center",      3, 1900,  3, 5,  11, 0.85, 1.14, 7),

        # Tier 4
        _s("db_cluster",    "خوشه دیتابیس",          "DB Cluster",       4, 3400,  4, 10, 15, 0.85, 1.22, 10),
        _s("backup_vault",  "گنجینه پشتیبان",        "Backup Vault",     4, 3600,  4, 10, 12, 0.70, 1.16, 14),
        _s("ci_cd",         "مزرعه CI/CD",           "CI/CD Farm",       4, 3200,  4, 9,  17, 1.00, 1.14, 8),
        _s("crypto_node",   "گره اعتبارسنجی کریپتو", "Crypto Validator", 4, 4200,  4, 12, 14, 0.95, 1.28, 11),
        _s("tor_relay",     "رله تاریک/Tor",         "Tor Relay",        4, 3800,  4, 11, 13, 0.60, 1.12, 16),

        # Tier 5
        _s("isp_core",      "هسته ISP",              "ISP Core",         5, 6000,  5, 18, 22, 0.90, 1.24, 15, "vps"),
        _s("bts_telecom",   "آنتن BTS/5G",           "Telecom BTS",      5, 6500,  5, 18, 20, 0.85, 1.22, 16, "vpn_relay"),
        _s("hospital_his",  "سرور بیمارستان HIS",    "Hospital HIS",     5, 5800,  5, 16, 18, 0.80, 1.30, 14),
        _s("university_main","مین‌فریم دانشگاه",     "University Main",  5, 5500,  5, 15, 19, 0.82, 1.20, 15),
        _s("smart_city",    "هاب شهر هوشمند",        "Smart City Hub",   5, 7200,  5, 20, 21, 0.88, 1.25, 18),
        _s("municipal",     "سامانه شهرداری / GIS",  "Municipal GIS",    5, 6200,  5, 17, 19, 0.84, 1.22, 16),

        # Tier 6
        _s("bank_core",     "هسته بانک / SWIFT",     "Bank Core",        6, 11000, 6, 30, 26, 0.85, 1.40, 20, "db_cluster"),
        _s("payment_gw",    "درگاه پرداخت",          "Payment Gateway",  6, 9500,  6, 28, 24, 0.82, 1.36, 18),
        _s("gov_portal",    "پرتال دولتی",           "Gov Portal",       6, 12000, 6, 32, 25, 0.88, 1.30, 24, "isp_core"),
        _s("police_cctv",   "سامانه پلیس/CCTV",      "Police Trace",     6, 10500, 6, 30, 22, 0.75, 1.18, 30),
        _s("scada_plant",   "کارخانه SCADA",         "SCADA Plant",      6, 12500, 6, 34, 28, 1.10, 1.28, 16),

        # Tier 7 — ثبت احوال و افزایشی
        _s("civil_registry","سرور ثبت احوال",        "Civil Registry",   7, 18000, 7, 45, 30, 0.90, 1.45, 28, "gov_portal"),
        _s("passport_immig","پاسپورت و مهاجرت",      "Passport & Immig", 7, 17000, 7, 45, 29, 0.88, 1.42, 26, "gov_portal"),
        _s("tax_authority", "سازمان مالیات",         "Tax Authority",    7, 16500, 7, 44, 28, 0.86, 1.44, 25),
        _s("customs_core",  "گمرک و مرز",            "Customs Core",     7, 19000, 7, 48, 31, 0.92, 1.40, 27),
        _s("power_grid",    "شبکه برق SCADA",        "Power Grid",       7, 21000, 7, 50, 33, 1.05, 1.30, 22),

        # Tier 8
        _s("aviation_atc",  "کنترل ترافیک هوایی",    "Aviation ATC",     8, 28000, 8, 65, 34, 0.90, 1.40, 30),
        _s("railway_core",  "مرکز کنترل راه‌آهن",    "Railway Dispatch", 8, 26000, 8, 62, 32, 0.88, 1.35, 28),
        _s("maritime_ais",  "بندر و AIS دریایی",     "Maritime AIS",     8, 27000, 8, 64, 33, 0.90, 1.38, 28),
        _s("military_net",  "شبکه فرماندهی نظامی",   "Military Net",     8, 35000, 8, 75, 38, 1.00, 1.45, 38, "gov_portal"),
        _s("sat_ground",    "ایستگاه زمینی ماهواره", "Sat Ground",       8, 32000, 8, 70, 36, 0.95, 1.42, 32),

        # Tier 9
        _s("supercomputer", "ابررایانه ملی",         "Supercomputer",    9, 48000, 9, 90, 42, 1.10, 1.50, 35),
        _s("ai_cluster",    "خوشه آموزش AI",         "AI Cluster",       9, 52000, 9, 95, 44, 1.15, 1.52, 32),
        _s("global_dns_root","ریشه DNS جهانی",       "Global DNS Root",  9, 58000, 9, 100,40, 0.80, 1.48, 42, "dns_cluster"),
        _s("swift_backbone","ستون فقرات SWIFT",      "SWIFT Backbone",   9, 60000, 9, 105,43, 0.92, 1.60, 38, "bank_core"),
        _s("central_bank",  "سرور بانک مرکزی",       "Central Bank",     9, 56000, 9, 100,42, 0.90, 1.58, 40, "bank_core"),

        # Tier 10
        _s("orbital_relay", "شبکه رله مداری",        "Orbital Relay",   10, 85000,10, 130,48, 0.90, 1.55, 45, "sat_ground"),
        _s("nation_backbone","ستون فقرات ملی",       "Nation Backbone", 10,120000,10, 150,55, 1.00, 1.65, 50, "civil_registry"),
    ]
}


def server_spec(code: str | None) -> ServerSpec:
    return SERVER_CATALOG.get(code or "home_pc", SERVER_CATALOG["home_pc"])


def server_upgrade_cost(spec: ServerSpec, current_level: int) -> int:
    return max(200, (spec.cost_bytes // 4) * current_level if spec.cost_bytes else 500 * current_level)


def server_upgrade_hacks(spec: ServerSpec, current_level: int) -> int:
    return 5 * current_level


def server_power(spec: ServerSpec, level: int) -> int:
    return spec.power + (level - 1) * (spec.power // 3 + 2)


def server_defense(spec: ServerSpec, level: int) -> int:
    return spec.defense + (level - 1) * (spec.defense // 4 + 1)


def server_heat_delta(spec: ServerSpec, base_heat: int) -> int:
    return max(1, int(round(base_heat * spec.heat_factor)))
