import sys
from pathlib import Path

# Ensure backend/ is on sys.path for imports
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


class CsrfTestClient:
    """Thin test_client wrapper that attaches session X-CSRF-Token like the frontend Axios client."""

    def __init__(self, app):
        self._client = app.test_client()
        self._csrf_token = None

    def _refresh_csrf(self):
        resp = self._client.get("/api/auth/csrf")
        if resp.status_code == 200:
            self._csrf_token = resp.get_json().get("csrf_token")
        return self._csrf_token

    def _mutate(self, method, path, **kwargs):
        headers = dict(kwargs.pop("headers", {}) or {})
        if path not in ("/api/auth/login", "/api/auth/signup") and "X-CSRF-Token" not in headers:
            token = self._csrf_token or self._refresh_csrf()
            if token:
                headers["X-CSRF-Token"] = token
        resp = getattr(self._client, method)(path, headers=headers, **kwargs)
        if path in ("/api/auth/login", "/api/auth/signup") and resp.status_code in (200, 201):
            data = resp.get_json(silent=True) or {}
            if data.get("csrf_token"):
                self._csrf_token = data["csrf_token"]
        elif path in ("/api/auth/logout", "/api/auth/account") and resp.status_code == 200:
            self._csrf_token = None
        return resp

    def get(self, path, **kwargs):
        return self._client.get(path, **kwargs)

    def post(self, path, **kwargs):
        return self._mutate("post", path, **kwargs)

    def patch(self, path, **kwargs):
        return self._mutate("patch", path, **kwargs)

    def put(self, path, **kwargs):
        return self._mutate("put", path, **kwargs)

    def delete(self, path, **kwargs):
        return self._mutate("delete", path, **kwargs)
