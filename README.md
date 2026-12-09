# 🚚 KohaRoute

![banner](/img/banner.jpg)

**Donation pickup booking and route planning for community groups in Auckland, New Zealand.**

Donors book a pickup online. An admin reviews each booking, then generates optimised routes for the day's drivers and vehicles with one click. Drivers follow their route on a phone and mark each stop Completed or Missed.

> **Note:** This repository continues **KohaRoute**, a 3-week team project (3 one-week agile sprints).
> The original team repository, kept as submitted, is https://github.com/osy0602/KohaRoute.
> Work in this repository after 2026-11-27 is my own improvement of the project.

<a href="https://koharoute.onrender.com/"><img src="https://img.shields.io/badge/Live%20Demo-2E7D32?style=for-the-badge&logoColor=white"/></a>


<br/>

# 🔑 Try the Demo

**Live demo:** [LIVE_DEMO_URL](https://koharoute.onrender.com/)

> The demo runs on a free plan and sleeps after 15 minutes without visitors, so the first page can take about a minute to load.

| Role | How to try | Login |
| --- | --- | --- |
| Donor | **Book a pickup** and **Track a booking** on the home page | No login needed |
| Admin | **Staff login** | `admin@koharoute.test` / `KohaDemo-Admin1` |
| Driver | **Staff login** (best on a phone) | `driver1@koharoute.test` / `KohaDemo-Driver1` |

**Suggested walkthrough**
1. As a donor, book a pickup on a weekday and keep the reference number.
2. As the admin, approve the booking, then open **Routes**, pick that date and click **Generate**.
3. As the driver, open the route on a phone and mark the stop **Completed** or **Missed**.
4. Back as the admin, watch the live map and the daily totals update.

> This is a shared public demo with sample data. Please don't change the demo passwords. The data may be reset at any time.

<br/>

# ✨ Main Features

### 1. 📦 Donor Pickup Booking (US-02, US-03)
- **Book without an account:** Donors choose a pickup date (weekdays only, closed days excluded), size and quantity, item categories, and upload 1 to 3 photos.
- **Validated address search:** Address autocomplete uses the **OpenRouteService (ORS) Geocoding API**, limited to Auckland, so every booking has real coordinates for route planning.
- **Private photos:** Uploaded photos are re-encoded to remove EXIF and location metadata and are only visible to the admin and the assigned driver.
- **Track a booking:** Donors receive a reference number and can check the status (Pending, Approved, Scheduled, Completed, Missed or Rejected).

![booking](img/01-booking-form.png)
![track](img/03-track-booking.png)

### 2. ✅ Admin Booking Review and Vehicles (US-04, US-05)
- **Approve, reject or reschedule** pending bookings, with the photos and estimated weight and volume shown for each booking.
- **Vehicle management:** Add vehicles with weight (kg) and volume capacity, used as limits when routes are generated.

![admin review](img/05-admin-review.png)

### 3. 🗺️ One-Click Route Generation (US-06)
- **Optimisation with ORS:** One click sends the day's approved bookings, drivers and vehicles to the **ORS Optimization API (VROOM)**, which assigns stops to drivers and orders them within each vehicle's capacity.
- **Road geometry:** Each route is drawn on real roads and saves its total distance, duration and planned load.
- **Measured result:** On the demo data set, the generated plan was **5.9% shorter (84.0 km vs 89.3 km)** and **14.1% quicker (111 min vs 129 min)** than a plan made by hand on Google Maps (`scripts/compare_routes.py`).

![routes](img/07-generate-routes.png)
![comparison](img/E30-comparison-chart.jpg)

### 4. 📍 Live Map and Totals (US-07, US-08)
- **Live map:** The admin routes page shows every route and stop of the day on a Leaflet map (OpenStreetMap tiles). Each route has its own colour, Completed and Missed stops change colour, and the page refreshes automatically.
- **Daily totals:** Planned and completed weight and volume, missed stops and number of routes for the selected day (estimates from the booking size presets).

![live map](img/08-live-map.png)

### 5. 📱 Driver App (US-01, US-09, US-10)
- **Role-based login** for admins and drivers (JWT, bcrypt, login throttling).
- **Driver route on a phone:** Stops in order, item details and photos, and a button that opens **Google Maps** navigation to the next stop.
- **Complete or Missed:** Drivers mark each stop, with a remark for missed pickups; the booking status updates for the donor and the admin.

![driver route](img/10-driver-route-mobil.png)

<br/>

# 🙋 My Contributions

My team roles were **QA, DevOps and GitHub repository admin**, and I owned the admin user stories **US-04 to US-07**.

### During the team project
- **Repository and workflow:** Set up the monorepo (`backend/`, `frontend/`), `.gitignore`, `.env.example` files, the branch-per-user-story workflow and the team README.
- **Route generation with ORS (US-06):** Built the proof of concept (Geocoding → Optimization → map) that the team used to decide to replace a hand-written routing algorithm with the ORS Optimization API.
- **QA:** Wrote manual test cases for each user story in Given / When / Then form.
- **Design diagrams:** ERD, use case, class and sequence diagrams.
- **Windows executable:** Packaged the backend and the built frontend into a single `KohaRoute.exe` with PyInstaller, which creates and seeds its own database on first run, so the assessors could run the app without installing Python or Node.
- **Route comparison:** Wrote `scripts/compare_routes.py`, which compares a manual plan with the KohaRoute plan on the same ORS road network.

### After the assessment (this repository)
- **Find my reference:** Donors who lose their reference number can recover it with their name, phone number and pickup date. Wrong details always get the same generic answer, and repeated failures are rate-limited.
- **Driver account management:** A new admin page to add drivers, reset their passwords and deactivate or reactivate them (a driver with unfinished stops cannot be deactivated).
- **ORS API migration:** Moved all ORS calls to the new `api.heigit.org` host after the old host was shut down.
- **Free web deployment:** Packaged the app as one Docker container on **Render** with **Neon Postgres**, added Postgres support next to SQLite, moved photo storage into the database, and made the first start create the demo data once (see [Deployment](#️-deployment)).

![find reference](img/04-find-reference.png)
![drivers](img/11-admin-drivers.png)

<br/>

<!-- # 📐 Design

![use case](docs/images/usecase.png)
![erd](docs/images/erd.png)
![class](docs/images/class-1-domain-model.png)
![sequence](docs/images/sequence-2.png) -->

<br/>

# 🚀 Run Locally

**Backend** (Python 3.11+)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Mac: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Mac: cp .env.example .env, then add your ORS_API_KEY
python -m app.seed              # demo data and accounts
uvicorn app.main:app --reload
```

**Frontend** (Node.js 18+)
```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

Demo accounts are created by the seed script: `admin@koharoute.test`, `driver1@koharoute.test` (passwords in `backend/.env.example`).

**Tests:** `cd backend && python -m pytest`, `cd frontend && npm test`

<br/>

# ☁️ Deployment

```
GitHub (main) ──► Render Web Service (free, Docker)
                    └─ one container: FastAPI = /api/* + React build
                         ├─► Neon Postgres (free): bookings, users, routes, photos
                         └─► OpenRouteService: address search, route optimisation
```

| Part | Service (free tier) |
|---|---|
| App (FastAPI + React build in one Docker container) | Render Web Service |
| Database (bookings, users, routes, photos) | Neon Postgres |
| Geocoding and route optimisation | OpenRouteService (HeiGIT) |

**How it works**
- **One container:** A multi-stage `Dockerfile` builds the React app with Node, then runs FastAPI on Python, which serves both the API and the built pages from the same address. No CORS setup or second service is needed. This is the same idea as the Windows `.exe` launcher.
- **SQLite locally, Postgres online:** The app uses SQLite on a laptop and in the `.exe`, and Postgres when `DATABASE_URL` points to Neon. Only the database engine setup changed.
- **Photos in the database:** Render's free disk is wiped on every restart, so uploaded photos are stored in Postgres instead of on disk. Existing SQLite databases get the new column automatically.
- **First start:** `deploy/serve.py` creates the tables and the demo data only when the database is empty, so restarts and redeploys keep all data.
- **Secrets:** The ORS key, the Neon address, the login-signing key and the demo passwords are set as environment variables on Render and are never committed. `.dockerignore` keeps any local `.env` or database file out of the image.

<br/>

# 👥 Team

| <img width="150" src="https://avatars.githubusercontent.com/u/162084749?v=4"> | <img width="150" src="https://avatars.githubusercontent.com/u/199781205?v=4"> | <img width="150" src="https://avatars.githubusercontent.com/u/311896829?v=4"> | <img width="150" src="https://avatars.githubusercontent.com/u/311586675?v=4"> |
| --- | --- | --- | --- |
| [Seyoung Oh](https://github.com/osy0602)<br/> | [Chaw Theingi](https://github.com/chawtg) | [Daniel Banggawan](https://github.com/banggawandaniel-blip) | [Keen James Salino](https://github.com/keensalino14) |

<br/>

# 🏆 Skills

## Programming Language
<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white"/> <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black"/>

## Framework & Library
<img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white"/> <img src="https://img.shields.io/badge/React-61DAFB?style=for-the-badge&logo=react&logoColor=black"/> <img src="https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white"/> <img src="https://img.shields.io/badge/Leaflet-199900?style=for-the-badge&logo=leaflet&logoColor=white"/> <img src="https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white"/>

## Database
<img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white"/> <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white"/>

## API
<img src="https://img.shields.io/badge/OpenRouteService-E3001B?style=for-the-badge&logoColor=white"/> <img src="https://img.shields.io/badge/OpenStreetMap-7EBC6F?style=for-the-badge&logo=openstreetmap&logoColor=white"/>

## Testing
<img src="https://img.shields.io/badge/Pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white"/> <img src="https://img.shields.io/badge/Vitest-6E9F18?style=for-the-badge&logo=vitest&logoColor=white"/>

## Deployment
<img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white"/> <img src="https://img.shields.io/badge/Render-000000?style=for-the-badge&logo=render&logoColor=white"/> <img src="https://img.shields.io/badge/Neon-00E599?style=for-the-badge&logoColor=black"/> <img src="https://img.shields.io/badge/PyInstaller-FFD43B?style=for-the-badge&logoColor=black"/>

## Source Code Management & Communication
<img src="https://img.shields.io/badge/Github-000000?style=for-the-badge&logo=github&logoColor=white"/> <img src="https://img.shields.io/badge/Microsoft%20Teams-6264A7?style=for-the-badge&logo=microsoftteams&logoColor=white"/>
