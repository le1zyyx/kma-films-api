from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView

from main import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("main.urls")),
    path("", views.home, name="home"),
    path("movies/", views.MovieListView.as_view(), name="legacy_movies"),
    path(
        "movies/<int:pk>/",
        views.MovieDetailView.as_view(),
        name="legacy_movie_detail",
    ),
    path("votes/", views.VoteListView.as_view(), name="legacy_votes"),
    path(
        "votes/<int:pk>/",
        views.VoteDetailView.as_view(),
        name="legacy_vote_detail",
    ),
    path(
        "favorites/",
        views.FavoriteListCreateView.as_view(),
        name="legacy_favorites",
    ),
    path(
        "favorites/<int:pk>/",
        views.FavoriteDetailView.as_view(),
        name="legacy_favorite_detail",
    ),
    path("profile/", views.ProfileView.as_view(), name="legacy_profile"),
    path("auth/register/", views.register_user, name="register"),
    path("auth/login/", TokenObtainPairView.as_view(), name="legacy_login"),
    path("auth/logout/", views.logout_user, name="legacy_logout"),
    path("csrf/", views.get_csrf_token, name="csrf"),
]
