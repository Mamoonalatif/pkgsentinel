import pytest
from fastapi.testclient import TestClient

from pkgsentinel.web import create_app


def client(**kwargs):
    return TestClient(create_app(**kwargs))


def test_demo_update_is_flagged():
    page = client().post("/demo")
    assert "Suspicious: review before installing" in page.text and "Environment variables" in page.text


def test_errors_are_shown_and_escaped():
    def broken(target, previous):
        raise ValueError(f"no release of {target}")

    response = client(load=broken).post("/registry", data={"ecosystem": "npm", "name": "<b>x"})
    assert response.status_code == 400 and "<b>x" not in response.text
    bad = client().post("/upload", files={"release": ("a.tgz", b"junk", "application/gzip")})
    assert bad.status_code == 400 and "Could not scan" in bad.text


@pytest.mark.parametrize("host", ["evil.example", "attacker.test"])
def test_other_hosts_are_refused(host):
    assert client().get("/", headers={"host": host}).status_code == 400
