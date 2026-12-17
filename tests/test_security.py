"""Tests de non-régression des failles de sécurité détectées au jour 3."""
from pathlib import Path

WSGI = Path(__file__).resolve().parent.parent / "wsgi.py"


def test_recherche_injection_sql_ne_renvoie_rien(client):
    client.post("/tasks", json={"title": "Tâche confidentielle"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_recherche_normale_fonctionne_toujours(client):
    client.post("/tasks", json={"title": "Configurer la CI"})
    resp = client.get("/tasks/search", query_string={"q": "CI"})
    assert [t["title"] for t in resp.get_json()] == ["Configurer la CI"]


def test_import_yaml_objet_python_refuse(client):
    document = '!!python/object/apply:os.system ["true"]'
    resp = client.post("/tasks/import", data=document)
    assert resp.status_code == 400


def test_import_yaml_valide_accepte(client):
    resp = client.post("/tasks/import", data="- Tâche A\n- Tâche B\n")
    assert resp.status_code == 201
    assert resp.get_json()["imported"] == 2


def test_serveur_dev_sans_debug():
    assert "debug=True" not in WSGI.read_text()


def test_serveur_dev_pas_sur_toutes_les_interfaces():
    assert "0.0.0.0" not in WSGI.read_text()
