from django.urls import reverse
from rest_framework import status

from main.models import Movie
from main.tests.base import BaseAPITestCase


class MovieCRUDTests(BaseAPITestCase):
    def movie_payload(self, **overrides):
        payload = {
            "title": "Arrival",
            "description": "A linguist meets visitors from another world.",
            "director": "Denis Villeneuve",
            "year": 2016,
            "rating": 7.9,
            "country": "USA",
            "genre": "Sci-Fi, Drama",
            "actors": "Amy Adams, Jeremy Renner",
            "poster_url": "https://example.com/arrival.jpg",
            "trailer_url": "https://www.youtube.com/watch?v=tFMo3UJ4B4g",
        }
        payload.update(overrides)
        return payload

    def test_public_can_list_movies(self):
        self.create_movie(title="Se7en", year=1995, rating=8.6, genre="Thriller")

        response = self.client.get(reverse("movie_list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(response.data[0]["title"], "Se7en")
        self.assertEqual(response.data[0]["creator_username"], "owner")

    def test_anonymous_cannot_create_movie(self):
        response = self.client.post(
            reverse("movie_list"), self.movie_payload(), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_authenticated_user_creates_movie(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            reverse("movie_list"),
            self.movie_payload(creator=self.owner.pk),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Movie.objects.get(title="Arrival")
        self.assertEqual(created.creator, self.other)
        self.assertEqual(response.data["creator"], self.other.pk)

    def test_public_can_read_movie_detail(self):
        response = self.client.get(reverse("movie_detail", args=[self.movie.pk]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Inception")
        self.assertEqual(response.data["likes_count"], 0)
        self.assertEqual(response.data["user_vote"], 0)

    def test_owner_can_update_movie(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            reverse("movie_detail", args=[self.movie.pk]),
            {"rating": 9.1},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.movie.refresh_from_db()
        self.assertEqual(self.movie.rating, 9.1)

    def test_non_owner_cannot_update_movie(self):
        self.client.force_authenticate(self.other)
        response = self.client.patch(
            reverse("movie_detail", args=[self.movie.pk]),
            {"rating": 1.0},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.movie.refresh_from_db()
        self.assertEqual(self.movie.rating, 8.8)

    def test_staff_can_update_movie(self):
        self.client.force_authenticate(self.staff)
        response = self.client.patch(
            reverse("movie_detail", args=[self.movie.pk]),
            {"rating": 9.2},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_owner_can_delete_movie(self):
        self.client.force_authenticate(self.owner)
        response = self.client.delete(
            reverse("movie_detail", args=[self.movie.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Movie.objects.filter(pk=self.movie.pk).exists())

    def test_non_owner_cannot_delete_movie(self):
        self.client.force_authenticate(self.other)
        response = self.client.delete(
            reverse("movie_detail", args=[self.movie.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Movie.objects.filter(pk=self.movie.pk).exists())

    def test_trailer_url_must_be_youtube(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("movie_list"),
            self.movie_payload(trailer_url="https://vimeo.com/123456"),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("trailer_url", response.data)

    def test_rating_must_be_between_zero_and_ten(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("movie_list"),
            self.movie_payload(rating=11),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("rating", response.data)


class MovieFilteringTests(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.matrix = self.create_movie(
            title="The Matrix",
            description="A hacker discovers a simulated reality.",
            year=1999,
            rating=8.7,
            genre="Sci-Fi, Action",
            director="Lana Wachowski",
            actors="Keanu Reeves",
        )
        self.se7en = self.create_movie(
            title="Se7en",
            description="Two detectives hunt a methodical killer.",
            year=1995,
            rating=8.6,
            genre="Thriller, Crime",
            director="David Fincher",
            actors="Morgan Freeman",
        )

    def test_search_matches_title_description_director_and_actors(self):
        response = self.client.get(reverse("movie_list"), {"search": "matrix"})
        self.assertEqual([item["title"] for item in response.data], ["The Matrix"])

        response = self.client.get(reverse("movie_list"), {"search": "Fincher"})
        self.assertEqual([item["title"] for item in response.data], ["Se7en"])

        response = self.client.get(reverse("movie_list"), {"search": "Keanu"})
        self.assertEqual([item["title"] for item in response.data], ["The Matrix"])

        response = self.client.get(reverse("movie_list"), {"search": "simulated"})
        self.assertEqual([item["title"] for item in response.data], ["The Matrix"])

    def test_genre_filter(self):
        response = self.client.get(reverse("movie_list"), {"genre": "thriller"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["title"] for item in response.data], ["Se7en"])

    def test_year_filter(self):
        response = self.client.get(reverse("movie_list"), {"year": 1999})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([item["title"] for item in response.data], ["The Matrix"])

    def test_invalid_year_returns_bad_request(self):
        response = self.client.get(reverse("movie_list"), {"year": "nineteen"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("detail", response.data)

    def test_ordering_by_rating(self):
        response = self.client.get(reverse("movie_list"), {"ordering": "-rating"})

        ratings = [item["rating"] for item in response.data]
        self.assertEqual(ratings, sorted(ratings, reverse=True))

    def test_ordering_by_year(self):
        response = self.client.get(reverse("movie_list"), {"ordering": "-year"})

        years = [item["year"] for item in response.data]
        self.assertEqual(years, [2010, 1999, 1995])

    def test_ordering_by_created_at_is_default(self):
        response = self.client.get(reverse("movie_list"))

        self.assertEqual(
            [item["title"] for item in response.data],
            ["Se7en", "The Matrix", "Inception"],
        )

    def test_invalid_ordering_returns_bad_request(self):
        response = self.client.get(reverse("movie_list"), {"ordering": "hack"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("detail", response.data)
