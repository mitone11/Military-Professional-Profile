"""Avvia MPP sul database iniziale, instance/mpp.db."""
from pathlib import Path

from app import create_app


database = Path(__file__).resolve().parent / "instance" / "mpp.db"
if not database.is_file():
    raise SystemExit(f"Database iniziale assente: {database}")

app = create_app({
    "SQLALCHEMY_DATABASE_URI": "sqlite:///" + database.as_posix(),
    # run.py deve usare il database esistente senza crearne uno vuoto.
    "AUTO_CREATE_DB": False,
})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
