"""Kiểm thử giao diện web tĩnh và tài liệu API /docs (Phase 8)."""


def test_giao_dien_va_tai_lieu_api(client):
    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "CK02" in r_home.text
    assert "AI chỉ hỗ trợ" in r_home.text

    assert client.get("/style.css").status_code == 200
    assert client.get("/app.js").status_code == 200
    assert client.get("/docs").status_code == 200
