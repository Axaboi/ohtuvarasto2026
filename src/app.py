import math

from flask import Flask, abort, redirect, render_template, request, url_for

from src.varasto import Varasto


def create_app():
    app = Flask(__name__)
    warehouses = []

    @app.get("/")
    def index():
        return render_template(
            "index.html",
            warehouses=warehouses,
            message=request.args.get("message"),
            error=None,
        )

    @app.post("/warehouses")
    def create_warehouse():
        name = request.form.get("name", "").strip()
        try:
            volume = float(request.form.get("volume", ""))
        except ValueError:
            volume = 0

        if not name or not math.isfinite(volume) or volume <= 0:
            return render_template(
                "index.html",
                warehouses=warehouses,
                message=None,
                error="Anna varastolle nimi ja positiivinen tilavuus.",
            ), 400

        warehouses.append(
            {"id": len(warehouses), "name": name, "storage": Varasto(volume)}
        )
        return redirect(url_for("index"))

    @app.post("/warehouses/<int:warehouse_id>/<action>")
    def update_stock(warehouse_id, action):
        warehouse = next(
            (item for item in warehouses if item["id"] == warehouse_id), None
        )
        if warehouse is None:
            abort(404)
        if action not in ("add", "take"):
            abort(404)

        try:
            amount = float(request.form.get("amount", ""))
        except ValueError:
            amount = 0

        if not math.isfinite(amount) or amount <= 0:
            return render_template(
                "index.html",
                warehouses=warehouses,
                message=None,
                error="Anna positiivinen määrä.",
            ), 400

        if action == "add":
            warehouse["storage"].lisaa_varastoon(amount)
            message = f"Lisätty varastoon {warehouse['name']}."
        else:
            removed = warehouse["storage"].ota_varastosta(amount)
            message = f"Otettu varastosta {removed:g}."

        return redirect(url_for("index", message=message))

    return app


if __name__ == "__main__":
    create_app().run()
