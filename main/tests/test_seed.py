import re
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from main.management.commands.seed_movies import MOVIES
from main.models import Movie


POSTER_PATTERN = re.compile(r"^https://upload\.wikimedia\.org/.+\.(?:jpe?g|png)$")
TRAILER_PATTERN = re.compile(r"^https://www\.youtube\.com/watch\?v=[\w-]{11}$")
REQUIRED_GENRES = {
    "Sci-Fi",
    "Thriller",
    "Action",
    "Drama",
    "Cyberpunk",
    "Crime",
    "Adventure",
    "Fantasy",
}


class SeedMoviesCommandTests(TestCase):
    def test_seed_creates_and_updates_catalog_idempotently(self):
        output = StringIO()

        call_command("seed_movies", stdout=output)

        self.assertEqual(Movie.objects.count(), 50)
        self.assertEqual(Movie.objects.values("title").distinct().count(), 50)
        self.assertEqual(
            Movie.objects.filter(trailer_url__contains="youtube.com").count(), 50
        )
        self.assertEqual(
            Movie.objects.filter(poster_url__startswith="https://").count(), 50
        )
        self.assertTrue(
            Movie.objects.filter(actors__isnull=False).exclude(actors="").exists()
        )
        self.assertTrue(User.objects.filter(username="kma_curator").exists())
        self.assertIn("Seeded 50 movies", output.getvalue())

        call_command("seed_movies", stdout=output)

        self.assertEqual(Movie.objects.count(), 50)
        self.assertIn("0 created, 50 updated", output.getvalue())

    def test_catalog_is_a_complete_multiple_of_five(self):
        self.assertEqual(len(MOVIES), 50)
        self.assertEqual(len(MOVIES) % 5, 0)
        self.assertEqual(len({movie["title"] for movie in MOVIES}), 50)

    def test_every_movie_has_verified_https_media_and_complete_metadata(self):
        call_command("seed_movies", stdout=StringIO())

        for movie in Movie.objects.all():
            with self.subTest(title=movie.title):
                for field in (
                    "title",
                    "director",
                    "actors",
                    "genre",
                    "country",
                    "description",
                    "poster_url",
                    "trailer_url",
                ):
                    self.assertTrue(getattr(movie, field).strip())
                self.assertTrue(1888 <= movie.year <= 2100)
                self.assertTrue(0 <= movie.rating <= 10)
                self.assertTrue(movie.poster_url.startswith("https://"))
                self.assertRegex(movie.poster_url, POSTER_PATTERN)
                self.assertRegex(movie.trailer_url, TRAILER_PATTERN)
                self.assertGreaterEqual(
                    len(re.findall(r"[.!?](?:\s|$)", movie.description)), 2
                )

    def test_catalog_covers_every_required_genre(self):
        call_command("seed_movies", stdout=StringIO())

        genres = {
            genre.strip()
            for movie in Movie.objects.all()
            for genre in movie.genre.split(",")
        }

        self.assertTrue(REQUIRED_GENRES.issubset(genres))
