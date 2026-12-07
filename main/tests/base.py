from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from main.models import Movie


class BaseAPITestCase(APITestCase):
    password = "Str0ngPass!234"

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password=self.password,
        )
        self.other = User.objects.create_user(
            username="other",
            email="other@example.com",
            password=self.password,
        )
        self.staff = User.objects.create_user(
            username="staff",
            email="staff@example.com",
            password=self.password,
            is_staff=True,
        )
        self.movie = Movie.objects.create(
            title="Inception",
            description="A thief enters dreams to plant an idea.",
            director="Christopher Nolan",
            year=2010,
            rating=8.8,
            country="USA",
            genre="Sci-Fi",
            actors="Leonardo DiCaprio, Joseph Gordon-Levitt",
            poster_url="https://example.com/inception.jpg",
            trailer_url="https://www.youtube.com/watch?v=YoHD9XEInc0",
            creator=self.owner,
        )

    def create_movie(self, **overrides):
        payload = {
            "title": "The Matrix",
            "description": "A hacker discovers the truth about reality.",
            "director": "Lana Wachowski",
            "year": 1999,
            "rating": 8.7,
            "country": "USA",
            "genre": "Sci-Fi, Action",
            "actors": "Keanu Reeves, Carrie-Anne Moss",
            "poster_url": "https://example.com/matrix.jpg",
            "trailer_url": "https://www.youtube.com/watch?v=vKQi3bBA1y8",
            "creator": self.owner,
        }
        payload.update(overrides)
        return Movie.objects.create(**payload)
