import hashlib
import os
import sqlite3
from functools import wraps

from flask import Flask, Response, g, request, send_file

app = Flask(__name__)

STORE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "store")

USERS = {
    "admin": "admin",
    "user1": "password1",
    "user2": "password2",
}

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "files.db")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.execute(
            "CREATE TABLE IF NOT EXISTS files "
            "(hash TEXT NOT NULL, owner TEXT NOT NULL, "
            "PRIMARY KEY (hash, owner))"
        )
        g.db.commit()
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def check_auth(username, password):
    return USERS.get(username) == password


def authenticate():
    return Response(
        "Authorization required",
        401,
        {"WWW-Authenticate": 'Basic realm="File Storage"'},
    )


def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated


def hash_path(file_hash):
    prefix = file_hash[:2]
    return os.path.join(STORE_DIR, prefix, file_hash)


@app.route("/upload", methods=["POST"])
@requires_auth
def upload():
    uploaded = request.files.get("file")
    if not uploaded:
        return {"error": "No file provided"}, 400

    data = uploaded.read()
    file_hash = hashlib.sha256(data).hexdigest()
    path = hash_path(file_hash)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)

    db = get_db()
    db.execute(
        "INSERT OR IGNORE INTO files (hash, owner) VALUES (?, ?)",
        (file_hash, request.authorization.username),
    )
    db.commit()

    return {"hash": file_hash}, 201


@app.route("/download/<file_hash>")
def download(file_hash):
    path = hash_path(file_hash)
    if not os.path.isfile(path):
        return {"error": "File not found"}, 404
    return send_file(path, download_name=file_hash)


@app.route("/delete/<file_hash>", methods=["DELETE"])
@requires_auth
def delete(file_hash):
    path = hash_path(file_hash)
    if not os.path.isfile(path):
        return {"error": "File not found"}, 404

    db = get_db()
    row = db.execute(
        "SELECT 1 FROM files WHERE hash = ? AND owner = ?",
        (file_hash, request.authorization.username),
    ).fetchone()

    if not row:
        return {"error": "Forbidden"}, 403

    db.execute(
        "DELETE FROM files WHERE hash = ? AND owner = ?",
        (file_hash, request.authorization.username),
    )
    db.commit()

    remaining = db.execute(
        "SELECT COUNT(*) FROM files WHERE hash = ?", (file_hash,)
    ).fetchone()[0]
    if remaining == 0:
        os.remove(path)
        prefix_dir = os.path.dirname(path)
        if not os.listdir(prefix_dir):
            os.rmdir(prefix_dir)

    return {"message": "Deleted"}, 200


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
