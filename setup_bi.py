"""Provision the local Metabase OSS dashboard through its REST API."""
import json
import os
import sys
import time
from urllib import error, request

DATABASE_NAME = "Churn pipeline"
DASHBOARD_NAME = "Отток: качество модели"
OWNER = "bda-churn: managed by setup_bi.py v1"
SQL = '''SELECT split, auc, f1, "precision", recall, threshold
FROM public.model_metrics
ORDER BY CASE split WHEN 'val' THEN 0 ELSE 1 END'''
CARD_SPECS = (
    ("Отток: метрики val/test", "table", {"column_settings": {
        json.dumps(["name", metric], separators=(",", ":")): {"decimals": 6}
        for metric in ("auc", "f1", "precision", "recall")
    }}),
    ("Отток: сравнение качества", "bar", {
        "graph.dimensions": ["split"], "graph.metrics": ["auc", "f1", "precision", "recall"],
        "graph.y_axis.auto_split": False, "graph.y_axis.auto_range": False,
        "graph.y_axis.min": 0, "graph.y_axis.max": 1,
    }),
)


class BootstrapError(RuntimeError):
    """A safe-to-display provisioning error, never a raw API response."""


class MetabaseAPI:
    def __init__(self, base_url, opener=None):
        self.base_url = base_url.rstrip("/")
        self.opener = opener or request.urlopen
        self.session = None

    def request(self, method, path, payload=None, *, timeout=30):
        headers = {"Content-Type": "application/json"}
        if self.session:
            headers["X-Metabase-Session"] = self.session
        body = json.dumps(payload).encode() if payload is not None else None
        req = request.Request(self.base_url + path, data=body, headers=headers, method=method)
        try:
            with self.opener(req, timeout=timeout) as response:
                raw = response.read()
                return json.loads(raw) if raw else {}
        except error.HTTPError as failure:
            raise BootstrapError(f"Metabase API {method} {path}: HTTP {failure.code}") from None
        except (error.URLError, OSError, ValueError):
            raise BootstrapError("Metabase API: соединение или JSON-ответ недоступны") from None

    def wait_ready(self, timeout=180, *, clock=time.monotonic, sleep=time.sleep):
        deadline = clock() + timeout
        while clock() < deadline:
            try:
                if self.request("GET", "/api/health", timeout=min(5, deadline-clock())).get("status") == "ok":
                    return
            except BootstrapError:
                pass
            sleep(min(2, max(0, deadline-clock())))
        raise BootstrapError("Metabase не готов за отведённое время")


def settings_from_env(env):
    for key in ("METABASE_ADMIN_PASSWORD", "PGPASSWORD"):
        if not env.get(key):
            raise BootstrapError(f"Не задан {key}; сначала выполните scripts/init_env.py")
    try:
        port = int(env.get("PGPORT", "5432"))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise BootstrapError("Некорректный PGPORT") from None
    return {
        "email": env.get("METABASE_ADMIN_EMAIL", "admin@churn.local"),
        "password": env["METABASE_ADMIN_PASSWORD"],
        "database": {"host": env.get("PGHOST", "db"), "port": port,
                     "dbname": env.get("PGDATABASE", "churn"), "user": env.get("PGUSER", "churn"),
                     "password": env["PGPASSWORD"]},
    }


def named(items, name):
    matches = [item for item in items if item.get("name") == name]
    if len(matches) > 1:
        raise BootstrapError("Найдено несколько одноимённых объектов BI; автоматическое изменение отменено")
    if matches and matches[0].get("archived"):
        raise BootstrapError("Объект BI архивирован владельцем; автоматическое восстановление отменено")
    return matches[0] if matches else None


def provision(api, settings):
    setup = api.request("GET", "/api/session/properties").get("setup-token")
    if setup:
        api.request("POST", "/api/setup", {
            "token": setup,
            "user": {"email": settings["email"], "password": settings["password"],
                     "first_name": "Pipeline", "last_name": "Admin"},
            "prefs": {"site_name": "Churn metrics"},
        })
    api.session = api.request("POST", "/api/session", {
        "username": settings["email"], "password": settings["password"],
    })["id"]
    database = named(api.request("GET", "/api/database")["data"], DATABASE_NAME)
    if database is None:
        database = api.request("POST", "/api/database", {
            "name": DATABASE_NAME, "engine": "postgres", "details": settings["database"],
        })
    if (database.get("engine") != "postgres" or any(
            str(database.get("details", {}).get(key)) != str(settings["database"][key])
            for key in ("host", "port", "dbname", "user"))):
        raise BootstrapError("Одноимённое подключение BI ведёт в другую базу; изменение отменено")
    existing_cards = api.request("GET", "/api/card?f=all") + api.request("GET", "/api/card?f=archived")
    card_ids = []
    for name, display, visualization in CARD_SPECS:
        card = named(existing_cards, name)
        if card is None:
            card = api.request("POST", "/api/card", {
                "name": name, "description": OWNER, "display": display,
                "dataset_query": {"database": database["id"], "lib/type": "mbql/query",
                                  "stages": [{"lib/type": "mbql.stage/native", "native": SQL}]},
                "visualization_settings": visualization,
            })
        query = card.get("dataset_query", {})
        stages = query.get("stages", [])
        if (card.get("description") != OWNER or query.get("database") != database["id"]
                or len(stages) != 1 or stages[0].get("lib/type") != "mbql.stage/native"
                or stages[0].get("native") != SQL):
            raise BootstrapError("Одноимённый вопрос BI изменён или создан вручную; изменение отменено")
        result = api.request("POST", f"/api/card/{card['id']}/query", {})
        rows = result.get("data", {}).get("rows", [])
        if result.get("status") != "completed" or len(rows) != 2 or {row[0] for row in rows} != {"val", "test"}:
            raise BootstrapError("BI не получил метрики val/test; готовность дашборда не подтверждена")
        card_ids.append(card["id"])
    dashboard = named(api.request("GET", "/api/dashboard?f=all") + api.request("GET", "/api/dashboard?f=archived"), DASHBOARD_NAME)
    if dashboard is None:
        dashboard = api.request("POST", "/api/dashboard", {"name": DASHBOARD_NAME, "description": OWNER})
    if dashboard.get("description") != OWNER:
        raise BootstrapError("Одноимённый дашборд BI создан вручную; изменение отменено")
    layout = api.request("GET", f"/api/dashboard/{dashboard['id']}")
    if not set(card_ids) <= {card.get("card_id") for card in layout["dashcards"]}:
        if layout["dashcards"] or layout.get("tabs"):
            raise BootstrapError("Раскладка BI изменена; автоматическая замена отменена")
        api.request("PUT", f"/api/dashboard/{dashboard['id']}/cards", {"cards": [
            {"id": -(i+1), "card_id": card_id, "row": i*6, "col": 0, "size_x": 24, "size_y": 6}
            for i, card_id in enumerate(card_ids)
        ], "tabs": []})
    return dashboard["id"]


def main():
    try:
        settings = settings_from_env(os.environ)
        api = MetabaseAPI(os.environ.get("METABASE_URL", "http://bi:3000"))
        api.wait_ready()
        dashboard_id = provision(api, settings)
        print(f"BI готов: http://localhost:3000/dashboard/{dashboard_id}")
        return 0
    except BootstrapError as failure:
        print(f"BI не настроен: {failure}. Существующие учётные записи не сбрасываются.", file=sys.stderr)
        return 1
    except Exception:
        print("BI не настроен: неожиданный ответ API; приватные данные не выводятся.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
