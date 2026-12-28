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
        # ── Tier 1 — سرورهای خانگی و شخصی ──────────────────────────────────
        _s("home_pc",       "سرور خانگی",            "Home Node",        1, 0,     1, 0,   0, 1.00, 1.00, 0),
        _s("raspberry",     "خوشه رزبری‌پای",       "Raspberry Hive",   1, 180,   1, 0,   2, 0.85, 1.02, 1),
        _s("old_vps",       "VPS ارزان",             "Budget VPS",       1, 350,   1, 1,   4, 0.95, 1.05, 2),
        _s("shared_host",   "هاست اشتراکی",          "Shared Hosting",   1, 240,   1, 0,   3, 0.95, 1.03, 1),
        _s("home_router",   "روتر خانگی",            "Home Router",      1, 120,   1, 0,   1, 0.80, 1.01, 1),
        _s("retro_pc",      "رایانه قدیمی BBS",      "Retro BBS",        1, 140,   1, 0,   1, 0.95, 1.04, 1),
        _s("print_server",  "سرور چاپ خانگی",        "Home Print Server", 1, 160,  1, 0,   1, 0.85, 1.01, 1),
        _s("home_cctv",     "ضبط‌کننده دوربین خانگی","Home NVR",         1, 200,   1, 0,   1, 0.85, 1.02, 1),
        _s("personal_git",  "سرور گیت شخصی",         "Personal Git",     1, 210,   1, 0,   1, 0.90, 1.02, 1),
        _s("smart_hub",     "هاب خانه هوشمند",       "Smart Home Hub",   1, 220,   1, 1,   2, 0.85, 1.03, 1),
        _s("phone_farm",    "مزرعه گوشی",            "Phone Farm",       1, 240,   1, 1,   2, 1.00, 1.05, 1),
        _s("nas_storage",   "NAS خانگی",             "Home NAS",         1, 260,   1, 1,   2, 0.90, 1.03, 2),
        _s("media_server",  "سرور مدیا Plex",        "Media Server",     1, 280,   1, 1,   2, 0.95, 1.05, 1),
        _s("mini_pc",       "مینی‌پی‌سی لبه‌ای",     "Edge Mini PC",     1, 290,   1, 1,   2, 0.90, 1.04, 2),
        _s("lan_game",      "سرور بازی LAN",         "LAN Game Server",  1, 300,   1, 1,   2, 1.02, 1.06, 2),
        _s("private_cloud", "ابر شخصی Nextcloud",    "Private Cloud",    1, 320,   1, 2,   3, 0.90, 1.05, 2),

        # ── Tier 2 — کسب‌وکار کوچک، هاست ارزان و سرویس‌های شبکه ───────────
        _s("vps",           "VPS ابری",              "Cloud VPS",        2, 700,   2, 2,   7, 0.90, 1.08, 3),
        _s("dedicated",     "سرور اختصاصی راک",      "Dedicated Rack",   2, 1100,  2, 3,  10, 0.85, 1.10, 5),
        _s("gaming_node",   "سرور بازی",             "Gaming Node",      2, 900,   2, 2,   8, 1.05, 1.12, 3),
        _s("vpn_relay",     "رله VPN/پروکسی",        "VPN Relay",        2, 950,   2, 2,   6, 0.65, 1.06, 6),
        _s("ecommerce",     "سرور فروشگاه آنلاین",   "E-Commerce",       2, 1000,  2, 3,   9, 0.92, 1.12, 4),
        _s("ftp_server",    "سرور FTP",              "FTP Server",       2, 600,   2, 2,   5, 0.90, 1.06, 3),
        _s("web_host",      "هاست وب اشتراکی",       "Web Hosting",      2, 650,   2, 2,   6, 0.88, 1.06, 3),
        _s("blog_cms",      "سرور وبلاگ/WordPress",  "Blog CMS",         2, 690,   2, 2,   6, 0.92, 1.07, 3),
        _s("dhcp_server",   "سرور DHCP",             "DHCP Server",      2, 700,   2, 2,   6, 0.85, 1.05, 4),
        _s("samba_file",    "فایل‌سرور SMB",         "SMB File Server",  2, 720,   2, 2,   6, 0.86, 1.07, 4),
        _s("irc_voice",     "سرور IRC/صوتی",         "IRC & Voice",      2, 740,   2, 2,   6, 0.90, 1.08, 3),
        _s("proxy_cache",   "پروکسی کشینگ",         "Caching Proxy",    2, 760,   2, 2,   7, 0.72, 1.08, 5),
        _s("dns_recursor",  "Resolver محلی DNS",     "Local DNS",        2, 780,   2, 3,   7, 0.82, 1.08, 4),
        _s("pos_store",     "سرور صندوق فروش",      "POS Server",       2, 820,   2, 3,   7, 0.95, 1.12, 3),
        _s("backup_smb",    "نسخه پشتیبان SOHO",    "SOHO Backup",      2, 860,   2, 2,   6, 0.80, 1.05, 5),
        _s("seedbox",       "سیدباکس خصوصی",        "Private Seedbox",  2, 880,   2, 3,   7, 0.95, 1.10, 3),
        _s("voip_pbx",      "مرکز تلفن VoIP",        "VoIP PBX",         2, 900,   2, 3,   8, 0.86, 1.10, 4),

        # ── Tier 3 — سرویس‌های سازمانی کوچک و زیرساخت شبکه ────────────────
        _s("cloud_k8s",     "خوشه Kubernetes",       "Cloud K8s",        3, 1800,  3, 5,  13, 0.82, 1.12, 7),
        _s("cdn_edge",      "گره لبه CDN",           "CDN Edge",         3, 2000,  3, 5,  12, 0.75, 1.14, 8),
        _s("dns_cluster",   "خوشه DNS",              "DNS Cluster",      3, 2200,  3, 6,  11, 0.70, 1.10, 10),
        _s("mail_relay",    "رله ایمیل/SMTP",        "Mail Relay",       3, 1600,  3, 4,  10, 0.80, 1.18, 6),
        _s("iot_botnet",    "مرکز فرمان Botnet IoT", "IoT Botnet C2",    3, 2400,  3, 7,  16, 1.15, 1.15, 4),
        _s("call_center",   "مرکز تماس / IVR",       "Call Center",      3, 1900,  3, 5,  11, 0.85, 1.14, 7),
        _s("wiki_kb",       "ویکی دانش سازمانی",     "Knowledge Wiki",   3, 1600,  3, 4,  10, 0.88, 1.10, 6),
        _s("helpdesk",      "میز پشتیبانی Helpdesk", "Helpdesk",         3, 1700,  3, 4,  10, 0.88, 1.14, 6),
        _s("ad_server",     "کنترل‌کننده دامنه AD",  "AD Domain Ctrl",   3, 1800,  3, 5,  11, 0.82, 1.13, 8),
        _s("ldap_auth",     "احراز هویت LDAP",       "LDAP Auth",        3, 1900,  3, 5,  11, 0.80, 1.12, 9),
        _s("git_forge",     "میزبانی کد Git",        "Git Forge",        3, 1950,  3, 5,  11, 0.88, 1.13, 8),
        _s("crm_server",    "سرور CRM",              "CRM Server",       3, 2000,  3, 5,  12, 0.90, 1.15, 7),
        _s("video_conf",    "سرور کنفرانس ویدیویی",  "Video Conferencing", 3, 2100, 3, 5, 12, 0.92, 1.15, 7),
        _s("exchange_mail", "اکسچنج ایمیل سازمانی",  "Exchange Mail",    3, 2150,  3, 5,  12, 0.84, 1.18, 8),
        _s("erp_small",     "ERP کسب‌وکار کوچک",     "Small ERP",        3, 2200,  3, 6,  13, 0.90, 1.16, 7),
        _s("monitor_noc",   "پایش NOC",              "NOC Monitoring",   3, 2300,  3, 6,  13, 0.85, 1.14, 9),
        _s("radius_billing", "RADIUS و بیلینگ ISP",  "ISP RADIUS",       3, 2350,  3, 6,  13, 0.85, 1.14, 9),
        _s("docker_host",   "میزبان کانتینر Docker", "Docker Host",      3, 2400,  3, 6,  14, 0.90, 1.14, 8),

        # ── Tier 4 — میزبانی میان‌رده، PaaS و سرویس‌های اینترنتی ───────────
        _s("db_cluster",    "خوشه دیتابیس",          "DB Cluster",       4, 3400,  4, 10, 15, 0.85, 1.22, 10),
        _s("backup_vault",  "گنجینه پشتیبان",        "Backup Vault",     4, 3600,  4, 10, 12, 0.70, 1.16, 14),
        _s("ci_cd",         "مزرعه CI/CD",           "CI/CD Farm",       4, 3200,  4, 9,  17, 1.00, 1.14, 8),
        _s("crypto_node",   "گره اعتبارسنجی کریپتو", "Crypto Validator", 4, 4200,  4, 12, 14, 0.95, 1.28, 11),
        _s("tor_relay",     "رله تاریک/Tor",         "Tor Relay",        4, 3800,  4, 11, 13, 0.60, 1.12, 16),
        _s("reverse_proxy", "پروکسی معکوس Nginx",    "Reverse Proxy",    4, 3000,  4, 8,  13, 0.78, 1.15, 11),
        _s("load_balancer", "متعادل‌کننده بار L4/L7", "Load Balancer",   4, 3200,  4, 9,  14, 0.80, 1.16, 12),
        _s("redis_cache",   "کش Redis",              "Redis Cache",      4, 3300,  4, 9,  14, 0.80, 1.18, 10),
        _s("ci_runner",     "اجراکننده CI Runner",   "CI Runner Farm",   4, 3400,  4, 9,  15, 0.95, 1.15, 9),
        _s("container_reg", "رجیستری کانتینر",      "Container Registry", 4, 3500, 4, 9, 14, 0.85, 1.14, 12),
        _s("mq_cluster",    "صف پیام RabbitMQ",      "Message Queue",    4, 3600,  4, 9,  15, 0.85, 1.17, 11),
        _s("ticketing_sys", "سامانه بلیت‌فروشی",     "Ticketing",        4, 3700,  4, 10, 14, 0.90, 1.18, 11),
        _s("object_store",  "ذخیره‌ساز شیئی S3",     "Object Storage",   4, 3800,  4, 10, 14, 0.78, 1.16, 13),
        _s("game_backend",  "بک‌اند بازی آنلاین",    "Online Game Backend", 4, 3900, 4, 11, 15, 1.02, 1.22, 9),
        _s("search_engine", "خوشه جستجو Elasticsearch", "Search Cluster", 4, 4000, 4, 11, 16, 0.95, 1.20, 10),
        _s("stream_media",  "استریم ویدیو منطقه‌ای", "Regional Streaming", 4, 4100, 4, 11, 15, 1.00, 1.22, 9),
        _s("marketplace",   "پلتفرم فروشگاهی بزرگ", "Marketplace",      4, 4300,  4, 12, 16, 0.92, 1.24, 10),

        # ── Tier 5 — سازمانی منطقه‌ای، اپراتور و زیرساخت شهری ──────────────
        _s("isp_core",      "هسته ISP",              "ISP Core",         5, 6000,  5, 18, 22, 0.90, 1.24, 15, "vps"),
        _s("bts_telecom",   "آنتن BTS/5G",           "Telecom BTS",      5, 6500,  5, 18, 20, 0.85, 1.22, 16, "vpn_relay"),
        _s("hospital_his",  "سرور بیمارستان HIS",    "Hospital HIS",     5, 5800,  5, 16, 18, 0.80, 1.30, 14),
        _s("university_main","مین‌فریم دانشگاه",     "University Main",  5, 5500,  5, 15, 19, 0.82, 1.20, 15),
        _s("smart_city",    "هاب شهر هوشمند",        "Smart City Hub",   5, 7200,  5, 20, 21, 0.88, 1.25, 18),
        _s("municipal",     "سامانه شهرداری / GIS",  "Municipal GIS",    5, 6200,  5, 17, 19, 0.84, 1.22, 16),
        _s("travel_booking","سامانه رزرو هتل/سفر",   "Travel Booking",   5, 5100,  5, 14, 16, 0.90, 1.20, 12),
        _s("cdn_regional",  "CDN منطقه‌ای",          "Regional CDN",     5, 5300,  5, 15, 17, 0.78, 1.20, 16, "cdn_edge"),
        _s("vdi_desktop",   "دسکتاپ مجازی VDI",      "VDI Farm",         5, 5400,  5, 15, 17, 0.86, 1.16, 13),
        _s("sdn_fabric",    "شبکه نرم‌افزاری SDN",   "SDN Fabric",       5, 5600,  5, 16, 17, 0.82, 1.18, 15),
        _s("hr_payroll",    "سیستم حقوق و دستمزد",   "HR & Payroll",     5, 5700,  5, 16, 17, 0.88, 1.22, 13),
        _s("iot_platform",  "پلتفرم IoT سازمانی",    "Enterprise IoT",   5, 5900,  5, 17, 18, 0.94, 1.20, 12),
        _s("vm_hypervisor", "میزبان مجازی‌سازی VMware", "VM Hypervisor", 5, 6000,  5, 17, 19, 0.86, 1.18, 14),
        _s("logistics_wms", "انبارداری و لجستیک WMS", "Logistics WMS",   5, 6300,  5, 17, 18, 0.92, 1.20, 13),
        _s("regional_access_net", "شبکه دسترسی استانی", "Regional Access Net", 5, 6500, 5, 18, 18, 0.86, 1.18, 16, "isp_core"),
        _s("insurance_core","هسته بیمه",             "Insurance Core",   5, 6800,  5, 19, 19, 0.88, 1.28, 14),
        _s("erp_enterprise","ERP سازمانی SAP",       "Enterprise ERP",   5, 6900,  5, 19, 20, 0.90, 1.24, 14),
        _s("data_warehouse","انبار داده تحلیلی",     "Data Warehouse",   5, 7100,  5, 20, 20, 0.88, 1.26, 14),

        # ── Tier 6 — هسته‌های ملی، بانکی و نهادی ─────────────────────────
        _s("bank_core",     "هسته بانک / SWIFT",     "Bank Core",        6, 11000, 6, 30, 26, 0.85, 1.40, 20, "db_cluster"),
        _s("payment_gw",    "درگاه پرداخت",          "Payment Gateway",  6, 9500,  6, 28, 24, 0.82, 1.36, 18),
        _s("gov_portal",    "پرتال دولتی",           "Gov Portal",       6, 12000, 6, 32, 25, 0.88, 1.30, 24, "isp_core"),
        _s("police_cctv",   "سامانه پلیس/CCTV",      "Police Trace",     6, 10500, 6, 30, 22, 0.75, 1.18, 30),
        _s("scada_plant",   "کارخانه SCADA",         "SCADA Plant",      6, 12500, 6, 34, 28, 1.10, 1.28, 16),
        _s("university_lms","سامانه آموزش مجازی",    "University LMS",   6, 9000,  6, 22, 23, 0.88, 1.30, 16),
        _s("pension_fund",  "صندوق بازنشستگی",       "Pension Fund",     6, 9300,  6, 23, 24, 0.88, 1.34, 17),
        _s("national_ehr",  "پرونده الکترونیک سلامت","National EHR",     6, 9500,  6, 24, 24, 0.85, 1.38, 18),
        _s("postal_core",   "هسته پست ملی",          "Postal Core",      6, 9800,  6, 24, 24, 0.88, 1.28, 18),
        _s("card_switch",   "سوئیچ کارت بانکی",      "Card Switch",      6, 10000, 6, 25, 25, 0.86, 1.38, 19),
        _s("e_customs",     "سامانه گمرک الکترونیک", "e-Customs",        6, 10400, 6, 25, 25, 0.90, 1.32, 19),
        _s("research_nren", "شبکه پژوهشی NREN",      "Research Network", 6, 11000, 6, 25, 25, 0.84, 1.26, 20),
        _s("stock_exchange","هسته معاملات بورس",     "Stock Exchange",   6, 11500, 6, 27, 27, 0.88, 1.42, 18),
        _s("election_sys",  "سامانه رأی‌گیری الکترونیک", "Election System", 6, 11800, 6, 26, 26, 0.90, 1.34, 22),
        _s("clearing_house","اتاق پایاپای",          "Clearing House",   6, 12000, 6, 27, 27, 0.88, 1.40, 20),
        _s("national_isp_backbone", "ستون فقرات ISP ملی", "National ISP Backbone", 6, 12500, 6, 26, 26, 0.86, 1.26, 22, "isp_core"),
        _s("ims_core",      "هسته IMS/VoLTE",        "IMS Core",         6, 13000, 6, 28, 28, 0.88, 1.30, 20, "bts_telecom"),

        # ── Tier 7 — ثبت احوال و سامانه‌های دولتی/عمومی ───────────────────
        _s("civil_registry","سرور ثبت احوال",        "Civil Registry",   7, 18000, 7, 45, 30, 0.90, 1.45, 28, "gov_portal"),
        _s("passport_immig","پاسپورت و مهاجرت",      "Passport & Immig", 7, 17000, 7, 45, 29, 0.88, 1.42, 26, "gov_portal"),
        _s("tax_authority", "سازمان مالیات",         "Tax Authority",    7, 16500, 7, 44, 28, 0.86, 1.44, 25),
        _s("customs_core",  "گمرک و مرز",            "Customs Core",     7, 19000, 7, 48, 31, 0.92, 1.40, 27),
        _s("power_grid",    "شبکه برق SCADA",        "Power Grid",       7, 21000, 7, 50, 33, 1.05, 1.30, 22),
        _s("census_stats",  "مرکز آمار و سرشماری",   "Census & Statistics", 7, 14500, 7, 40, 26, 0.88, 1.32, 20),
        _s("air_quality",   "پایش کیفیت هوا",        "Air Quality Network", 7, 15000, 7, 40, 27, 0.86, 1.26, 20),
        _s("vehicle_registry","سامانه خودرو و پلاک", "Vehicle Registry", 7, 15000, 7, 41, 27, 0.86, 1.36, 22),
        _s("health_ministry","داده‌های وزارت بهداشت", "Health Ministry", 7, 15500, 7, 42, 27, 0.86, 1.40, 22),
        _s("land_registry", "ثبت املاک و اسناد",     "Land Registry",    7, 16000, 7, 42, 28, 0.86, 1.38, 24),
        _s("utility_billing","صورت‌حساب آب/برق/گاز", "Utility Billing",  7, 16500, 7, 43, 28, 0.88, 1.34, 22),
        _s("social_security","تأمین اجتماعی",        "Social Security",  7, 17000, 7, 44, 29, 0.88, 1.42, 22),
        _s("emergency_dispatch", "مرکز فوریت‌های ۱۱۲", "Emergency Dispatch", 7, 17000, 7, 44, 29, 0.84, 1.34, 26),
        _s("urban_transit", "حمل‌ونقل شهری",         "Urban Transit",    7, 17500, 7, 43, 28, 0.88, 1.30, 24),
        _s("judiciary_sys", "سامانه قضایی/دادگستری", "Judiciary System", 7, 18500, 7, 46, 30, 0.88, 1.38, 26),
        _s("water_scada",   "SCADA تصفیه آب",        "Water Utility SCADA", 7, 19000, 7, 46, 30, 1.02, 1.28, 20),
        _s("national_pki",  "زیرساخت کلید عمومی PKI", "National PKI",    7, 20000, 7, 48, 31, 0.82, 1.36, 30),

        # ── Tier 8 — حمل‌ونقل حیاتی، دفاعی و امنیتی ───────────────────────
        _s("aviation_atc",  "کنترل ترافیک هوایی",    "Aviation ATC",     8, 28000, 8, 65, 34, 0.90, 1.40, 30),
        _s("railway_core",  "مرکز کنترل راه‌آهن",    "Railway Dispatch", 8, 26000, 8, 62, 32, 0.88, 1.35, 28),
        _s("maritime_ais",  "بندر و AIS دریایی",     "Maritime AIS",     8, 27000, 8, 64, 33, 0.90, 1.38, 28),
        _s("military_net",  "شبکه فرماندهی نظامی",   "Military Net",     8, 35000, 8, 75, 38, 1.00, 1.45, 38, "gov_portal"),
        _s("sat_ground",    "ایستگاه زمینی ماهواره", "Sat Ground",       8, 32000, 8, 70, 36, 0.95, 1.42, 32),
        _s("highway_tolling","سامانه عوارض آزادراه", "Highway Tolling",  8, 23000, 8, 56, 30, 0.86, 1.28, 24),
        _s("metro_control", "کنترل خطوط مترو",       "Metro Control",    8, 24000, 8, 58, 31, 0.88, 1.32, 26),
        _s("rail_signaling","سیگنالینگ ریلی ETCS",   "Rail Signaling",   8, 25000, 8, 59, 31, 0.88, 1.32, 26),
        _s("port_terminal", "ترمینال بندر",          "Port Terminal OS", 8, 26000, 8, 60, 33, 0.88, 1.36, 28),
        _s("border_control","کنترل گذرنامه مرزی",    "Border Control",   8, 27000, 8, 62, 34, 0.84, 1.36, 32),
        _s("coastal_surveillance", "مراقبت دریایی ساحلی", "Coastal Surveillance", 8, 29000, 8, 64, 35, 0.86, 1.36, 34),
        _s("air_surveillance_radar", "رادار مراقبت پرواز", "Air Surveillance Radar", 8, 31000, 8, 67, 35, 0.86, 1.34, 32),
        _s("defense_logistics", "لجستیک نیروهای مسلح", "Defense Logistics", 8, 33000, 8, 69, 36, 0.88, 1.34, 36),
        _s("gnss_control",  "کنترل ناوبری ماهواره‌ای", "GNSS Control",   8, 34000, 8, 70, 36, 0.86, 1.36, 36),
        _s("air_defense_radar", "رادار پدافند هوایی", "Air Defense Radar", 8, 36000, 8, 72, 38, 0.88, 1.38, 40),
        _s("air_defense_c2", "مرکز فرمان پدافند",    "Air Defense C2",   8, 37000, 8, 73, 39, 0.88, 1.38, 42),
        _s("cyber_command", "فرماندهی سایبری",       "Cyber Command",    8, 38000, 8, 75, 40, 0.90, 1.44, 42),

        # ── Tier 9 — ابررایانه، انرژی، مالی و علمی ملی ────────────────────
        _s("supercomputer", "ابررایانه ملی",         "Supercomputer",    9, 48000, 9, 90, 42, 1.10, 1.50, 35),
        _s("ai_cluster",    "خوشه آموزش AI",         "AI Cluster",       9, 52000, 9, 95, 44, 1.15, 1.52, 32),
        _s("global_dns_root","ریشه DNS جهانی",       "Global DNS Root",  9, 58000, 9, 100, 40, 0.80, 1.48, 42, "dns_cluster"),
        _s("swift_backbone","ستون فقرات SWIFT",      "SWIFT Backbone",   9, 60000, 9, 105, 43, 0.92, 1.60, 38, "bank_core"),
        _s("central_bank",  "سرور بانک مرکزی",       "Central Bank",     9, 56000, 9, 100, 42, 0.90, 1.58, 40, "bank_core"),
        _s("genomics_cluster", "خوشه ژنومیک",        "Genomics Cluster", 9, 48000, 9, 88, 40, 1.00, 1.46, 30),
        _s("dam_control",   "کنترل سد و نیروگاه آبی", "Dam Control",     9, 49000, 9, 88, 40, 1.02, 1.30, 34),
        _s("fuel_pipeline", "خط لوله سوخت SCADA",    "Fuel Pipeline SCADA", 9, 50000, 9, 90, 41, 1.08, 1.30, 34),
        _s("weather_super", "ابررایانه هواشناسی",    "Weather Supercomputer", 9, 52000, 9, 92, 41, 1.05, 1.42, 34),
        _s("offshore_platform", "سکوی نفت و گاز",    "Offshore Platform", 9, 53000, 9, 92, 41, 1.05, 1.36, 34),
        _s("refinery_dcs",  "DCS پالایشگاه",         "Refinery DCS",     9, 55000, 9, 94, 42, 1.08, 1.32, 36),
        _s("mission_control","مرکز کنترل مأموریت فضایی", "Mission Control", 9, 58000, 9, 96, 42, 0.92, 1.44, 40),
        _s("interbank_net", "شبکه بین‌بانکی",        "Interbank Network", 9, 57000, 9, 95, 42, 0.88, 1.48, 42),
        _s("national_treasury", "خزانه‌داری ملی",    "National Treasury", 9, 61000, 9, 98, 43, 0.88, 1.50, 44),
        _s("particle_accel", "کنترل شتاب‌دهنده ذرات", "Particle Accelerator", 9, 62000, 9, 100, 44, 1.05, 1.32, 42),
        _s("fusion_lab",    "کنترل راکتور همجوشی",   "Fusion Reactor Control", 9, 64000, 9, 102, 45, 1.08, 1.34, 40),
        _s("nuclear_plant", "کنترل نیروگاه هسته‌ای", "Nuclear Plant I&C", 9, 66000, 9, 105, 46, 1.06, 1.32, 44),

        # ── Tier 10 — ستون فقرات ملی و زیرساخت جهانی ──────────────────────
        _s("orbital_relay", "شبکه رله مداری",        "Orbital Relay",   10, 85000, 10, 130, 48, 0.90, 1.55, 45, "sat_ground"),
        _s("nation_backbone","ستون فقرات ملی",       "Nation Backbone", 10, 120000, 10, 150, 55, 1.00, 1.65, 50, "civil_registry"),
        _s("reinsurance_hub", "بیمه اتکایی جهانی",   "Global Reinsurance", 10, 78000, 10, 115, 47, 0.88, 1.58, 44),
        _s("global_cdn_hub","هاب اصلی CDN جهانی",    "Global CDN Hub",  10, 90000, 10, 120, 48, 0.85, 1.50, 46, "cdn_edge"),
        _s("ixp_peering",   "نقطه تبادل ترافیک IXP", "Internet Exchange", 10, 95000, 10, 122, 50, 0.88, 1.52, 48),
        _s("dth_broadcast", "پخش ماهواره‌ای DTH",    "DTH Broadcast",   10, 100000, 10, 125, 50, 0.86, 1.52, 46),
        _s("anycast_root_mirror", "میرور ریشه DNS (Anycast)", "Anycast Root Mirror", 10, 105000, 10, 128, 52, 0.85, 1.52, 52, "dns_cluster"),
        _s("submarine_landing", "ایستگاه کابل زیردریایی", "Submarine Cable Station", 10, 108000, 10, 130, 51, 0.86, 1.46, 52),
        _s("tld_registry",  "رجیستری دامنه TLD",     "TLD Registry",    10, 110000, 10, 128, 52, 0.86, 1.56, 50, "dns_cluster"),
        _s("tier1_backbone","ستون فقرات AS بین‌المللی", "Tier-1 AS Backbone", 10, 115000, 10, 135, 54, 0.92, 1.56, 48, "isp_core"),
        _s("gov_cloud_national", "ابر دولتی ملی",    "National Gov Cloud", 10, 120000, 10, 135, 54, 0.88, 1.50, 54, "gov_portal"),
        _s("root_ca",       "مرجع صدور گواهی ریشه",  "Root Certificate Authority", 10, 125000, 10, 132, 50, 0.85, 1.50, 58, "global_dns_root"),
        _s("global_payment_net", "شبکه پرداخت جهانی", "Global Payment Network", 10, 125000, 10, 138, 52, 0.90, 1.66, 50, "payment_gw"),
        _s("hyperscale_region", "منطقه ابری هایپراسکیل", "Hyperscale Cloud Region", 10, 130000, 10, 140, 56, 0.95, 1.54, 48, "cloud_k8s"),
        _s("gpu_datacenter", "دیتاسنتر GPU",         "GPU Datacenter",  10, 135000, 10, 142, 56, 1.15, 1.56, 46),
        _s("ai_inference_center", "مرکز استنتاج هوش مصنوعی", "AI Inference Center", 10, 140000, 10, 148, 57, 1.12, 1.58, 44, "ai_cluster"),

        # ── Tier 11 — هسته اینترنت جهانی: ۱۳ ریشه DNS + سرویس‌های غول‌پیکر ─
        _s("root_a",        "ریشه DNS جهانی A",      "DNS Root A · Verisign", 11, 140000, 11, 170, 58, 0.82, 1.60, 56, "global_dns_root"),
        _s("root_b",        "ریشه DNS جهانی B",      "DNS Root B · USC-ISI",  11, 141000, 11, 171, 58, 0.82, 1.60, 56, "global_dns_root"),
        _s("root_c",        "ریشه DNS جهانی C",      "DNS Root C · Cogent",   11, 142000, 11, 171, 59, 0.82, 1.60, 56, "global_dns_root"),
        _s("root_d",        "ریشه DNS جهانی D",      "DNS Root D · UMD",      11, 143000, 11, 172, 59, 0.83, 1.61, 57, "global_dns_root"),
        _s("root_e",        "ریشه DNS جهانی E",      "DNS Root E · NASA",     11, 144000, 11, 173, 59, 0.83, 1.61, 57, "global_dns_root"),
        _s("root_f",        "ریشه DNS جهانی F",      "DNS Root F · ISC",      11, 145000, 11, 173, 60, 0.83, 1.61, 57, "global_dns_root"),
        _s("root_g",        "ریشه DNS جهانی G",      "DNS Root G · US DoD",   11, 146000, 11, 174, 60, 0.84, 1.62, 58, "global_dns_root"),
        _s("root_h",        "ریشه DNS جهانی H",      "DNS Root H · US Army",  11, 147000, 11, 175, 60, 0.84, 1.62, 58, "global_dns_root"),
        _s("root_i",        "ریشه DNS جهانی I",      "DNS Root I · Netnod",   11, 148000, 11, 175, 61, 0.84, 1.62, 58, "global_dns_root"),
        _s("root_j",        "ریشه DNS جهانی J",      "DNS Root J · Verisign", 11, 149000, 11, 176, 61, 0.85, 1.63, 59, "global_dns_root"),
        _s("root_k",        "ریشه DNS جهانی K",      "DNS Root K · RIPE NCC", 11, 150000, 11, 177, 61, 0.85, 1.63, 59, "global_dns_root"),
        _s("root_l",        "ریشه DNS جهانی L",      "DNS Root L · ICANN",    11, 151000, 11, 177, 62, 0.85, 1.63, 59, "global_dns_root"),
        _s("root_m",        "ریشه DNS جهانی M",      "DNS Root M · WIDE",     11, 152000, 11, 178, 62, 0.86, 1.64, 60, "global_dns_root"),
        _s("ixp_mega",      "ابرتبادل IXP جهانی",    "Global IXP Fabric", 11, 160000, 11, 180, 60, 0.86, 1.66, 54),
        _s("bgp_control",   "کنترل‌گر مسیریابی BGP", "Global BGP Control", 11, 175000, 11, 184, 62, 0.84, 1.64, 58, "tier1_backbone"),
        _s("anycast_dns",   "شبکه Anycast DNS",      "Anycast DNS",     11, 165000, 11, 182, 59, 0.82, 1.64, 60, "anycast_root_mirror"),
        _s("rpki_infra",    "زیرساخت RPKI/ROA",      "RPKI Infrastructure", 11, 150000, 11, 176, 57, 0.82, 1.58, 60),
        _s("ntp_core",      "هسته زمان NTP",         "NTP Stratum-0",   11, 145000, 11, 174, 56, 0.80, 1.58, 58),
        _s("global_search", "موتور جستجوی جهانی",    "Global Search Engine", 11, 190000, 11, 188, 64, 1.00, 1.74, 52, "search_engine"),
        _s("social_graph",  "گراف شبکه اجتماعی جهانی", "Global Social Graph", 11, 185000, 11, 186, 64, 1.02, 1.76, 50, "hyperscale_region"),
        _s("global_video",  "پلتفرم ویدیوی جهانی",   "Global Video Platform", 11, 180000, 11, 184, 62, 1.02, 1.74, 52, "global_cdn_hub"),
        _s("app_store",     "فروشگاه اپلیکیشن جهانی", "Global App Store", 11, 170000, 11, 182, 60, 0.92, 1.68, 56),
        _s("cloud_control", "کنترل‌پلن ابری جهانی",  "Cloud Control Plane", 11, 195000, 11, 190, 64, 0.88, 1.68, 60, "hyperscale_region"),
        _s("global_mail",   "ستون فقرات ایمیل جهانی", "Global Mail Backbone", 11, 155000, 11, 178, 58, 0.84, 1.68, 58, "mail_relay"),

        # ── Tier 12 — ابر هایپراسکیل و فابریک دیتاسنتر ────────────────────
        _s("avail_zone",    "منطقه دسترس‌پذیری",     "Availability Zone", 12, 210000, 12, 196, 64, 0.86, 1.66, 58),
        _s("region_mesh",   "مش منطقه‌ای ابر",       "Multi-Region Mesh", 12, 240000, 12, 202, 66, 0.88, 1.68, 60),
        _s("sdn_controller","کنترل‌گر SDN ابری",     "Cloud SDN Controller", 12, 225000, 12, 200, 65, 0.86, 1.64, 62, "sdn_fabric"),
        _s("hypervisor_fleet", "ناوگان هایپروایزر",  "Hypervisor Fleet", 12, 230000, 12, 202, 66, 0.88, 1.66, 60, "vm_hypervisor"),
        _s("k8s_global_mesh", "مش کوبرنتیز جهانی",   "Global K8s Mesh", 12, 245000, 12, 206, 68, 0.90, 1.68, 58, "cloud_k8s"),
        _s("object_global", "ذخیره‌ساز شیئی جهانی",  "Global Object Storage", 12, 255000, 12, 208, 67, 0.86, 1.72, 62, "object_store"),
        _s("db_distributed_global", "دیتابیس توزیع‌شده جهانی", "Globally Distributed DB", 12, 270000, 12, 212, 70, 0.90, 1.76, 60, "db_cluster"),
        _s("cache_global",  "کش جهانی چندمنطقه‌ای", "Global Cache Mesh", 12, 200000, 12, 194, 62, 0.84, 1.64, 58, "redis_cache"),
        _s("event_bus_global", "صف رویداد جهانی",   "Global Event Bus", 12, 215000, 12, 198, 64, 0.88, 1.66, 58, "mq_cluster"),
        _s("telemetry_lake","دریاچه تله‌متری ابر",   "Cloud Telemetry Lake", 12, 220000, 12, 200, 65, 0.88, 1.70, 56),
        _s("cloud_billing", "سیستم صورتحساب ابر",    "Cloud Metering & Billing", 12, 205000, 12, 196, 62, 0.90, 1.72, 54),
        _s("global_iam",    "هویت جهانی IAM",       "Global IAM",      12, 260000, 12, 210, 68, 0.86, 1.72, 64, "ldap_auth"),
        _s("secrets_vault", "خزانه اسرار ابری",     "Cloud Secrets Vault", 12, 235000, 12, 204, 66, 0.84, 1.74, 64),
        _s("serverless_edge", "شبکه Serverless لبه", "Serverless Edge Fabric", 12, 250000, 12, 208, 68, 0.86, 1.70, 58),

        # ── Tier 13 — مالی و تسویه جهانی ──────────────────────────────────
        _s("rtgs_settlement", "تسویه ناخالص RTGS",   "RTGS Settlement", 13, 360000, 13, 238, 74, 0.88, 1.82, 68, "central_bank"),
        _s("ach_clearing",  "پایاپای ACH",          "ACH Clearing",    13, 330000, 13, 232, 72, 0.86, 1.80, 66),
        _s("fx_matching",   "موتور تطبیق ارز جهانی", "Global FX Matching", 13, 350000, 13, 236, 74, 0.86, 1.84, 66),
        _s("bond_settlement", "تسویه اوراق قرضه",    "Bond Settlement", 13, 320000, 13, 230, 71, 0.86, 1.80, 64),
        _s("derivatives_ccp", "اتاق پایاپای مشتقه",  "Derivatives CCP", 13, 380000, 13, 242, 76, 0.88, 1.84, 68),
        _s("imf_data_hub",  "داده‌های مالی بین‌المللی", "IMF Data Hub", 13, 310000, 13, 228, 70, 0.86, 1.78, 64),
        _s("global_treasury", "خزانه‌داری جهانی",    "Global Treasury", 13, 340000, 13, 234, 73, 0.86, 1.82, 66),
        _s("card_network",  "شبکه کارت بین‌المللی",  "Global Card Network", 13, 390000, 13, 244, 77, 0.88, 1.86, 68, "card_switch"),
        _s("swift_gpi",     "رهگیری پرداخت SWIFT gpi", "SWIFT gpi Tracker", 13, 370000, 13, 240, 75, 0.86, 1.84, 70, "swift_backbone"),
        _s("aml_engine",    "موتور مبارزه با پولشویی", "AML Engine",    13, 305000, 13, 228, 70, 0.88, 1.80, 66),
        _s("kyc_registry",  "رجیستری هویت مشتریان KYC", "KYC Registry", 13, 300000, 13, 226, 69, 0.86, 1.80, 68),
        _s("custody_hsm",   "امنیت دارایی HSM",      "Custody HSM Grid", 13, 400000, 13, 246, 78, 0.84, 1.86, 72, "crypto_node"),
        _s("cbdc_ledger",   "دفتر کل ارز دیجیتال بانک مرکزی", "CBDC Ledger", 13, 395000, 13, 246, 77, 0.86, 1.88, 70),
        _s("global_reinsurance", "هسته بیمه اتکایی جهانی", "Global Reinsurance Core", 13, 315000, 13, 230, 71, 0.86, 1.82, 64),

        # ── Tier 14 — مخابرات جهانی، ماهواره و فیبر بین‌قاره‌ای ────────────
        _s("subsea_cable_net", "شبکه کابل‌های زیردریایی", "Subsea Cable Network", 14, 480000, 14, 276, 81, 0.86, 1.84, 74, "submarine_landing"),
        _s("sat_constellation_ops", "کنترل صورت فلکی ماهواره‌ای", "Satellite Constellation Ops", 14, 540000, 14, 288, 85, 0.88, 1.88, 74, "gnss_control"),
        _s("leo_gateway",   "گیت‌وی اینترنت ماهواره‌ای LEO", "LEO Internet Gateway", 14, 500000, 14, 280, 82, 0.88, 1.86, 72, "orbital_relay"),
        _s("geo_comms_sat", "کنترل ماهواره مخابراتی GEO", "GEO Comms Satellite", 14, 520000, 14, 284, 84, 0.86, 1.86, 74),
        _s("fiveg_core_global", "هسته 5G جهانی",     "Global 5G Core",  14, 460000, 14, 272, 80, 0.88, 1.82, 72, "ims_core"),
        _s("ss7_hub",       "هاب سیگنالینگ SS7",     "SS7 Signaling Hub", 14, 430000, 14, 266, 77, 0.84, 1.82, 74),
        _s("diameter_hub",  "هاب Diameter/LTE",      "Diameter Hub",    14, 440000, 14, 268, 78, 0.84, 1.82, 72),
        _s("roaming_exchange", "مرکز تبادل رومینگ",   "Roaming Exchange", 14, 425000, 14, 264, 76, 0.84, 1.80, 70),
        _s("sms_hub",       "مرکز پیامک جهانی",      "Global SMS Hub",  14, 435000, 14, 266, 77, 0.86, 1.84, 68),
        _s("voip_backbone", "ستون فقرات VoIP بین‌المللی", "International VoIP Backbone", 14, 450000, 14, 270, 79, 0.86, 1.82, 70),
        _s("broadcast_uplink", "آپلینک پخش تلویزیونی", "Broadcast Uplink", 14, 470000, 14, 274, 80, 0.86, 1.80, 70, "dth_broadcast"),
        _s("intercont_fiber", "شبکه فیبر بین‌قاره‌ای", "Intercontinental Fiber", 14, 560000, 14, 292, 87, 0.86, 1.86, 78, "tier1_backbone"),
        _s("cdn_global_edge", "لبه CDN بین‌المللی",  "International CDN Edge", 14, 455000, 14, 272, 79, 0.84, 1.84, 72, "global_cdn_hub"),
        _s("cgnat_carrier", "CGNAT اپراتور",         "Carrier-Grade NAT", 14, 420000, 14, 262, 76, 0.86, 1.78, 72),

        # ── Tier 15 — فضا، ناوبری ماهواره‌ای و بازدارندگی ─────────────────
        _s("gnss_master",   "ایستگاه کنترل اصلی GNSS", "GNSS Master Control", 15, 700000, 15, 322, 88, 0.88, 1.92, 82, "gnss_control"),
        _s("launch_center", "مرکز پرتاب فضایی",      "Space Launch Center", 15, 660000, 15, 316, 86, 0.90, 1.86, 80),
        _s("range_safety",  "ایمنی و رهگیری پرتاب",  "Launch Range Safety", 15, 620000, 15, 310, 84, 0.88, 1.86, 80),
        _s("deep_space_net","شبکه فضای عمیق DSN",    "Deep Space Network", 15, 800000, 15, 344, 94, 0.86, 1.94, 88, "sat_ground"),
        _s("space_station_ctrl", "کنترل ایستگاه فضایی", "Space Station Control", 15, 730000, 15, 328, 89, 0.88, 1.92, 84, "orbital_relay"),
        _s("mars_relay",    "رله مریخی مدارگرد",     "Mars Orbital Relay", 15, 790000, 15, 340, 93, 0.86, 1.94, 86, "orbital_relay"),
        _s("lunar_gateway", "درگاه قمری",            "Lunar Gateway",   15, 760000, 15, 334, 91, 0.88, 1.94, 84, "orbital_relay"),
        _s("earth_observation", "پردازش تصاویر سنجش از دور", "Earth Observation Center", 15, 640000, 15, 314, 85, 0.86, 1.90, 76, "sat_ground"),
        _s("weather_sat_center", "مرکز داده ماهواره هواشناسی", "Weather Satellite Center", 15, 610000, 15, 308, 84, 0.86, 1.86, 76),
        _s("space_situational", "پایش زباله‌های فضایی", "Space Situational Awareness", 15, 670000, 15, 318, 87, 0.86, 1.88, 82),
        _s("hypersonic_tracking", "ردیابی هایپرسونیک", "Hypersonic Tracking", 15, 780000, 15, 338, 92, 0.88, 1.86, 88, "air_defense_radar"),
        _s("missile_warning","هشدار اولیه موشکی",    "Missile Early Warning", 15, 820000, 15, 348, 96, 0.88, 1.90, 90, "military_net"),
        _s("strategic_command", "فرماندهی راهبردی",  "Strategic Command C2", 15, 840000, 15, 350, 96, 0.90, 1.92, 92, "military_net"),
        _s("quantum_sat",   "ماهواره رمزنگاری کوانتومی", "Quantum Comms Satellite", 15, 720000, 15, 326, 89, 0.84, 1.90, 84),

        # ── Tier 16 — انرژی، صنعت و زیرساخت حیاتی قاره‌ای/جهانی ───────────
        _s("global_power_dispatch", "دیسپاچینگ شبکه برق جهانی", "Global Power Dispatch", 16, 950000, 16, 376, 97, 1.00, 1.92, 88, "power_grid"),
        _s("nuclear_fleet_c2", "فرماندهی نیروگاه‌های هسته‌ای", "Nuclear Fleet C2", 16, 1100000, 16, 400, 102, 1.00, 1.94, 94, "nuclear_plant"),
        _s("smart_grid_ami", "هسته کنتور هوشمند AMI", "Smart Grid AMI Head-End", 16, 880000, 16, 366, 93, 0.94, 1.88, 84, "power_grid"),
        _s("continental_gas_grid", "کنترل شبکه گاز قاره‌ای", "Continental Gas Grid", 16, 920000, 16, 372, 96, 1.02, 1.90, 86, "fuel_pipeline"),
        _s("national_water_grid", "شبکه آب هوشمند ملی", "National Water Grid", 16, 860000, 16, 362, 92, 0.96, 1.86, 84, "water_scada"),
        _s("oil_prod_coord", "هماهنگی تولید نفت",    "Oil Production Coordination", 16, 900000, 16, 370, 95, 0.98, 1.94, 82, "offshore_platform"),
        _s("lng_terminal",  "ترمینال LNG",           "LNG Terminal Control", 16, 940000, 16, 374, 97, 1.00, 1.92, 86),
        _s("global_mining_ops", "دیسپاچ معادن جهانی", "Global Mining Dispatch", 16, 870000, 16, 364, 93, 1.00, 1.94, 80),
        _s("semicon_fab_core", "هسته کارخانه نیمه‌هادی", "Semiconductor Fab Core", 16, 1120000, 16, 404, 104, 0.92, 2.02, 90, "ai_cluster"),
        _s("chip_eda_grid", "شبکه طراحی تراشه EDA",  "Chip Design EDA Grid", 16, 1050000, 16, 396, 100, 0.90, 2.00, 86),
        _s("auto_assembly_line", "خط مونتاژ خودروی جهانی", "Global Auto Assembly", 16, 960000, 16, 378, 98, 0.98, 1.90, 84, "scada_plant"),
        _s("aerospace_supply", "زنجیره تأمین هوافضا", "Aerospace Supply Chain", 16, 1020000, 16, 392, 99, 0.92, 1.94, 88),
        _s("pharma_cold_chain", "زنجیره سرد دارو",   "Pharma Cold Chain", 16, 850000, 16, 360, 92, 0.90, 1.94, 82),
        _s("global_food_supply", "شبکه امنیت غذایی جهانی", "Global Food Supply", 16, 890000, 16, 368, 94, 0.92, 1.92, 82),

        # ── Tier 17 — اطلاعات، دفاع سایبری و امنیت راهبردی ────────────────
        _s("sigint_global", "شبکه شنود جهانی SIGINT", "Global SIGINT Network", 17, 1400000, 17, 462, 108, 0.92, 2.02, 98),
        _s("intel_sharing_grid", "شبکه تبادل اطلاعاتی", "Intelligence Sharing Grid", 17, 1350000, 17, 456, 106, 0.92, 2.00, 98),
        _s("threat_intel_platform", "پلتفرم هوش تهدید", "Threat Intelligence Platform", 17, 1200000, 17, 436, 101, 0.94, 2.00, 92),
        _s("global_soc",    "مرکز عملیات امنیت جهانی", "Global SOC",    17, 1250000, 17, 444, 103, 0.96, 2.00, 94, "monitor_noc"),
        _s("honeypot_mesh", "مش هانی‌پات جهانی",     "Global Honeypot Mesh", 17, 1220000, 17, 440, 102, 0.90, 1.98, 96),
        _s("malware_research_lab", "آزمایشگاه تحقیقات بدافزار", "Malware Research Lab", 17, 1280000, 17, 448, 104, 1.00, 2.06, 90),
        _s("zero_day_vault", "خزانه آسیب‌پذیری روز صفر", "Zero-Day Vault", 17, 1550000, 17, 478, 114, 0.94, 2.12, 102),
        _s("dark_fiber_backbone", "فیبر تاریک بین‌قاره‌ای", "Dark Fiber Backbone", 17, 1320000, 17, 452, 105, 0.90, 1.96, 100, "intercont_fiber"),
        _s("cyber_ops_global", "فرماندهی عملیات سایبری جهانی", "Global Cyber Ops Command", 17, 1600000, 17, 486, 118, 0.94, 2.08, 106, "cyber_command"),
        _s("satellite_intel", "تحلیل تصاویر ماهواره‌ای", "Satellite Intelligence", 17, 1380000, 17, 458, 107, 0.92, 2.04, 94, "earth_observation"),
        _s("financial_intel_unit", "رهگیری مالی تراکنش‌ها", "Financial Intelligence Unit", 17, 1300000, 17, 450, 104, 0.92, 2.08, 92),
        _s("border_intel_grid", "سامانه اطلاعات مرزی", "Border Intelligence Grid", 17, 1240000, 17, 442, 102, 0.92, 2.00, 96, "border_control"),
        _s("bio_surveillance", "پایش زیستی جهانی",   "Global Bio-Surveillance", 17, 1180000, 17, 434, 100, 0.92, 2.04, 90),
        _s("strategic_deterrence", "کنترل راهبردی بازدارندگی", "Strategic Deterrence Control", 17, 1650000, 17, 492, 120, 0.90, 2.06, 108, "strategic_command"),

        # ── Tier 18 — علم سیاره‌ای و پروژه‌های ابرمقیاس پژوهشی ─────────────
        _s("global_climate_model", "مدل اقلیمی جهانی", "Global Climate Model", 18, 1800000, 18, 532, 113, 1.02, 2.08, 100, "weather_super"),
        _s("particle_physics_grid", "شبکه محاسباتی شتاب‌دهنده", "Particle Physics Grid", 18, 1900000, 18, 540, 115, 1.04, 2.06, 102, "particle_accel"),
        _s("fusion_energy_net", "شبکه همجوشی هسته‌ای", "Fusion Energy Network", 18, 2100000, 18, 556, 118, 1.06, 2.06, 104, "fusion_lab"),
        _s("global_genome_bank", "بانک ژنوم جهانی",  "Global Genome Bank", 18, 1750000, 18, 524, 112, 1.00, 2.12, 98, "genomics_cluster"),
        _s("global_health_ops", "فرماندهی سلامت جهانی", "Global Health Operations", 18, 1700000, 18, 518, 110, 0.98, 2.14, 98, "national_ehr"),
        _s("ocean_observatory", "رصدخانه اقیانوسی",  "Ocean Observatory Network", 18, 1780000, 18, 526, 112, 1.00, 2.04, 100),
        _s("global_seismic_net", "شبکه لرزه‌نگاری جهانی", "Global Seismic Network", 18, 1680000, 18, 514, 110, 1.00, 2.02, 98),
        _s("radio_telescope_array", "آرایه رادیو‌تلسکوپی جهانی", "Global Radio Telescope Array", 18, 2150000, 18, 562, 120, 1.02, 2.10, 104),
        _s("hep_data_center", "داده‌های فیزیک انرژی بالا", "High-Energy Physics Data", 18, 1950000, 18, 544, 116, 1.02, 2.08, 102, "particle_accel"),
        _s("arctic_network", "زیرساخت قطب شمال",     "Arctic Infrastructure Net", 18, 1850000, 18, 536, 114, 1.00, 2.04, 104),
        _s("antarctic_station_net", "پایگاه قطب جنوب", "Antarctic Station Network", 18, 1880000, 18, 538, 114, 1.00, 2.02, 106),
        _s("exascale_ai_cluster", "خوشه هوش مصنوعی Exascale", "Exascale AI Cluster", 18, 2300000, 18, 578, 126, 1.12, 2.20, 102, "gpu_datacenter"),
        _s("quantum_computer", "رایانه کوانتومی",    "Quantum Computer", 18, 2400000, 18, 590, 128, 1.08, 2.18, 106, "quantum_sat"),
        _s("digital_twin_earth", "دوقلوی دیجیتال زمین", "Digital Twin of Earth", 18, 2250000, 18, 572, 124, 1.06, 2.16, 104, "global_climate_model"),

        # ── Tier 19 — اقتصاد مداری، ماه/مریخ و سیستم عصبی سیاره ──────────
        _s("lunar_base_net", "شبکه پایگاه ماه",      "Lunar Base Network", 19, 2700000, 19, 632, 127, 1.00, 2.20, 114, "lunar_gateway"),
        _s("mars_colony_net", "شبکه مستعمره مریخ",   "Mars Colony Network", 19, 2900000, 19, 650, 131, 1.00, 2.22, 118, "mars_relay"),
        _s("solar_power_sat_grid", "ماهواره نیروگاه خورشیدی", "Solar Power Satellite Grid", 19, 2550000, 19, 612, 123, 1.02, 2.16, 110, "sat_constellation_ops"),
        _s("asteroid_tracking", "ردیابی سیارک‌ها",   "Planetary Defense Tracking", 19, 2480000, 19, 606, 122, 1.00, 2.16, 112, "space_situational"),
        _s("space_mining_ctrl", "کنترل معدن‌کاری فضایی", "Space Mining Control", 19, 2650000, 19, 626, 126, 1.04, 2.20, 112),
        _s("orbital_shipyard", "کارخانه کشتی‌سازی مداری", "Orbital Shipyard", 19, 2850000, 19, 644, 130, 1.02, 2.20, 116, "launch_center"),
        _s("interplanetary_net", "اینترنت بین‌سیاره‌ای DTN", "Interplanetary Internet", 19, 3050000, 19, 664, 134, 1.00, 2.26, 120, "deep_space_net"),
        _s("solar_observatory", "رصدخانه خورشیدی",   "Solar Observatory", 19, 2500000, 19, 608, 122, 1.00, 2.14, 110),
        _s("orbital_traffic_ctrl", "مدیریت ترافیک مداری", "Orbital Traffic Management", 19, 2600000, 19, 620, 125, 1.00, 2.18, 114, "sat_constellation_ops"),
        _s("heliophysics_net", "شبکه فیزیک خورشیدی", "Heliophysics Network", 19, 2460000, 19, 604, 121, 1.00, 2.14, 110),
        _s("cosmic_ray_grid", "شبکه پرتوهای کیهانی", "Cosmic Ray Grid", 19, 2520000, 19, 610, 123, 1.00, 2.16, 110),
        _s("deep_space_relay", "رله فضای عمیق",      "Deep Space Relay", 19, 3100000, 19, 670, 136, 1.00, 2.26, 122, "deep_space_net"),
        _s("orbital_defense_grid", "پدافند مداری",   "Orbital Defense Grid", 19, 3150000, 19, 676, 138, 1.00, 2.24, 126, "missile_warning"),
        _s("planetary_backbone", "ستون فقرات سیاره‌ای", "Planetary Backbone", 19, 3000000, 19, 660, 133, 1.00, 2.26, 120, "sat_constellation_ops"),

        # ── Tier 20 — رده نهایی: زیرساخت تمدنی و سیاره‌ای ─────────────────
        _s("earth_digital_nervous", "سیستم عصبی دیجیتال زمین", "Earth Digital Nervous System", 20, 4000000, 20, 760, 148, 1.00, 2.36, 130, "planetary_backbone"),
        _s("global_ai_brain", "مغز جهانی هوش مصنوعی", "Global AI Brain", 20, 4500000, 20, 790, 154, 1.08, 2.40, 132, "exascale_ai_cluster"),
        _s("quantum_internet", "اینترنت کوانتومی جهانی", "Global Quantum Internet", 20, 4300000, 20, 780, 151, 0.98, 2.36, 134, "quantum_computer"),
        _s("terraform_control", "کنترل زمین‌سازی مریخ", "Terraforming Control", 20, 4200000, 20, 772, 150, 1.00, 2.34, 132, "mars_colony_net"),
        _s("interstellar_probe", "کاوشگر بین‌ستاره‌ای", "Interstellar Probe", 20, 4600000, 20, 800, 154, 0.98, 2.38, 136, "deep_space_relay"),
        _s("planetary_shield_grid", "سپر سیاره‌ای",  "Planetary Shield Grid", 20, 4100000, 20, 764, 149, 0.98, 2.32, 140, "orbital_defense_grid"),
        _s("global_fusion_grid", "شبکه انرژی همجوشی جهانی", "Global Fusion Grid", 20, 3700000, 20, 730, 143, 1.00, 2.32, 128, "fusion_energy_net"),
        _s("global_ai_governance", "شورای حکمرانی هوش مصنوعی", "Global AI Governance", 20, 3500000, 20, 716, 140, 0.96, 2.28, 130, "exascale_ai_cluster"),
        _s("humanity_genome_vault", "خزانه ژنوم بشریت", "Humanity Genome Vault", 20, 3400000, 20, 710, 139, 0.96, 2.30, 128, "global_genome_bank"),
        _s("climate_control_engine", "موتور کنترل اقلیم", "Climate Control Engine", 20, 3600000, 20, 722, 142, 0.98, 2.28, 126, "global_climate_model"),
        _s("interplanetary_clearing", "اتاق پایاپای تجارت بین‌سیاره‌ای", "Interplanetary Clearing", 20, 3850000, 20, 742, 145, 0.96, 2.34, 128, "interplanetary_net"),
        _s("apex_global_backbone", "هسته نهایی کاتالوگ جهانی", "Apex Global Backbone", 20, 4800000, 20, 820, 155, 1.00, 2.40, 140, "earth_digital_nervous"),
    ]
}

CATALOG_TIERS: tuple[int, ...] = tuple(sorted({s.tier for s in SERVER_CATALOG.values()}))
MAX_CATALOG_TIER: int = max(CATALOG_TIERS)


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


def catalog_tier_summary() -> dict[int, dict[str, int]]:
    """تعداد کل و بازهٔ هزینهٔ هر Tier برای نمایش در ربات/پنل."""
    out: dict[int, dict[str, int]] = {}
    for spec in SERVER_CATALOG.values():
        row = out.setdefault(spec.tier, {"count": 0, "min_cost": spec.cost_bytes, "max_cost": spec.cost_bytes})
        row["count"] += 1
        row["min_cost"] = min(row["min_cost"], spec.cost_bytes)
        row["max_cost"] = max(row["max_cost"], spec.cost_bytes)
    return out
