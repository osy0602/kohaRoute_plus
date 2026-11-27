"""KohaRoute launcher: runs the backend and the built frontend as one program."""

import os
import secrets
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)

if FROZEN:
    # Folder that holds KohaRoute.exe (user files live here).
    HOME_DIR = Path(sys.executable).resolve().parent
    # Folder PyInstaller unpacks the bundled files into.
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", HOME_DIR))
    FRONTEND_DIST = BUNDLE_DIR / "frontend_dist"
else:
    REPO_DIR = Path(__file__).resolve().parent.parent
    HOME_DIR = Path(__file__).resolve().parent
    FRONTEND_DIST = REPO_DIR / "frontend" / "dist"
    sys.path.insert(0, str(REPO_DIR / "backend"))

DATA_DIR = HOME_DIR / "KohaRoute_data"
HOST = "127.0.0.1"
PREFERRED_PORT = 8000


def prepare_environment() -> bool:
    """Set environment variables before the app is imported. True = first run."""
    from dotenv import load_dotenv

    load_dotenv(HOME_DIR / ".env", override=False)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    database_file = DATA_DIR / "koharoute.db"
    os.environ.setdefault("DATABASE_URL", f"sqlite:///{database_file.as_posix()}")
    os.environ.setdefault("PHOTO_STORAGE_DIR", str(DATA_DIR / "photos"))
    os.environ.setdefault("KOHA_ENV", "development")

    if not os.environ.get("JWT_SECRET_KEY"):
        secret_file = DATA_DIR / "jwt_secret.txt"
        if not secret_file.exists():
            secret_file.write_text(secrets.token_hex(32), encoding="utf-8")
        os.environ["JWT_SECRET_KEY"] = secret_file.read_text(encoding="utf-8").strip()

    return not database_file.exists()


def seed_first_run() -> None:
    """Create the tables and the demo data (same as `python -m app.seed`)."""
    from app.database import SessionLocal, create_tables
    from app.seed import seed_database

    create_tables()
    with SessionLocal() as session:
        report = seed_database(session)
    print(f"First run: demo data created ({report.total_added()} rows).")


def build_app():
    """The team's FastAPI app plus the built frontend on the same address."""
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    from app.main import create_app

    application = create_app()
    index_file = FRONTEND_DIST / "index.html"
    if not index_file.exists():
        raise SystemExit(f"Frontend build not found: {index_file}\nRun `npm run build` first.")

    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        application.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    dist_root = FRONTEND_DIST.resolve()

    @application.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        """Real file if it exists, otherwise index.html (React Router pages)."""
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (dist_root / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(dist_root):
            return FileResponse(candidate)
        return FileResponse(index_file)

    return application


def pick_port() -> int:
    """Use port 8000 when free, otherwise any free port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        if probe.connect_ex((HOST, PREFERRED_PORT)) != 0:
            return PREFERRED_PORT
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as free:
        free.bind((HOST, 0))
        return free.getsockname()[1]


def open_browser_when_ready(url: str) -> None:
    """Wait until the API answers, then open the browser."""
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"{url}/api/health", timeout=1):
                break
        except OSError:
            time.sleep(0.5)
    webbrowser.open(url)


def main() -> None:
    if prepare_environment():
        seed_first_run()

    import uvicorn

    application = build_app()
    port = pick_port()
    url = f"http://{HOST}:{port}"

    if not os.environ.get("ORS_API_KEY"):
        print("Note: ORS_API_KEY is not set. Address search and route generation will not work.")
        print("Copy .env.example to .env next to the program and add a key.")

    print("=" * 60)
    print(f" KohaRoute is running at {url}")
    print(" Admin login : admin@koharoute.test")
    print(" Driver login: driver1@koharoute.test (also driver2, driver3)")
    print(f" Data folder : {DATA_DIR}")
    print(" Close this window to stop KohaRoute.")
    print("=" * 60)

    threading.Thread(target=open_browser_when_ready, args=(url,), daemon=True).start()
    uvicorn.run(application, host=HOST, port=port, loop="asyncio", http="h11", ws="none")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # Keep the window open so the error can be read.
        import traceback

        traceback.print_exc()
        print(f"\nKohaRoute could not start: {error}")
        if FROZEN:
            input("Press Enter to close...")
        raise SystemExit(1)