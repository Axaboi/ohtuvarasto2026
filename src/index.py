import hmac
import math
from dataclasses import dataclass
from urllib.parse import urlsplit

from flask import (
    Flask,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    url_for,
)

from varasto import Varasto


@dataclass
class Warehouse:
    id: int
    name: str
    inventory: Varasto


NOTICES = {
    "warehouse-created": ("success", "Warehouse created."),
    "invalid-warehouse": (
        "error",
        "Enter a warehouse name and a volume greater than zero.",
    ),
    "stock-added": ("success", "Stock added."),
    "stock-taken": ("success", "Stock taken."),
    "invalid-amount": ("error", "Enter an amount greater than zero."),
}


def get_warehouses():
    return current_app.extensions["warehouse_store"]


def positive_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and number > 0 else None


def get_warehouse(warehouse_id):
    warehouse = get_warehouses().get(warehouse_id)
    if warehouse is None:
        abort(404)
    return warehouse


def redirect_with_notice(notice):
    return redirect(url_for("index", notice=notice))


def protect_state_changes():
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        source = request.headers.get("Origin") or request.referrer
        source_host = urlsplit(source).netloc if source else ""
        request_host = request.host.lower()
        if not source_host or not hmac.compare_digest(
            source_host.lower(), request_host
        ):
            abort(400)


def index():
    notice = NOTICES.get(request.args.get("notice"))
    return render_template(
        "index.html",
        warehouses=get_warehouses().values(),
        notice=notice,
    )


def create_warehouse():
    name = request.form.get("name", "").strip()
    volume = positive_number(request.form.get("volume"))
    if not name or len(name) > 100 or volume is None:
        return redirect_with_notice("invalid-warehouse")

    warehouses = get_warehouses()
    warehouse_id = max(warehouses, default=0) + 1
    warehouses[warehouse_id] = Warehouse(warehouse_id, name, Varasto(volume))
    return redirect_with_notice("warehouse-created")


def add_stock(warehouse_id):
    warehouse = get_warehouse(warehouse_id)
    amount = positive_number(request.form.get("amount"))
    if amount is None:
        return redirect_with_notice("invalid-amount")
    warehouse.inventory.lisaa_varastoon(amount)
    return redirect_with_notice("stock-added")


def take_stock(warehouse_id):
    warehouse = get_warehouse(warehouse_id)
    amount = positive_number(request.form.get("amount"))
    if amount is None:
        return redirect_with_notice("invalid-amount")
    warehouse.inventory.ota_varastosta(amount)
    return redirect_with_notice("stock-taken")


def create_app(warehouse_store=None):
    application = Flask(__name__)
    application.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    application.extensions["warehouse_store"] = (
        warehouse_store if warehouse_store is not None else {}
    )
    application.before_request(protect_state_changes)
    application.add_url_rule("/", view_func=index)
    application.add_url_rule(
        "/warehouses",
        view_func=create_warehouse,
        methods=["POST"],
    )
    application.add_url_rule(
        "/warehouses/<int:warehouse_id>/add",
        view_func=add_stock,
        methods=["POST"],
    )
    application.add_url_rule(
        "/warehouses/<int:warehouse_id>/take",
        view_func=take_stock,
        methods=["POST"],
    )
    return application


app = create_app()


if __name__ == "__main__":
    app.run()
