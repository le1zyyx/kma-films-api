# KMA Films API

Django REST API for a movie discovery platform. I built it as the backend for the [KMA Films web client](https://github.com/le1zyyx/kma-films-web), with JWT authentication, rich movie metadata, community reviews, voting, favorites, and a personal watchlist.

## Stack

- Python 3.12 and Django 5.2 LTS
- Django REST Framework
- Simple JWT with access and refresh tokens plus blacklist support
- django-cors-headers for the local frontend on port 5500
- SQLite for local development, ready for any Django database backend
- OMDb API for optional metadata lookup

## Features

- Email and username registration with password validation
- JWT login, refresh, verification, and logout with token blacklisting
- Movie catalog with search, genre and year filters, plus rating, year, title and recency ordering
- Movie CRUD with object-level ownership checks
- Poster URL, trailer URL, and cast metadata on every movie
- Like and dislike voting with one vote per user
- Favorites and watchlist endpoints scoped to the authenticated user
- Movie comments with author-only and staff-only deletion
- OMDb lookup that degrades to a clean JSON error when the key is missing or the service fails
- Curated seed catalog of 50 films across science fiction, thriller, action, drama, cyberpunk, crime, adventure, and fantasy
- Automated API tests and a GitHub Actions workflow on Python 3.12

## Project layout

```text
kma-films-api/
├── .github/workflows/ci.yml
├── kma_films_site/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── main/
│   ├── management/commands/seed_movies.py
│   ├── migrations/
│   ├── tests/
│   ├── admin.py
│   ├── models.py
│   ├── permissions.py
│   ├── serializers.py
│   ├── urls.py
│   └── views.py
├── .env.example
├── .gitignore
├── manage.py
├── README.md
└── requirements.txt
```

## Local setup

```bash
git clone https://github.com/le1zyyx/kma-films-api.git
cd kma-films-api

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
python manage.py migrate
python manage.py seed_movies
python manage.py runserver
```

The API is available at `http://127.0.0.1:8000/api/`. The Django admin is at `http://127.0.0.1:8000/admin/` after `python manage.py createsuperuser`.

## Environment variables

Copy `.env.example` to `.env` and adjust the values. Local defaults keep the project runnable without a `.env`, but production must override them.

- `DJANGO_SECRET_KEY`: signing key for sessions and JWTs. Replace the development fallback before deployment.
- `DJANGO_DEBUG`: enables debug mode. Defaults to `True` locally.
- `DJANGO_ALLOWED_HOSTS`: comma-separated host list. Defaults to `localhost,127.0.0.1`.
- `DJANGO_LOG_LEVEL`: root log level. Defaults to `INFO`.
- `CORS_ALLOWED_ORIGINS`: comma-separated browser origins. Defaults to `http://127.0.0.1:5500,http://localhost:5500`.
- `CSRF_TRUSTED_ORIGINS`: comma-separated trusted origins for unsafe browser requests.
- `OMDB_API_KEY`: OMDb API key. The lookup endpoint stays disabled until this is set.

When `DJANGO_DEBUG` is `False`, the settings also enable HTTPS redirects, secure cookies, HSTS, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and a same-origin referrer policy.

## Authentication

Registration returns the user object and both JWT tokens.

```http
POST /api/auth/register/
Content-Type: application/json

{
  "username": "viewer",
  "email": "viewer@example.com",
  "password": "Str0ngPass!234",
  "password_check": "Str0ngPass!234",
  "first_name": "New",
  "last_name": "Viewer"
}
```

Login uses the same credentials against `/api/auth/login/` or `/api/token/`.

```http
POST /api/auth/login/
Content-Type: application/json

{
  "username": "viewer",
  "password": "Str0ngPass!234"
}
```

Send the access token on protected requests:

```http
Authorization: Bearer <access_token>
```

Refresh pairs with `POST /api/token/refresh/`. Logout accepts a refresh token at `POST /api/auth/logout/` and blacklists it.

## API reference

All application routes live under `/api/`. The original root routes such as `/movies/`, `/favorites/`, `/votes/`, and `/profile/` remain as compatibility aliases.

### Movies

- `GET /api/movies/` lists movies. Public.
- `POST /api/movies/` creates a movie. Authenticated users only.
- `GET /api/movies/{id}/` returns one movie with vote and comment counts. Public.
- `PUT /api/movies/{id}/` and `PATCH /api/movies/{id}/` update a movie. Creator or staff only.
- `DELETE /api/movies/{id}/` removes a movie. Creator or staff only.
- `GET /api/movies/lookup/?title=Inception` proxies an OMDb metadata lookup. Public.

Movie list query parameters:

- `search`: matches title, description, director, and actors.
- `genre`: case-insensitive genre match.
- `year`: exact release year.
- `ordering`: one of `rating`, `-rating`, `year`, `-year`, `created_at`, `-created_at`, `title`, `-title`. Defaults to `-created_at`.

Example: `GET /api/movies/?search=arrival&genre=sci-fi&year=2016&ordering=-rating`

### Voting

- `POST /api/movies/{id}/like/` records or updates a like.
- `POST /api/movies/{id}/dislike/` records or updates a dislike.
- `DELETE /api/movies/{id}/vote/` removes the current user's vote.

Each response includes `user_vote`, `likes_count`, and `dislikes_count`.

### Comments and reviews

- `GET /api/movies/{id}/comments/` lists comments. Public.
- `POST /api/movies/{id}/comments/` adds a comment. Authenticated users only.
- `PATCH /api/comments/{id}/` edits a comment. Author or staff only.
- `DELETE /api/comments/{id}/` removes a comment. Author or staff only.

Comment payload:

```json
{
  "body": "The soundtrack still holds up years later."
}
```

### Favorites and watchlist

- `GET /api/users/favorites/` lists the current user's favorites.
- `POST /api/users/favorites/` adds a favorite with `{"movie_id": 1}`.
- `DELETE /api/users/favorites/{movie_id}/` removes a favorite.
- `GET /api/users/watchlist/` lists the current user's watchlist.
- `POST /api/users/watchlist/` adds a watchlist entry with `{"movie_id": 1}`.
- `DELETE /api/users/watchlist/{movie_id}/` removes a watchlist entry.

All favorites and watchlist routes require authentication and only expose the current user's data.

### Profile

- `GET /api/users/profile/` returns the current user with favorites, watchlist, and comment counts.
- `PATCH /api/users/profile/` updates `username`, `email`, `first_name`, or `last_name`. Authenticated users only.

## OMDb lookup

`GET /api/movies/lookup/?title=...` returns normalized metadata:

```json
{
  "title": "Inception",
  "year": 2010,
  "director": "Christopher Nolan",
  "actors": "Leonardo DiCaprio, Joseph Gordon-Levitt, Elliot Page, Tom Hardy",
  "genre": "Action, Adventure, Sci-Fi",
  "country": "United States, United Kingdom",
  "rating": 8.8,
  "description": "A thief who steals corporate secrets through dream-sharing technology.",
  "poster_url": "https://m.media-amazon.com/images/poster.jpg"
}
```

Behavior:

- `400` when `title` is missing.
- `503` when `OMDB_API_KEY` is not configured.
- `404` when OMDb has no match.
- `502` when OMDb times out or returns an invalid payload.

The endpoint never raises an unhandled exception, so the frontend can show a useful message in every case.

## Seed data

```bash
python manage.py seed_movies
```

The command creates a `kma_curator` account with an unusable password and upserts 50 curated films with descriptions, directors, cast, genres, ratings, Wikimedia poster URLs, and YouTube trailers. Running it again updates the existing rows instead of duplicating them, and the count stays at 50 for clean five-column grid rows.

I keep every poster on HTTPS and verify each one returns HTTP 200 with an image content type before shipping catalog changes:

```bash
python manage.py verify_movie_media
```

The verifier also checks each trailer through the YouTube oEmbed endpoint and reports every dead or blocked URL.

## Tests

```bash
python manage.py check
python manage.py test
```

The suite covers registration, JWT login and refresh, logout blacklisting, profile updates, movie CRUD, ownership enforcement for movies and comments, search and filters, ordering validation, likes and dislikes, favorites, watchlist, comments, OMDb success and failure paths, seed idempotency, and the 50-film catalog with HTTPS poster and trailer validation.

The GitHub Actions workflow in `.github/workflows/ci.yml` runs Django checks, verifies migrations are current, applies migrations, and runs the full suite on Python 3.12 for every push and pull request to `main`.

## Notes

- Poster and trailer fields accept external URLs, so no media files are required for the seed catalog.
- Deleting a movie cascades to its votes, favorites, watchlist entries, and comments.
- Use `python manage.py createsuperuser` to access the admin and to test staff-level permissions.

## Related project

Frontend: [le1zyyx/kma-films-web](https://github.com/le1zyyx/kma-films-web)
