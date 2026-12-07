from django.contrib import admin

from .models import Comment, Favorite, Movie, Vote, Watchlist


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ("title", "year", "rating", "genre", "creator", "created_at")
    list_filter = ("genre", "year", "created_at")
    search_fields = ("title", "director", "actors", "description")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("movie", "author", "created_at")
    search_fields = ("body", "author__username", "movie__title")


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ("movie", "user", "value", "created_at")
    list_filter = ("value",)


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("movie", "user", "added_at")


@admin.register(Watchlist)
class WatchlistAdmin(admin.ModelAdmin):
    list_display = ("movie", "user", "added_at")
