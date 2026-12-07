from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from . import views

urlpatterns = [
    path("auth/register/", views.register_user, name="api_register"),
    path("auth/login/", TokenObtainPairView.as_view(), name="api_login"),
    path("auth/logout/", views.logout_user, name="api_logout"),
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("token/verify/", TokenVerifyView.as_view(), name="token_verify"),
    path("csrf/", views.get_csrf_token, name="api_csrf"),
    path("movies/", views.MovieListView.as_view(), name="movie_list"),
    path("movies/lookup/", views.movie_lookup, name="movie_lookup"),
    path("movies/<int:pk>/", views.MovieDetailView.as_view(), name="movie_detail"),
    path(
        "movies/<int:pk>/comments/",
        views.MovieCommentListCreateView.as_view(),
        name="movie_comments",
    ),
    path("movies/<int:pk>/like/", views.MovieVoteView.as_view(), name="movie_like"),
    path(
        "movies/<int:pk>/dislike/",
        views.MovieDislikeView.as_view(),
        name="movie_dislike",
    ),
    path("movies/<int:pk>/vote/", views.MovieVoteView.as_view(), name="movie_vote"),
    path("comments/<int:pk>/", views.CommentDetailView.as_view(), name="comment_detail"),
    path(
        "users/profile/",
        views.ProfileView.as_view(),
        name="user_profile",
    ),
    path(
        "users/favorites/",
        views.FavoriteListCreateView.as_view(),
        name="favorite_list",
    ),
    path(
        "users/favorites/<int:movie_id>/",
        views.FavoriteByMovieView.as_view(),
        name="favorite_by_movie",
    ),
    path(
        "users/watchlist/",
        views.WatchlistListCreateView.as_view(),
        name="watchlist_list",
    ),
    path(
        "users/watchlist/<int:movie_id>/",
        views.WatchlistByMovieView.as_view(),
        name="watchlist_by_movie",
    ),
    path("votes/", views.VoteListView.as_view(), name="vote_list"),
    path("votes/<int:pk>/", views.VoteDetailView.as_view(), name="vote_detail"),
]
