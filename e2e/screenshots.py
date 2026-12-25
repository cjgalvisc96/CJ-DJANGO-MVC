"""End-to-end walkthrough of the running stack that refreshes ``docs/assets/screenshots``.

Run with ``task docs:screenshots`` while ``task docker:up`` is running. Every API step
checks its status code, so a broken flow fails instead of producing a wrong image.
"""

import json
import secrets
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

API = "http://localhost:8001"
KEYCLOAK = "http://localhost:8081"
GRAFANA = "http://localhost:3001"
OUT = Path(__file__).parent.parent / "docs/assets/screenshots"
SUPERUSER = "root@example.com"

# Keep Swagger shots on the result: no request echo (it prints the token) and no docs table.
SWAGGER_CSS = """
.opblock-body .parameters-container, .opblock-section-header, .execute-wrapper, .btn-group,
.curl-command, .request-url, .responses-inner > div > div > h4, .responses-inner > div > h4,
.responses-inner > h4, .responses-table:not(.live-responses-table) { display: none !important }
"""
HIDE_RESPONSE_HEADERS = """block => {
  const title = [...block.querySelectorAll("h5")].find(h => h.textContent === "Response headers");
  title?.nextElementSibling?.remove();
  title?.remove();
}"""


def shot(page: Page, name: str) -> None:
    page.screenshot(path=OUT / f"{name}.png")
    print(f"captured {name}")


def token(email: str, password: str) -> str:
    command = ["task", "kc:token", "--", email, password]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()


def create_superuser() -> str:
    """(Re)set the local admin login to a throwaway password and return it."""
    password = secrets.token_urlsafe(16)
    code = (
        "from apps.users.models import User\n"
        f"u = User.objects.filter(email='{SUPERUSER}').first() or User(email='{SUPERUSER}')\n"
        "u.username, u.is_staff, u.is_superuser = 'root', True, True\n"
        f"u.set_password('{password}'); u.save()"
    )
    command = ["docker", "compose", "exec", "-T", "app", "python", "manage.py", "shell", "-c", code]
    subprocess.run(command, check=True, capture_output=True)
    return password


def generate_traffic(*, bearers: tuple[str, ...], seconds: int) -> None:
    """Call the users API steadily so Grafana has a few metric exports (15s each) to plot.

    Slow enough to stay under the default rate limit (100 requests a minute).
    """
    for _ in range(seconds // 2):
        for bearer in bearers:
            headers = {"Authorization": f"Bearer {bearer}"}
            try:
                urllib.request.urlopen(
                    urllib.request.Request(f"{API}/api/v1/users/", headers=headers)
                )
            except urllib.error.HTTPError as exc:
                if exc.code != 403:
                    raise
        time.sleep(2)


def swagger_call(page: Page, *, bearer: str, operation: str, status: int, name: str) -> None:
    page.goto(f"{API}/api/docs/")
    page.locator(".btn.authorize").first.click()
    page.locator(".auth-container input").first.fill(bearer)
    page.locator(".auth-container button.authorize").click()
    page.locator(".auth-container .btn-done").click()

    block = page.locator(f".opblock[id$='-{operation}']")
    block.locator(".opblock-summary").click()
    block.locator(".try-out__btn").click()
    block.locator(".execute").click()
    result = block.locator(".live-responses-table .response-col_status").last
    expect(result).to_contain_text(str(status))
    page.add_style_tag(content=SWAGGER_CSS)
    block.evaluate(HIDE_RESPONSE_HEADERS)
    block.screenshot(path=OUT / f"{name}.png")
    print(f"captured {name}")


def explore(
    page: Page, *, datasource: str, query: dict[str, object], ready: str, name: str
) -> None:
    source = {"type": datasource, "uid": datasource}
    pane = {
        "datasource": datasource,
        "queries": [{"refId": "A", "datasource": source, **query}],
        "range": {"from": "now-5m", "to": "now"},
    }
    panes = urllib.parse.quote(json.dumps({"a": pane}))
    page.goto(f"{GRAFANA}/explore?schemaVersion=1&orgId=1&panes={panes}")
    expect(page.get_by_text(ready).first).to_be_visible(timeout=30_000)
    page.wait_for_timeout(2_000)  # let the panels finish painting
    shot(page, name)


def main() -> None:
    member = token("member@example.com", "member")
    admin = token("admin@example.com", "admin")
    password = create_superuser()
    traffic = threading.Thread(
        target=generate_traffic, kwargs={"bearers": (member, admin), "seconds": 35}
    )
    traffic.start()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})

        page.goto(f"{API}/api/docs/")
        expect(page.locator(".opblock").first).to_be_visible()
        shot(page, "01-swagger-overview")
        for bearer, operation, status, name in (
            (member, "users_me", 200, "02-member-get-me-200"),
            (member, "users_list", 403, "03-member-list-users-403"),
            (admin, "users_list", 200, "04-admin-list-users-200"),
            (admin, "health", 200, "05-health"),
        ):
            swagger_call(page, bearer=bearer, operation=operation, status=status, name=name)

        page.goto(f"{API}/admin/")
        page.fill("#id_username", SUPERUSER)
        page.fill("#id_password", password)
        page.click("[type=submit]")
        expect(page.locator("#user-tools")).to_be_visible()
        shot(page, "06-django-admin")
        page.goto(f"{API}/admin/users/user/")
        expect(page.locator("#result_list")).to_contain_text("member@example.com")
        shot(page, "07-django-admin-users")

        page.goto(f"{KEYCLOAK}/admin/master/console/#/cj-realm/users")
        page.fill("#username", "admin")
        page.fill("#password", "admin")
        page.click("#kc-login")
        expect(page.get_by_text("member@example.com").first).to_be_visible(timeout=30_000)
        shot(page, "08-keycloak-realm-users")

        traffic.join()
        page.wait_for_timeout(5_000)  # flush the last telemetry batch

        page.add_init_script("localStorage.setItem('grafana.navigation.docked', 'false')")
        explore(
            page,
            datasource="tempo",
            query={
                "queryType": "traceql",
                "query": '{resource.service.name="cj-django-api" && name=~".*users.*"}',
                "limit": 20,
            },
            ready="GET api/v1/users/",
            name="09-grafana-traces",
        )
        explore(
            page,
            datasource="prometheus",
            query={
                "expr": "sum by (http_target, http_status_code) "
                '(rate(http_server_duration_milliseconds_count{http_target=~"api/v1/.*"}[1m]))',
                "range": True,
            },
            ready='http_status_code="403"',
            name="10-grafana-request-rate",
        )
        explore(
            page,
            datasource="loki",
            query={"expr": '{service_name="cj-django-api"} | path=~"/api/v1/.*"'},
            ready="/api/v1/users/",
            name="11-grafana-logs",
        )
        browser.close()


if __name__ == "__main__":
    main()
