from pathlib import Path

from app import create_app


def _make_spa_app(tmp_path: Path):
    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body><div id='root'>BriefReady SPA</div></body></html>",
        encoding="utf-8",
    )
    (assets_dir / "app.js").write_text("console.log('briefready');", encoding="utf-8")

    return create_app(
        ratelimit_enabled=False,
        auth_db_path=str(tmp_path / "test_spa.db"),
        frontend_dist_dir=dist_dir,
    )


def test_spa_root_and_client_routes_return_index_html(tmp_path: Path):
    app = _make_spa_app(tmp_path)
    client = app.test_client()

    for route in ("/", "/login", "/dashboard", "/analyses", "/settings", "/analyses/123"):
        resp = client.get(route)
        assert resp.status_code == 200, f"Route {route} returned {resp.status_code}"
        assert "BriefReady SPA" in resp.get_data(as_text=True)


def test_static_asset_served_and_missing_asset_returns_json_404(tmp_path: Path):
    app = _make_spa_app(tmp_path)
    client = app.test_client()

    ok = client.get("/assets/app.js")
    assert ok.status_code == 200
    assert "console.log('briefready')" in ok.get_data(as_text=True)

    missing = client.get("/assets/missing.js")
    assert missing.status_code == 404
    assert missing.is_json
    assert "error" in missing.get_json()


def test_api_routes_not_swallowed_by_spa_fallback(tmp_path: Path):
    app = _make_spa_app(tmp_path)
    client = app.test_client()

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.is_json
    assert health.get_json()["status"] == "ok"

    for method in (client.get, client.post):
        unknown = method("/api/nonexistent")
        assert unknown.status_code == 404
        assert unknown.is_json
        assert "error" in unknown.get_json()


def test_directory_traversal_rejected(tmp_path: Path):
    app = _make_spa_app(tmp_path)
    client = app.test_client()

    resp = client.get("/../backend/.env")
    assert resp.status_code == 404
