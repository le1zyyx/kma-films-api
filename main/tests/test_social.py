from django.urls import reverse
from rest_framework import status

from main.models import Comment, Favorite, Vote, Watchlist
from main.tests.base import BaseAPITestCase


class VoteTests(BaseAPITestCase):
    def test_like_dislike_and_remove_vote(self):
        self.client.force_authenticate(self.other)

        like = self.client.post(reverse("movie_like", args=[self.movie.pk]))
        self.assertEqual(like.status_code, status.HTTP_200_OK)
        self.assertEqual(like.data["user_vote"], Vote.LIKE)
        self.assertEqual(like.data["likes_count"], 1)

        repeated_like = self.client.post(reverse("movie_like", args=[self.movie.pk]))
        self.assertEqual(repeated_like.status_code, status.HTTP_200_OK)
        self.assertEqual(repeated_like.data["likes_count"], 1)

        dislike = self.client.post(reverse("movie_dislike", args=[self.movie.pk]))
        self.assertEqual(dislike.status_code, status.HTTP_200_OK)
        self.assertEqual(dislike.data["user_vote"], Vote.DISLIKE)
        self.assertEqual(dislike.data["likes_count"], 0)
        self.assertEqual(dislike.data["dislikes_count"], 1)

        removed = self.client.delete(reverse("movie_vote", args=[self.movie.pk]))
        self.assertEqual(removed.status_code, status.HTTP_200_OK)
        self.assertFalse(Vote.objects.filter(movie=self.movie).exists())

    def test_voting_requires_authentication(self):
        response = self.client.post(reverse("movie_like", args=[self.movie.pk]))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_legacy_vote_endpoint_rejects_duplicates(self):
        self.client.force_authenticate(self.other)
        payload = {"movie": self.movie.pk, "value": Vote.LIKE}

        first = self.client.post(reverse("vote_list"), payload, format="json")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)

        second = self.client.post(reverse("vote_list"), payload, format="json")
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)


class FavoriteTests(BaseAPITestCase):
    def test_add_list_and_remove_favorite(self):
        self.client.force_authenticate(self.other)
        url = reverse("favorite_list")

        created = self.client.post(
            url, {"movie_id": self.movie.pk}, format="json"
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["movie"]["title"], "Inception")

        listed = self.client.get(url)
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listed.data), 1)

        profile = self.client.get(reverse("user_profile"))
        self.assertEqual(profile.data["favorites_count"], 1)

        removed = self.client.delete(
            reverse("favorite_by_movie", args=[self.movie.pk])
        )
        self.assertEqual(removed.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Favorite.objects.filter(user=self.other).exists())

    def test_duplicate_favorite_returns_bad_request(self):
        self.client.force_authenticate(self.other)
        Favorite.objects.create(user=self.other, movie=self.movie)

        response = self.client.post(
            reverse("favorite_list"), {"movie_id": self.movie.pk}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_removing_missing_favorite_returns_not_found(self):
        self.client.force_authenticate(self.other)

        response = self.client.delete(
            reverse("favorite_by_movie", args=[self.movie.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_favorites_require_authentication(self):
        response = self.client.get(reverse("favorite_list"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class WatchlistTests(BaseAPITestCase):
    def test_add_list_and_remove_watchlist_entry(self):
        self.client.force_authenticate(self.other)
        url = reverse("watchlist_list")

        created = self.client.post(
            url, {"movie_id": self.movie.pk}, format="json"
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["movie"]["id"], self.movie.pk)

        listed = self.client.get(url)
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listed.data), 1)

        profile = self.client.get(reverse("user_profile"))
        self.assertEqual(profile.data["watchlist_count"], 1)

        removed = self.client.delete(
            reverse("watchlist_by_movie", args=[self.movie.pk])
        )
        self.assertEqual(removed.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Watchlist.objects.filter(user=self.other).exists())

    def test_duplicate_watchlist_entry_returns_bad_request(self):
        self.client.force_authenticate(self.other)
        Watchlist.objects.create(user=self.other, movie=self.movie)

        response = self.client.post(
            reverse("watchlist_list"), {"movie_id": self.movie.pk}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_watchlist_is_private(self):
        self.client.force_authenticate(self.owner)
        Watchlist.objects.create(user=self.owner, movie=self.movie)

        self.client.force_authenticate(self.other)
        response = self.client.get(reverse("watchlist_list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])


class CommentTests(BaseAPITestCase):
    def test_public_can_read_comments(self):
        Comment.objects.create(
            movie=self.movie, author=self.other, body="A strong opening."
        )

        response = self.client.get(
            reverse("movie_comments", args=[self.movie.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["author_username"], "other")

    def test_authenticated_user_can_post_comment(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            reverse("movie_comments", args=[self.movie.pk]),
            {"body": "The ending still holds up."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        comment = Comment.objects.get(pk=response.data["id"])
        self.assertEqual(comment.author, self.other)
        self.assertEqual(comment.movie, self.movie)

        detail = self.client.get(reverse("movie_detail", args=[self.movie.pk]))
        self.assertEqual(detail.data["comments_count"], 1)

    def test_anonymous_cannot_post_comment(self):
        response = self.client.post(
            reverse("movie_comments", args=[self.movie.pk]),
            {"body": "No account required?"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_comment_body_is_validated(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            reverse("movie_comments", args=[self.movie.pk]),
            {"body": "x"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("body", response.data)

    def test_only_author_or_staff_can_delete_comment(self):
        comment = Comment.objects.create(
            movie=self.movie, author=self.other, body="Worth rewatching."
        )
        url = reverse("comment_detail", args=[comment.pk])

        self.client.force_authenticate(self.owner)
        forbidden = self.client.delete(url)
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.other)
        deleted = self.client.delete(url)
        self.assertEqual(deleted.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())

    def test_staff_can_delete_any_comment(self):
        comment = Comment.objects.create(
            movie=self.movie, author=self.other, body="Moderation target."
        )
        self.client.force_authenticate(self.staff)

        response = self.client.delete(
            reverse("comment_detail", args=[comment.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_author_can_edit_own_comment(self):
        comment = Comment.objects.create(
            movie=self.movie, author=self.other, body="First take."
        )
        self.client.force_authenticate(self.other)

        response = self.client.patch(
            reverse("comment_detail", args=[comment.pk]),
            {"body": "Second take."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        comment.refresh_from_db()
        self.assertEqual(comment.body, "Second take.")
