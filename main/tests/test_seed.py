from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from main.models import Movie


class SeedMoviesCommandTests(TestCase):
    def test_seed_creates_and_updates_catalog_idempotently(self):
        output = StringIO()

        call_command("seed_movies", stdout=output)

        self.assertEqual(Movie.objects.count(), 8)
        self.assertEqual(
            Movie.objects.filter(trailer_url__contains="youtube.com").count(), 8
        )
        self.assertEqual(
            Movie.objects.filter(poster_url__startswith="https://").count(), 8
        )
        self.assertTrue(
            Movie.objects.filter(actors__isnull=False).exclude(actors="").exists()
        )
        self.assertTrue(User.objects.filter(username="kma_curator").exists())
        self.assertIn("Seeded 8 movies", output.getvalue())

        call_command("seed_movies", stdout=output)

        self.assertEqual(Movie.objects.count(), 8)
        self.assertIn("0 created, 8 updated", output.getvalue())
