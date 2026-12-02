"""Run from the PathFinder project root: python check_db.py"""
import os
import pathlib

import dotenv
import psycopg

if not pathlib.Path(".env").exists():
    raise SystemExit("No .env file found in this folder. Create it first.")

dotenv.load_dotenv()
url = os.environ.get("DATABASE_URL")
if not url:
    raise SystemExit("DATABASE_URL is missing or empty in .env")

try:
    with psycopg.connect(url, connect_timeout=8) as conn:
        print("Connected to:", conn.info.host)
        print("Database:", conn.info.dbname)
except Exception as exc:
    # Print only the error text, never the connection string
    print("Connection failed:")
    print(str(exc).strip().splitlines()[-1])
