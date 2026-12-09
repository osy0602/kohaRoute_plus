"""KohaRoute web server for hosting (Render, Koyeb, any Docker host).

Same idea as launcher/koharoute_launcher.py, but for a server: the FastAPI app serves the
built React app from frontend/dist at the same address, so there is no CORS setup and only
one service to deploy.

Settings come from the host's environment variables, never from a file in the repo:
    DATABASE_URL          Postgres URL from Neon (postgresql://...). Without it the app falls
                          back to SQLite inside the container, which the host wipes on restart.
    JWT_SECRET_KEY        long random text; keep it the same between deploys
    KOHA_ENV              production
    ORS_API_KEY           OpenRouteService key
    SEED_ADMIN_PASSWORD   password of the demo Admin, used once when the database is empty
    SEED_DRIVER_PASSWORD  password of the demo drivers, used once when the database is empty
    PORT                  set by the host (Render: 10000)

Run locally from the repo root (after `npm run build` in frontend/):
    python deploy/serve.py
"""

import os
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST = Path(os.environ.get("FRONTEND_DIST", REPO_DIR / "frontend" / "dist"))
sys.path.insert(0, str(REPO_DIR / "backend"))

# The demo passwords are written in the public README, so never use them on the internet.
DEMO_PASSWORDS = {"Koha-Admin-2026!", "Koha-Driver-2026!"}


def seed_if_empty() -> None:
    """Create the tables, and the demo data the first time only (empty users table)."""
    from sqlalchemy import func, select

    from app.config import get_config
    from app.database import SessionLocal, create_tables
    from app.models import User
    from app.seed import seed_database

    create_tables()
    with SessionLocal() as session:
        if session.scalar(select(func.count(User.id))):
            return
        config = get_config()
        if config.environment == "production" and (
            config.seed_admin_password in DEMO_PASSWORDS
            or config.seed_driver_password in DEMO_PASSWORDS
        ):
            print("Database is empty but SEED_ADMIN_PASSWORD / SEED_DRIVER_PASSWORD are not set")
            print("to your own passwords, so no accounts were created. Set them and redeploy.")
            return
        report = seed_database(session)
        print(f"Empty database: demo data created ({report.total_added()} rows).")


def build_app():
    """Return the team's FastAPI app with the built frontend served from the same address."""
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    from app.main import create_app

    application = create_app()
    index_file = FRONTEND_DIST / "index.html"
    if not index_file.exists():
        raise SystemExit(f"Frontend build not found: {index_file}. Run `npm run build` first.")

    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        application.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    dist_root = FRONTEND_DIST.resolve()

    @application.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        """Serve a real file when it exists, otherwise index.html (React Router pages)."""
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (dist_root / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(dist_root):
            return FileResponse(candidate)
        return FileResponse(index_file)

    return application


def main() -> None:
    import uvicorn

    seed_if_empty()
    if not os.environ.get("ORS_API_KEY"):
        print("Note: ORS_API_KEY is not set, so address search and route generation will not work.")
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(build_app(), host="0.0.0.0", port=port, proxy_headers=True, forwarded_allow_ips="*")


if __name__ == "__main__":
    main()
