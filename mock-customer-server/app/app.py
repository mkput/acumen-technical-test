from flask import Flask, jsonify, request
import json
import os

app = Flask(__name__)

@app.route("/")
def home():
    return jsonify({
        "message": "Flask API running in Docker"
    })

@app.route("/health")
def health():
    return {"status": "ok"}


@app.route("/customers", methods=["GET"])
def get_all_customers():
    page = request.args.get("page", default=1, type=int)
    limit = request.args.get("limit", default=10, type=int)

    if page < 1:
        page = 1
    if limit < 1:
        limit = 10

    data_path = os.path.join(os.path.dirname(__file__), "..", "data", "customers.json")
    with open(os.path.abspath(data_path), "r") as f:
        customers = json.load(f)

    total = len(customers)
    offset = (page - 1) * limit
    items = customers[offset:offset + limit]

    return jsonify(
        {
            "data": items,
            "page": page,
            "total": total,
            "limit": limit,
        }
    )

@app.route("/customers/<int:customer_id>", methods=["GET"])
def get_customer(customer_id):
    data_path = os.path.join(os.path.dirname(__file__), "..", "data", "customers.json")
    with open(os.path.abspath(data_path), "r") as f:
        customers = json.load(f)

    customer = next((c for c in customers if c["customer_id"] == customer_id), None)
    if customer:
        return jsonify({"status": "success", "data": customer}), 200
    else:
        return jsonify({"status": "error", "message": "Customer not found", "data": None}), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)