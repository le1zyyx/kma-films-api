import time

import requests
from django.core.management.base import BaseCommand, CommandError

from main.management.commands.seed_movies import MOVIES


USER_AGENT = "kma-films-api/1.0 (https://github.com/le1zyyx/kma-films-api)"
RETRYABLE_STATUSES = {429, 500, 502, 503, 504}


class Command(BaseCommand):
    help = (
        "Verify that every poster returns an HTTPS image and every trailer "
        "resolves to a live YouTube video."
    )

    def add_arguments(self, parser):
        parser.add_argument("--attempts", type=int, default=3)
        parser.add_argument("--delay", type=float, default=0.4)
        parser.add_argument("--timeout", type=float, default=30.0)
        parser.add_argument("--skip-trailers", action="store_true")

    def handle(self, *args, **options):
        attempts = max(1, options["attempts"])
        delay = max(0.0, options["delay"])
        timeout = max(1.0, options["timeout"])

        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        poster_failures = []
        trailer_failures = []

        for movie in MOVIES:
            poster_url = movie["poster_url"]
            ok, detail = self._check_poster(
                session, poster_url, attempts, delay, timeout
            )
            if not ok:
                poster_failures.append((movie["title"], poster_url, detail))
            self._progress("poster", movie["title"], ok, detail)

        if not options["skip_trailers"]:
            for movie in MOVIES:
                trailer_url = movie["trailer_url"]
                ok, detail = self._check_trailer(
                    session, trailer_url, attempts, delay, timeout
                )
                if not ok:
                    trailer_failures.append((movie["title"], trailer_url, detail))
                self._progress("trailer", movie["title"], ok, detail)

        self.stdout.write("")
        self.stdout.write(
            f"Posters verified: {len(MOVIES) - len(poster_failures)}/{len(MOVIES)}"
        )
        if not options["skip_trailers"]:
            self.stdout.write(
                f"Trailers verified: "
                f"{len(MOVIES) - len(trailer_failures)}/{len(MOVIES)}"
            )

        failures = poster_failures + trailer_failures
        if failures:
            for title, url, detail in failures:
                self.stderr.write(f"FAIL {title}: {url} ({detail})")
            raise CommandError(f"{len(failures)} media URLs failed verification.")

        self.stdout.write(self.style.SUCCESS("All seeded media URLs are live."))

    def _progress(self, kind, title, ok, detail):
        label = "OK  " if ok else "FAIL"
        self.stdout.write(f"{label} {kind:<7} {title} ({detail})")

    def _check_poster(self, session, url, attempts, delay, timeout):
        if not url.startswith("https://"):
            return False, "not HTTPS"

        last_detail = ""
        for attempt in range(attempts):
            try:
                response = session.get(url, timeout=timeout, stream=True)
                try:
                    content_type = response.headers.get("content-type", "")
                    status = response.status_code
                finally:
                    response.close()
            except requests.RequestException as exc:
                last_detail = type(exc).__name__
            else:
                last_detail = f"{status} {content_type or 'no content-type'}"
                if status == 200 and content_type.startswith("image/"):
                    return True, last_detail
                if status not in RETRYABLE_STATUSES:
                    return False, last_detail

            if attempt + 1 < attempts:
                time.sleep(delay * (attempt + 1))

        return False, last_detail

    def _check_trailer(self, session, url, attempts, delay, timeout):
        if not url.startswith("https://www.youtube.com/watch?v="):
            return False, "not a YouTube watch URL"

        last_detail = ""
        for attempt in range(attempts):
            try:
                response = session.get(
                    "https://www.youtube.com/oembed",
                    params={"url": url, "format": "json"},
                    timeout=timeout,
                )
            except requests.RequestException as exc:
                last_detail = type(exc).__name__
            else:
                last_detail = str(response.status_code)
                if response.status_code == 200:
                    title = response.json().get("title", "")
                    return True, title or "live video"
                if response.status_code not in RETRYABLE_STATUSES:
                    return False, last_detail

            if attempt + 1 < attempts:
                time.sleep(delay * (attempt + 1))

        return False, last_detail
