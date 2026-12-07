from unittest.mock import Mock, patch

import requests
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


def build_response(payload):
    response = Mock()
    response.json.return_value = payload
    response.raise_for_status.return_value = None
    return response


OMDB_PAYLOAD = {
    "Title": "Inception",
    "Year": "2010",
    "Rated": "PG-13",
    "Director": "Christopher Nolan",
    "Actors": "Leonardo DiCaprio, Joseph Gordon-Levitt, Elliot Page",
    "Genre": "Action, Adventure, Sci-Fi",
    "Country": "United States, United Kingdom",
    "imdbRating": "8.8",
    "Plot": "A thief who steals corporate secrets through dream-sharing.",
    "Poster": "https://m.media-amazon.com/images/poster.jpg",
    "Response": "True",
}


class OMDbLookupTests(APITestCase):
    def setUp(self):
        self.url = reverse("movie_lookup")

    def test_title_is_required(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", response.data["detail"].lower())

    @override_settings(OMDB_API_KEY="")
    @patch("main.views.requests.get")
    def test_unconfigured_lookup_returns_clean_503(self, mock_get):
        response = self.client.get(self.url, {"title": "Inception"})

        self.assertEqual(
            response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE
        )
        self.assertIn("OMDB_API_KEY", response.data["detail"])
        mock_get.assert_not_called()

    @override_settings(OMDB_API_KEY="demo-key")
    @patch("main.views.requests.get")
    def test_successful_lookup_maps_metadata(self, mock_get):
        mock_get.return_value = build_response(OMDB_PAYLOAD)

        response = self.client.get(self.url, {"title": "Inception"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Inception")
        self.assertEqual(response.data["year"], 2010)
        self.assertEqual(response.data["director"], "Christopher Nolan")
        self.assertIn("Leonardo DiCaprio", response.data["actors"])
        self.assertEqual(response.data["genre"], "Action, Adventure, Sci-Fi")
        self.assertEqual(response.data["country"], "United States, United Kingdom")
        self.assertEqual(response.data["rating"], 8.8)
        self.assertEqual(
            response.data["poster_url"],
            "https://m.media-amazon.com/images/poster.jpg",
        )

        mock_get.assert_called_once()
        called_kwargs = mock_get.call_args.kwargs
        self.assertEqual(called_kwargs["params"]["t"], "Inception")
        self.assertEqual(called_kwargs["params"]["apikey"], "demo-key")
        self.assertEqual(called_kwargs["timeout"], 8)

    @override_settings(OMDB_API_KEY="demo-key")
    @patch("main.views.requests.get")
    def test_missing_movie_returns_404(self, mock_get):
        mock_get.return_value = build_response(
            {"Response": "False", "Error": "Movie not found!"}
        )

        response = self.client.get(self.url, {"title": "Unknown Title"})

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data["detail"], "Movie not found!")

    @override_settings(OMDB_API_KEY="demo-key")
    @patch("main.views.requests.get")
    def test_network_error_returns_502(self, mock_get):
        mock_get.side_effect = requests.Timeout("timed out")

        response = self.client.get(self.url, {"title": "Inception"})

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIn("unavailable", response.data["detail"].lower())

    @override_settings(OMDB_API_KEY="demo-key")
    @patch("main.views.requests.get")
    def test_invalid_json_returns_502(self, mock_get):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.side_effect = ValueError("bad payload")
        mock_get.return_value = response

        result = self.client.get(self.url, {"title": "Inception"})

        self.assertEqual(result.status_code, status.HTTP_502_BAD_GATEWAY)

    @override_settings(OMDB_API_KEY="demo-key")
    @patch("main.views.requests.get")
    def test_na_values_are_normalized(self, mock_get):
        mock_get.return_value = build_response(
            {
                "Response": "True",
                "Title": "Unknown",
                "Year": "N/A",
                "Director": "N/A",
                "Actors": "N/A",
                "Genre": "N/A",
                "Country": "N/A",
                "imdbRating": "N/A",
                "Plot": "N/A",
                "Poster": "N/A",
            }
        )

        response = self.client.get(self.url, {"title": "Unknown"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["year"])
        self.assertEqual(response.data["rating"], 0)
        self.assertEqual(response.data["poster_url"], "")
