"""Metabase provisioning against an isolated, stateful HTTP-boundary fake."""
import copy
import io
from urllib.error import HTTPError

import pytest

import setup_bi

SETTINGS = {
    "email": "admin@churn.local", "password": "UnitOnly_Aa123456",
    "database": {"host": "db", "port": 5432, "dbname": "churn", "user": "churn", "password": "unit-db"},
}


class FakeAPI:
    def __init__(self):
        self.initialized = False
        self.admin = None
        self.databases = []
        self.cards = []
        self.dashboards = []
        self.writes = []
        self.query_ok = True
        self.session = None

    def request(self, method, path, payload=None):
        if method != "GET":
            self.writes.append((method, path, copy.deepcopy(payload)))
        if path == "/api/session/properties":
            return {"setup-token": None if self.initialized else "test-setup"}
        if path == "/api/setup":
            assert not self.initialized
            self.initialized = True
            self.admin = (payload["user"]["email"], payload["user"]["password"])
            return {"id": "test-setup-session"}
        if path == "/api/session":
            if (payload["username"], payload["password"]) != self.admin:
                raise setup_bi.BootstrapError("Authentication failed")
            return {"id": "test-session"}
        if path == "/api/database":
            if method == "GET":
                return {"data": copy.deepcopy(self.databases)}
            item = {**copy.deepcopy(payload), "id": len(self.databases) + 1}
            self.databases.append(item)
            return item
        if path in ("/api/card?f=mine", "/api/card?f=all", "/api/card?f=archived"):
            return copy.deepcopy([item for item in self.cards if bool(item.get("archived")) == path.endswith("archived")])
        if path == "/api/card":
            item = {**copy.deepcopy(payload), "id": len(self.cards) + 1}
            query = item["dataset_query"]
            if query.get("type") == "native":
                item["dataset_query"] = {"lib/type": "mbql/query", "database": query["database"],
                    "stages": [{"lib/type": "mbql.stage/native", "native": query["native"]["query"]}]}
            self.cards.append(item)
            return item
        if path.endswith("/query"):
            return {"status": "completed" if self.query_ok else "failed", "data": {"rows": [["val"], ["test"]]}}
        if path in ("/api/dashboard?f=mine", "/api/dashboard?f=all", "/api/dashboard?f=archived"):
            return copy.deepcopy([item for item in self.dashboards if bool(item.get("archived")) == path.endswith("archived")])
        if path == "/api/dashboard":
            item = {**copy.deepcopy(payload), "id": len(self.dashboards) + 1, "dashcards": [], "tabs": []}
            self.dashboards.append(item)
            return copy.deepcopy(item)
        if path.startswith("/api/dashboard/"):
            item = self.dashboards[int(path.split("/")[3]) - 1]
            if method == "PUT":
                item["dashcards"] = [{**card, "id": i+100} for i, card in enumerate(payload["cards"])]
                return {"cards": copy.deepcopy(item["dashcards"]), "tabs": []}
            return copy.deepcopy(item)
        raise AssertionError((method, path))


def test_first_run_creates_ready_metrics_dashboard():
    api = FakeAPI()
    dashboard_id = setup_bi.provision(api, SETTINGS)
    assert dashboard_id == 1
    assert len(api.databases) == 1
    assert [card["display"] for card in api.cards] == ["table", "bar"]
    assert {card["card_id"] for card in api.dashboards[0]["dashcards"]} == {1, 2}


def test_metric_comparison_uses_one_fixed_axis_and_precise_table():
    api = FakeAPI()
    setup_bi.provision(api, SETTINGS)
    chart = api.cards[1]["visualization_settings"]
    assert chart.get("graph.y_axis.auto_split") is False
    assert chart["graph.y_axis.auto_range"] is False
    assert (chart["graph.y_axis.min"], chart["graph.y_axis.max"]) == (0, 1)
    assert api.cards[0]["visualization_settings"]["column_settings"]['["name","auc"]']["decimals"] == 6


def test_rerun_preserves_account_resources_and_custom_layout():
    api = FakeAPI()
    first = setup_bi.provision(api, SETTINGS)
    api.dashboards[0]["dashcards"][0]["row"] = 8
    before = copy.deepcopy((api.admin, api.databases, api.cards, api.dashboards))
    assert setup_bi.provision(api, SETTINGS) == first
    assert (api.admin, api.databases, api.cards, api.dashboards) == before


