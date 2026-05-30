"""
Tests for the Contact Book REST API.
Run with:  pytest test_contact_api.py -v --cov=contact_api --cov-report=term-missing
"""

import pytest
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import contact_api as api_module
from contact_api import contact_api as blueprint


# ─────────────────────────────────────────────────────────────
# App and client fixtures
# ─────────────────────────────────────────────────────────────

@pytest.fixture(scope="function")
def app():
    test_app = Flask(__name__)
    test_app.config["TESTING"] = True
    test_app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    test_app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    test_app.config["SECRET_KEY"] = "test-secret"

    db = SQLAlchemy(test_app)

    class Book1(db.Model):
        sno = db.Column(db.Integer, primary_key=True)
        userid = db.Column(db.String(20), nullable=False)
        name = db.Column(db.Text, unique=True, nullable=False)
        tel = db.Column(db.String(14), unique=True, nullable=False)
        email = db.Column(db.String(30), unique=True, nullable=True)
        address = db.Column(db.Text, nullable=True)
        color = db.Column(db.String(30), nullable=False)
        date = db.Column(db.String(20), nullable=True)

    # Inject db and Book1 into the blueprint
    api_module.db = db
    api_module.Book1 = Book1

    test_app.register_blueprint(blueprint)

    with test_app.app_context():
        db.create_all()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def sample_contact(client):
    res = client.post("/api/contacts", json={
        "userid": "user001",
        "name": "Juan dela Cruz",
        "tel": "09171234567",
        "email": "juan@example.com",
        "address": "Manila, PH",
        "color": "blue",
        "date": "2024-01-01"
    })
    return res.get_json()["data"]


# ─────────────────────────────────────────────────────────────
# GET /api/contacts
# ─────────────────────────────────────────────────────────────

class TestGetAllContacts:

    def test_get_all_contacts_empty(self, client):
        res = client.get("/api/contacts")
        assert res.status_code == 200
        data = res.get_json()
        assert data["status"] == 200
        assert data["data"] == []

    def test_get_all_contacts_returns_list(self, client, sample_contact):
        res = client.get("/api/contacts")
        assert res.status_code == 200
        data = res.get_json()
        assert data["status"] == 200
        assert len(data["data"]) == 1
        assert data["data"][0]["name"] == "Juan dela Cruz"


# ─────────────────────────────────────────────────────────────
# GET /api/contacts/<id>
# ─────────────────────────────────────────────────────────────

class TestGetOneContact:

    def test_get_existing_contact(self, client, sample_contact):
        sno = sample_contact["sno"]
        res = client.get(f"/api/contacts/{sno}")
        assert res.status_code == 200
        data = res.get_json()
        assert data["status"] == 200
        assert data["data"]["name"] == "Juan dela Cruz"

    def test_get_nonexistent_contact(self, client):
        res = client.get("/api/contacts/9999")
        assert res.status_code == 404
        data = res.get_json()
        assert data["status"] == 404
        assert "not found" in data["message"].lower()


# ─────────────────────────────────────────────────────────────
# POST /api/contacts
# ─────────────────────────────────────────────────────────────

class TestCreateContact:

    def test_create_contact_success(self, client):
        res = client.post("/api/contacts", json={
            "userid": "user002",
            "name": "Maria Santos",
            "tel": "09209876543",
            "email": "maria@example.com",
            "address": "Cebu, PH",
            "color": "red"
        })
        assert res.status_code == 201
        data = res.get_json()
        assert data["status"] == 201
        assert data["data"]["name"] == "Maria Santos"

    def test_create_contact_missing_required_fields(self, client):
        res = client.post("/api/contacts", json={"userid": "user003"})
        assert res.status_code == 400
        data = res.get_json()
        assert data["status"] == 400
        assert "missing" in data["message"].lower()

    def test_create_contact_no_body(self, client):
        res = client.post("/api/contacts", content_type="application/json", data="")
        assert res.status_code == 400

    def test_create_contact_duplicate_name(self, client, sample_contact):
        res = client.post("/api/contacts", json={
            "userid": "user999",
            "name": "Juan dela Cruz",
            "tel": "09000000001",
            "color": "green"
        })
        assert res.status_code == 400
        assert "name" in res.get_json()["message"].lower()

    def test_create_contact_duplicate_tel(self, client, sample_contact):
        res = client.post("/api/contacts", json={
            "userid": "user998",
            "name": "New Person",
            "tel": "09171234567",
            "color": "green"
        })
        assert res.status_code == 400
        assert "phone" in res.get_json()["message"].lower()


