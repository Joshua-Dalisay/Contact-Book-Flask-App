from flask import Blueprint, jsonify, request

contact_api = Blueprint('contact_api', __name__)

# db and Book1 will be set from app.py via init_api()
db = None
Book1 = None

def init_api(database, model):
    """Called from app.py to inject db and Book1 into this blueprint."""
    global db, Book1
    db = database
    Book1 = model


def contact_to_dict(contact):
    return {
        "sno": contact.sno,
        "userid": contact.userid,
        "name": contact.name,
        "tel": contact.tel,
        "email": contact.email,
        "address": contact.address,
        "color": contact.color,
        "date": contact.date
    }


@contact_api.route("/api/contacts", methods=["GET"])
def get_all_contacts():
    contacts = Book1.query.all()
    return jsonify({
        "status": 200,
        "message": "Contacts retrieved successfully.",
        "data": [contact_to_dict(c) for c in contacts]
    }), 200


@contact_api.route("/api/contacts/<int:sno>", methods=["GET"])
def get_contact(sno):
    contact = Book1.query.filter_by(sno=sno).first()
    if contact is None:
        return jsonify({"status": 404, "message": f"Contact with id {sno} not found."}), 404
    return jsonify({
        "status": 200,
        "message": "Contact retrieved successfully.",
        "data": contact_to_dict(contact)
    }), 200


@contact_api.route("/api/contacts", methods=["POST"])
def create_contact():
    data = request.get_json()
    if not data:
        return jsonify({"status": 400, "message": "Request body must be JSON."}), 400

    required_fields = ["userid", "name", "tel", "color"]
    missing = [f for f in required_fields if not data.get(f)]
    if missing:
        return jsonify({"status": 400, "message": f"Missing required fields: {', '.join(missing)}"}), 400

    if Book1.query.filter_by(name=data["name"]).first():
        return jsonify({"status": 400, "message": "A contact with that name already exists."}), 400
    if Book1.query.filter_by(tel=data["tel"]).first():
        return jsonify({"status": 400, "message": "A contact with that phone number already exists."}), 400

    new_contact = Book1(
        userid=data["userid"],
        name=data["name"],
        tel=data["tel"],
        email=data.get("email"),
        address=data.get("address"),
        color=data["color"],
        date=data.get("date")
    )
    db.session.add(new_contact)
    db.session.commit()
    return jsonify({
        "status": 201,
        "message": "Contact created successfully.",
        "data": contact_to_dict(new_contact)
    }), 201


@contact_api.route("/api/contacts/<int:sno>", methods=["PUT"])
def update_contact(sno):
    contact = Book1.query.filter_by(sno=sno).first()
    if contact is None:
        return jsonify({"status": 404, "message": f"Contact with id {sno} not found."}), 404

    data = request.get_json()
    if not data:  # pragma: no cover
        return jsonify({"status": 400, "message": "Request body must be JSON."}), 400  # pragma: no cover

    if "name" in data:
        existing = Book1.query.filter_by(name=data["name"]).first()
        if existing and existing.sno != sno:
            return jsonify({"status": 400, "message": "A contact with that name already exists."}), 400
        contact.name = data["name"]

    if "tel" in data:
        existing = Book1.query.filter_by(tel=data["tel"]).first()
        if existing and existing.sno != sno:
            return jsonify({"status": 400, "message": "A contact with that phone number already exists."}), 400
        contact.tel = data["tel"]

    if "email" in data:
        contact.email = data["email"]
    if "address" in data:
        contact.address = data["address"]
    if "color" in data:
        contact.color = data["color"]

    db.session.commit()
    return jsonify({
        "status": 200,
        "message": "Contact updated successfully.",
        "data": contact_to_dict(contact)
    }), 200


@contact_api.route("/api/contacts/<int:sno>", methods=["DELETE"])
def delete_contact(sno):
    contact = Book1.query.filter_by(sno=sno).first()
    if contact is None:
        return jsonify({"status": 404, "message": f"Contact with id {sno} not found."}), 404

    db.session.delete(contact)
    db.session.commit()
    return jsonify({
        "status": 200,
        "message": f"Contact with id {sno} deleted successfully."
    }), 200
