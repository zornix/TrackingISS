# ISS Tracker: Stack & Current Features

This document provides a concise overview of the technologies used in the ISS Tracker project and the features that are currently implemented.

## Tech Stack

The project is split into a Python backend and a React frontend, orchestrated via Docker.

### Frontend
- **Framework:** React 18 with Vite for fast bundling and development.
- **Styling:** Tailwind CSS (configured in `tailwind.config.js`) utilizing modern utility classes.
- **3D Visualization:** `react-globe.gl` and `three.js` to render an interactive 3D globe.
- **Date Utilities:** `date-fns` for formatting and handling times.

### Backend
- **Framework:** FastAPI running on Uvicorn (async Python 3.11+).
- **Astronomy & Satellite Math:**
  - `Skyfield` for TLE-based orbital tracking and pass predictions.
  - `Astral` and `pytz` for calculating sunrises, sunsets, and darkness checks.
- **Geocoding:** `geopy` communicating with Nominatim (proxied) to convert city names to coordinates.
- **HTTP Client:** `httpx` for async API requests (e.g. fetching TLE data and ISS positions).

### Infrastructure
- **Containerization:** Docker & Docker Compose (`docker-compose.yml`), making it trivial to spin up both the frontend and backend services together.

---

## What is Currently Built

The application is a comprehensive, real-time International Space Station tracker with the following capabilities:

### 1. Interactive 3D Globe
- Displays a live 3D globe with a procedural ISS mesh (including truss and solar arrays).
- Shows the **ISS footprint** (a cyan circle indicating the ground area from which the ISS is currently visible).

### 2. Real-Time Telemetry & Tracking
- **Live Telemetry:** Polls latitude, longitude, altitude, velocity, and illumination status every 5 seconds.
- **Orbital Track:** Computes and displays the past 45 minutes (orange) and future 45 minutes (cyan) of the ISS's path using TLE (Two-Line Element) data.

### 3. Pass Predictions & Visibility
- **Upcoming Passes:** Calculates rise, peak, and set times for the ISS, including maximum elevation and duration.
- **Visibility Checks:** Performs a precise three-condition visibility test (ISS must be sunlit, observer must be in darkness, and observer must be within the footprint).
- **Configurable Pass Window:** Users can view predicted passes for 1, 3, 5, or 7 days into the future.

### 4. Location Management
- **Search & Geolocation:** Users can search for a city via a Nominatim proxy, use browser geolocation, or simply click on the 3D globe to set their observer location.
