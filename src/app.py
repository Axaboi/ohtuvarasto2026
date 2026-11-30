import math

from flask import (
    Blueprint,
    Flask,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    url_for,
)

from varasto import Varasto

warehouse_routes = Blueprint("warehouse", __name__)


def _warehouses():
    return current_app.config["WAREHOUSES"]


def _positive_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


def _error_response(message):
    return render_template(
        "index.html",
        warehouses=_warehouses(),
        message=None,
        error=message,
    ), 400


def _change_stock(warehouse, action, amount):
    if action == "add":
        warehouse["storage"].lisaa_varastoon(amount)
        return f"Lisätty varastoon {warehouse['name']}."
    removed = warehouse["storage"].ota_varastosta(amount)
    return f"Otettu varastosta {removed:g}."


@warehouse_routes.get("/")
def index():
    return render_template(
        "index.html",
        warehouses=_warehouses(),
        message=request.args.get("message"),
        error=None,
    )


@warehouse_routes.post("/warehouses")
def create_warehouse():
    name = request.form.get("name", "").strip()
    volume = _positive_number(request.form.get("volume"))
    if not name or volume is None:
        return _error_response("Anna varastolle nimi ja positiivinen tilavuus.")

    _warehouses().append(
        {
            "id": len(_warehouses()),
            "name": name,
            "storage": Varasto(volume),
        }
    )
    return redirect(url_for("warehouse.index"))


@warehouse_routes.post("/warehouses/<int:warehouse_id>/<action>")
def update_stock(warehouse_id, action):
    warehouse = next(
        (item for item in _warehouses() if item["id"] == warehouse_id), None
    )
    if warehouse is None or action not in ("add", "take"):
        abort(404)

    amount = _positive_number(request.form.get("amount"))
    if amount is None:
        return _error_response("Anna positiivinen määrä.")

    message = _change_stock(warehouse, action, amount)
    return redirect(url_for("warehouse.index", message=message))


def create_app():
    app = Flask(__name__)
    app.config["WAREHOUSES"] = []
    app.register_blueprint(warehouse_routes)
    return app


if __name__ == "__main__":
    create_app().run()
