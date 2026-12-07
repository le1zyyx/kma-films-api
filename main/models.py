from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Movie(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    director = models.CharField(max_length=120, blank=True)
    year = models.PositiveIntegerField(
        validators=[MinValueValidator(1888), MaxValueValidator(2100)]
    )
    rating = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(10)]
    )
    country = models.CharField(max_length=120, blank=True)
    genre = models.CharField(max_length=120, blank=True)
    actors = models.CharField(max_length=300, blank=True)
    poster_url = models.URLField(max_length=500, blank=True)
    trailer_url = models.URLField(max_length=500, blank=True)
    creator = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="created_movies"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.year})"


class Vote(models.Model):
    LIKE = 1
    DISLIKE = -1

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="votes")
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="votes")
    value = models.SmallIntegerField(
        choices=[(LIKE, "Like"), (DISLIKE, "Dislike")]
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "movie")

    def __str__(self):
        return f"{self.user.username} -> {self.movie.title}: {self.value}"


class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="favorites")
    movie = models.ForeignKey(
        Movie, on_delete=models.CASCADE, related_name="favorited_by"
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "movie")

    def __str__(self):
        return f"{self.user.username} favorite: {self.movie.title}"


class Watchlist(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="watchlist_entries"
    )
    movie = models.ForeignKey(
        Movie, on_delete=models.CASCADE, related_name="watchlisted_by"
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "movie")
        ordering = ["-added_at"]

    def __str__(self):
        return f"{self.user.username} watchlist: {self.movie.title}"


class Comment(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="comments"
    )
    body = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Comment by {self.author.username} on {self.movie.title}"
