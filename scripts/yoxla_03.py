#!/usr/bin/env python3
"""Dərs 03 — Məktəb ERP Flask panelinin yekun yoxlama skripti.

İstifadə:  cd ~/mekteb-erp && .venv/bin/python scripts/yoxla_03.py
Skript yalnız oxuyur; bazaya INSERT/UPDATE/DELETE etmir.
"""

from pathlib import Path
import os
import re
import stat
import sys
from importlib.metadata import version, PackageNotFoundError

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

passed = 0
failed = 0


def check(condition, message):
    global passed, failed
    if condition:
        passed += 1
        print(f"  [PASS] {message}")
    else:
        failed += 1
        print(f"  [FAIL] {message}")
    return bool(condition)


print("=" * 68)
print("MƏKTƏB ERP — DƏRS 03 YEKUN YOXLAMASI")
print("=" * 68)

# 1. Fayllar
print("\n1. LAYİHƏ FAYLLARI")
required_files = [
    "wsgi.py", "requirements.txt", ".env", ".gitignore",
    "app/__init__.py", "app/db.py", "app/decorators.py",
    "app/auth.py", "app/main.py", "app/students.py",
    "app/teachers.py", "app/classes.py",
    "app/templates/base.html", "app/templates/login.html",
    "app/templates/dashboard.html",
    "app/templates/students/list.html",
    "app/templates/students/detail.html",
    "app/templates/students/form.html",
    "app/templates/teachers/list.html",
    "app/templates/teachers/detail.html",
    "app/templates/classes/list.html",
    "app/templates/classes/detail.html",
    "app/templates/errors/400.html", "app/templates/errors/403.html",
    "app/templates/errors/404.html", "app/templates/errors/500.html",
    "app/static/app.css",
    "app/static/vendor/bootstrap.min.css",
    "app/static/vendor/bootstrap.bundle.min.js",
]
missing_files = [name for name in required_files if not Path(name).is_file()]
if missing_files:
    for name in missing_files:
        check(False, f"fayl yoxdur: {name}")
else:
    check(True, f"{len(required_files)} vacib fayl yerindədir")

mode = stat.S_IMODE(os.stat(".env").st_mode) if Path(".env").is_file() else 0
check(mode == 0o600, ".env icazəsi 600-dür")
if Path(".env").is_file():
    env_text = Path(".env").read_text(encoding="utf-8")
    check("SECRET_KEY=" in env_text and "dev-secret-change-me" not in env_text,
          "SECRET_KEY .env-də təyin olunub, dev açarı deyil")
    check("DB_PASSWORD=" in env_text, ".env-də DB_PASSWORD var")

# 2. Python paketləri
print("\n2. PYTHON PAKETLƏRİ")
required_packages = [
    "flask", "werkzeug", "jinja2", "markupsafe", "itsdangerous",
    "click", "blinker", "psycopg", "psycopg-binary", "psycopg-pool",
    "typing-extensions", "python-dotenv", "gunicorn",
]
for name in required_packages:
    try:
        check(True, f"{name} {version(name)}")
    except PackageNotFoundError:
        check(False, f"{name} tapılmadı")

try:
    import flask, werkzeug, jinja2, markupsafe, itsdangerous
    import click, blinker, psycopg, psycopg_pool, dotenv, gunicorn
    check(True, "13 paket uğurla import olunur")
except Exception as exc:
    check(False, f"import xətası: {exc}")

# Bootstrap hashları
import hashlib
expected = {
    "app/static/vendor/bootstrap.min.css":
        "3c8f27e6009ccfd710a905e6dcf12d0ee3c6f2ac7da05b0572d3e0d12e736fc8",
    "app/static/vendor/bootstrap.bundle.min.js":
        "0833b2e9c3a26c258476c46266e6877fc75218625162e0460be9a3a098a61c6c",
}
for path, digest in expected.items():
    if Path(path).is_file():
        got = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        check(got == digest, f"{Path(path).name} SHA-256 düzgündür")

# 3. Sintaksis
print("\n3. SİNTAKSİS")
try:
    import py_compile
    compiled = 0
    for pyfile in sorted(Path("app").glob("*.py")):
        py_compile.compile(str(pyfile), doraise=True)
        compiled += 1
    py_compile.compile("wsgi.py", doraise=True)
    check(True, f"{compiled} app modulu + wsgi.py xətasız kompilyasiya olunur")
except Exception as exc:
    check(False, f"py_compile xətası: {exc}")

# 4. Tətbiq, baza, rol yoxlamaları
print("\n4. TƏTBİQ VƏ BAZA")
try:
    from app import create_app
    from app import db
    app = create_app()
    check(True, "create_app() uğurla işlədi")
