# torrent-web-manager

Torrent-web-manager is a lightweight web application that provides a unified dashboard
to manage multiple torrent clients via their official APIs.

The project starts with qBittorrent support but is designed to be extensible to other
clients (e.g. Transmission, Deluge) through a common abstraction layer.

The application never accesses the filesystem directly, ensuring seeding is always preserved.

## Documentation

See the [product wiki](docs/wiki/README.md) for features, actors, use cases, and acceptance criteria.

## Features

- Unified torrent dashboard (status, category, progress)
- Add torrents (magnet or URL)
- Smart rename of files and folders via client APIs
- Assisted reseeding and force recheck
- Media TODO list (Files, Movies, TV Series, Music)
- Single service: backend + frontend served by FastAPI

## Tech Stack

- Backend: Python, FastAPI
- Frontend: HTML, Bootstrap 5, Vanilla JavaScript
- Database: SQLite
- Torrent control: Official client Web APIs

## Project Goals

- Keep deployment simple
- Preserve torrent seeding
- Provide a cleaner UI than default torrent web interfaces
- Support multiple torrent clients through a shared API
- Be easy to extend (metadata, automation, RSS, etc.)

## Run (Development)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn src.main:app --reload
```
Open: http://localhost:8000