@pytest.mark.parametrize("resource", ["database", "card", "dashboard"])
def test_same_name_foreign_resource_is_not_overwritten(resource):
    api = FakeAPI()
    setup_bi.provision(api, SETTINGS)
    if resource == "database":
        api.databases[0]["details"]["host"] = "foreign-db"
    elif resource == "card":
        api.cards[0]["description"] = "Owner's own question"
    else:
        api.dashboards[0]["description"] = "Owner's own dashboard"
    before = copy.deepcopy((api.databases, api.cards, api.dashboards))
    with pytest.raises(setup_bi.BootstrapError):
        setup_bi.provision(api, SETTINGS)
    assert (api.databases, api.cards, api.dashboards) == before


@pytest.mark.parametrize("resource", ["card", "dashboard"])
def test_archived_asset_is_not_silently_recreated(resource):
    api = FakeAPI()
    setup_bi.provision(api, SETTINGS)
    (api.cards if resource == "card" else api.dashboards)[0]["archived"] = True
    before = copy.deepcopy((api.cards, api.dashboards))
    with pytest.raises(setup_bi.BootstrapError):
        setup_bi.provision(api, SETTINGS)
    assert (api.cards, api.dashboards) == before


def test_failed_metric_query_never_reports_ready_dashboard():
    api = FakeAPI()
    api.query_ok = False
    with pytest.raises(setup_bi.BootstrapError):
        setup_bi.provision(api, SETTINGS)
    assert api.dashboards == []


def test_http_errors_never_expose_response_or_credentials():
    secret = "do-not-display-admin-password"
    def fail(request, timeout):
        raise HTTPError(request.full_url, 401, secret, {}, io.BytesIO(secret.encode()))
    api = setup_bi.MetabaseAPI("http://localhost:3000", opener=fail)
    with pytest.raises(setup_bi.BootstrapError) as error:
        api.request("POST", "/api/session", {"password": secret})
    assert secret not in str(error.value)
    assert "401" in str(error.value)


def test_missing_credentials_are_rejected_before_network_calls():
    with pytest.raises(setup_bi.BootstrapError):
        setup_bi.settings_from_env({"PGPASSWORD": "unit-db"})


def test_existing_admin_is_not_reset_if_login_fails():
    api = FakeAPI()
    api.initialized = True
    api.admin = ("owner@example.com", "owner-password")
    with pytest.raises(setup_bi.BootstrapError):
        setup_bi.provision(api, SETTINGS)
    assert api.admin == ("owner@example.com", "owner-password")
    assert not any(path == "/api/setup" for _, path, _ in api.writes)
    assert api.databases == []


def test_interrupted_setup_reuses_already_created_question():
    api = FakeAPI()
    setup_bi.provision(api, SETTINGS)
    api.cards = api.cards[:1]
    api.dashboards = []
    assert setup_bi.provision(api, SETTINGS) == 1
    assert (len(api.databases), len(api.cards), len(api.dashboards)) == (1, 2, 1)


def test_partial_user_edited_layout_is_not_replaced():
    api = FakeAPI()
    setup_bi.provision(api, SETTINGS)
    api.dashboards[0]["dashcards"] = api.dashboards[0]["dashcards"][:1]
    before = copy.deepcopy(api.dashboards)
    with pytest.raises(setup_bi.BootstrapError):
        setup_bi.provision(api, SETTINGS)
    assert api.dashboards == before


def test_readiness_wait_is_bounded_without_real_sleep():
    now = [0.0]
    def unavailable(req, timeout):
        raise HTTPError(req.full_url, 503, "starting", {}, io.BytesIO(b"{}"))
    api = setup_bi.MetabaseAPI("http://localhost:3000", opener=unavailable)
    with pytest.raises(setup_bi.BootstrapError):
        api.wait_ready(timeout=5, clock=lambda: now[0], sleep=lambda duration: now.__setitem__(0, now[0]+duration))
    assert now[0] == 5


def test_authenticated_request_sends_session_header():
    def success(req, timeout):
        assert req.get_header("X-metabase-session") == "unit-session"
        return io.BytesIO(b'{"id": 7}')
    api = setup_bi.MetabaseAPI("http://localhost:3000", opener=success)
    api.session = "unit-session"
    assert api.request("GET", "/api/dashboard/7") == {"id": 7}