except Exception as exc:
    check(False, f"create_app() xətası: {exc}")
    print(f"\nNƏTİCƏ: {passed} PASS, {failed} FAIL")
    sys.exit(1)

rules = {r.rule for r in app.url_map.iter_rules()}
for path in ["/login", "/health", "/students/", "/teachers/", "/classes/"]:
    check(path in rules, f"route mövcuddur: {path}")

with app.app_context():
    try:
        one = db.query("SELECT 1 AS ok", one=True)
        check(bool(one and one["ok"]), "baza sorğusu SELECT 1 -> 1")
        counts = db.query("""
            SELECT
              (SELECT count(*) FROM mekteb.students WHERE status = 'active') AS students,
              (SELECT count(*) FROM mekteb.teachers WHERE is_active) AS teachers,
              (SELECT count(*) FROM mekteb.classes WHERE is_active) AS classes,
              (SELECT count(*) FROM mekteb.guardians WHERE is_active) AS guardians,
              (SELECT count(*) FROM mekteb.timetable_entries) AS timetable,
              (SELECT count(*) FROM information_schema.tables
                WHERE table_schema = 'mekteb' AND table_type = 'BASE TABLE') AS tables
        """, one=True)
        check(counts["students"] == 1000, f"şagird sayı 1000 (faktiki {counts['students']})")
        check(counts["teachers"] == 64, f"müəllim sayı 64 (faktiki {counts['teachers']})")
        check(counts["classes"] == 40, f"sinif sayı 40 (faktiki {counts['classes']})")
        check(counts["guardians"] == 2000, f"valideyn sayı 2000 (faktiki {counts['guardians']})")
        check(counts["timetable"] == 1131, f"dərs cədvəli 1131 sətir (faktiki {counts['timetable']})")
        check(counts["tables"] == 55, f"mekteb sxemində 55 cədvəl (faktiki {counts['tables']})")
    except Exception as exc:
        check(False, f"baza yoxlaması xətası: {exc}")

# 5. Test client: CSRF, login, rol, səhifələr
print("\n5. HTTP, CSRF, LOGIN VƏ ROL İCAZƏLƏRİ")

def token_from(html_text):
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html_text)
    return match.group(1) if match else None

try:
    with app.test_client() as client:
        r = client.get("/")
        check(r.status_code == 302 and "/login" in r.headers.get("Location", ""),
              "girişsiz / -> /login-ə 302 yönləndirir")

        r = client.post("/login", data={"username": "admin", "password": "DemoPass123!"})
        check(r.status_code == 400, "CSRF tokeni olmadan POST -> 400")

        r = client.get("/login")
        token = token_from(r.get_data(as_text=True))
        check(r.status_code == 200 and token is not None, "login səhifəsi 200 və CSRF tokeni var")

        r = client.post("/login", data={
            "username": "admin", "password": "DemoPass123!", "csrf_token": token,
        })
        check(r.status_code == 302, "admin ilə login -> 302")

        r = client.get("/")
        body = r.get_data(as_text=True)
        check(r.status_code == 200, "admin ilə dashboard 200")
        check("1000" in body and "Məktəb ERP" in body, "dashboard-da say və navbar görünür")
        r = client.get("/students/")
        check(r.status_code == 200, "admin /students/ 200")
        r = client.get("/students/new")
        check(r.status_code == 200, "admin /students/new 200")
        r = client.get("/health")
        data = r.get_json(silent=True) or {}
        check(r.status_code == 200 and data.get("status") == "ok" and data.get("db") is True,
              "/health -> 200, status=ok, db=true")

    with app.test_client() as teacher:
        r = teacher.get("/login")
        token = token_from(r.get_data(as_text=True))
        r = teacher.post("/login", data={
            "username": "muellim01", "password": "DemoPass123!", "csrf_token": token,
        })
        check(r.status_code == 302, "muellim01 ilə login -> 302")
        r = teacher.get("/students/new")
        check(r.status_code == 403, "muellim01 /students/new -> 403")
except Exception as exc:
    check(False, f"test client xətası: {exc}")

print("\n" + "=" * 68)
print(f"YEKUN NƏTİCƏ: {passed} PASS, {failed} FAIL")
print("=" * 68)
if failed:
    print("Bəzi yoxlamalar uğursuzdur. Yuxarıdakı [FAIL] sətirlərinə baxın.")
    sys.exit(1)
print("HƏR ŞEY HAZIRDIR: Dərs 03 qəbul olundu. Növbəti addım Dərs 04-dür.")
sys.exit(0)