# ─────────────────────────────────────────────────────────────
# PUT /api/contacts/<id>
# ─────────────────────────────────────────────────────────────

class TestUpdateContact:

    def test_update_contact_success(self, client, sample_contact):
        sno = sample_contact["sno"]
        res = client.put(f"/api/contacts/{sno}", json={
            "name": "Juan Updated",
            "address": "Quezon City, PH"
        })
        assert res.status_code == 200
        data = res.get_json()
        assert data["status"] == 200
        assert data["data"]["name"] == "Juan Updated"

    def test_update_nonexistent_contact(self, client):
        res = client.put("/api/contacts/9999", json={"name": "Ghost"})
        assert res.status_code == 404
        assert res.get_json()["status"] == 404

    def test_update_contact_no_body(self, client, sample_contact):
        sno = sample_contact["sno"]
        res = client.put(f"/api/contacts/{sno}", content_type="application/json", data="")
        assert res.status_code == 400

    def test_update_contact_duplicate_name(self, client, sample_contact):
        client.post("/api/contacts", json={
            "userid": "user002",
            "name": "Pedro Reyes",
            "tel": "09181111111",
            "color": "yellow"
        })
        sno = sample_contact["sno"]
        res = client.put(f"/api/contacts/{sno}", json={"name": "Pedro Reyes"})
        assert res.status_code == 400

    def test_update_contact_duplicate_tel(self, client, sample_contact):
        client.post("/api/contacts", json={
            "userid": "user003",
            "name": "Ana Reyes",
            "tel": "09182222222",
            "color": "pink"
        })
        sno = sample_contact["sno"]
        res = client.put(f"/api/contacts/{sno}", json={"tel": "09182222222"})
        assert res.status_code == 400


# ─────────────────────────────────────────────────────────────
# DELETE /api/contacts/<id>
# ─────────────────────────────────────────────────────────────

class TestInitApi:

    def test_init_api_sets_db_and_model(self, app):
        """init_api should correctly set db and Book1 on the module."""
        from flask_sqlalchemy import SQLAlchemy
        import contact_api as api_module
        dummy_db = SQLAlchemy()
        dummy_model = type("Book1", (), {})
        api_module.init_api(dummy_db, dummy_model)
        assert api_module.db is dummy_db
        assert api_module.Book1 is dummy_model
        # Restore correct values so other tests still work
        api_module.db = app.extensions['sqlalchemy']
        api_module.Book1 = api_module.Book1


class TestUpdateContactFields:

    def test_update_tel_email_address_color(self, client, sample_contact):
        """Should update tel, email, address and color fields successfully."""
        sno = sample_contact["sno"]
        res = client.put(f"/api/contacts/{sno}", json={
            "tel": "09990000001",
            "email": "newemail@example.com",
            "address": "Davao, PH",
            "color": "purple"
        })
        assert res.status_code == 200
        data = res.get_json()["data"]
        assert data["tel"] == "09990000001"
        assert data["email"] == "newemail@example.com"
        assert data["address"] == "Davao, PH"
        assert data["color"] == "purple"

    def test_create_contact_empty_json_body(self, client):
        """Should return 400 when POST body is empty JSON."""
        res = client.post("/api/contacts",
                          data="{}",
                          content_type="application/json")
        assert res.status_code == 400

    def test_update_contact_empty_json_body(self, client, sample_contact):
        """Should return 400 when PUT body is None."""
        sno = sample_contact["sno"]
        res = client.put(f"/api/contacts/{sno}",
                        data=None,
                        content_type="application/json")
        assert res.status_code == 400

class TestDeleteContact:

    def test_delete_contact_success(self, client, sample_contact):
        sno = sample_contact["sno"]
        res = client.delete(f"/api/contacts/{sno}")
        assert res.status_code == 200
        assert "deleted" in res.get_json()["message"].lower()
        # Verify it's gone
        res2 = client.get(f"/api/contacts/{sno}")
        assert res2.status_code == 404

    def test_delete_nonexistent_contact(self, client):
        res = client.delete("/api/contacts/9999")
        assert res.status_code == 404
        assert res.get_json()["status"] == 404
