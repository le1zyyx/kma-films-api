import logging

import requests
from django.conf import settings
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Comment, Favorite, Movie, Vote, Watchlist
from .permissions import (
    IsAuthenticatedOrReadOnly,
    IsAuthorOrStaffOrReadOnly,
    IsOwnerOrStaffOrReadOnly,
)
from .serializers import (
    CommentSerializer,
    FavoriteSerializer,
    MovieSerializer,
    UserRegistrationSerializer,
    UserSerializer,
    VoteSerializer,
    WatchlistSerializer,
)

logger = logging.getLogger(__name__)

ALLOWED_ORDERINGS = {
    "rating",
    "-rating",
    "year",
    "-year",
    "created_at",
    "-created_at",
    "title",
    "-title",
}


def movie_queryset():
    return Movie.objects.select_related("creator").annotate(
        likes_count=Count("votes", filter=Q(votes__value=Vote.LIKE), distinct=True),
        dislikes_count=Count(
            "votes", filter=Q(votes__value=Vote.DISLIKE), distinct=True
        ),
        comments_count=Count("comments", distinct=True),
    )


def apply_movie_filters(request):
    movies = movie_queryset()

    search = request.query_params.get("search", "").strip()
    if search:
        movies = movies.filter(
            Q(title__icontains=search)
            | Q(description__icontains=search)
            | Q(director__icontains=search)
            | Q(actors__icontains=search)
        )

    genre = request.query_params.get("genre", "").strip()
    if genre:
        movies = movies.filter(genre__icontains=genre)

    year = request.query_params.get("year", "").strip()
    if year:
        try:
            year_value = int(year)
        except ValueError:
            return None, "Invalid year parameter."
        movies = movies.filter(year=year_value)

    ordering = request.query_params.get("ordering", "-created_at").strip()
    if ordering not in ALLOWED_ORDERINGS:
        return None, f"Invalid ordering. Use one of: {', '.join(sorted(ALLOWED_ORDERINGS))}."

    return movies.order_by(ordering), None


@ensure_csrf_cookie
def get_csrf_token(request):
    return JsonResponse({"detail": "CSRF cookie set."})


def home(request):
    return JsonResponse(
        {
            "name": "KMA Films API",
            "version": "1.0.0",
            "movies": "/api/movies/",
            "docs": "https://github.com/le1zyyx/kma-films-api",
        }
    )


class MovieListView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        movies, error = apply_movie_filters(request)
        if error:
            return Response({"detail": error}, status=status.HTTP_400_BAD_REQUEST)
        serializer = MovieSerializer(movies, many=True, context={"request": request})
        return Response(serializer.data)

    def post(self, request):
        serializer = MovieSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            serializer.save(creator=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MovieDetailView(APIView):
    permission_classes = [IsOwnerOrStaffOrReadOnly]

    def get_object(self, pk):
        return get_object_or_404(Movie, pk=pk)

    def get(self, request, pk):
        movie = self.get_object(pk)
        serializer = MovieSerializer(movie, context={"request": request})
        return Response(serializer.data)

    def put(self, request, pk):
        return self._update(request, pk, partial=False)

    def patch(self, request, pk):
        return self._update(request, pk, partial=True)

    def _update(self, request, pk, partial):
        movie = self.get_object(pk)
        self.check_object_permissions(request, movie)
        serializer = MovieSerializer(
            movie,
            data=request.data,
            partial=partial,
            context={"request": request},
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        movie = self.get_object(pk)
        self.check_object_permissions(request, movie)
        movie.delete()
        return Response({"message": "Movie deleted."}, status=status.HTTP_204_NO_CONTENT)


class MovieVoteView(APIView):
    permission_classes = [IsAuthenticated]

    def _set_vote(self, request, pk, value):
        movie = get_object_or_404(Movie, pk=pk)
        Vote.objects.update_or_create(
            user=request.user, movie=movie, defaults={"value": value}
        )
        return Response(
            {
                "detail": "Vote recorded.",
                "movie": movie.pk,
                "user_vote": value,
                "likes_count": movie.votes.filter(value=Vote.LIKE).count(),
                "dislikes_count": movie.votes.filter(value=Vote.DISLIKE).count(),
            }
        )

    def post(self, request, pk):
        return self._set_vote(request, pk, Vote.LIKE)

    def delete(self, request, pk):
        movie = get_object_or_404(Movie, pk=pk)
        Vote.objects.filter(user=request.user, movie=movie).delete()
        return Response({"detail": "Vote removed."})


class MovieDislikeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        movie = get_object_or_404(Movie, pk=pk)
        Vote.objects.update_or_create(
            user=request.user, movie=movie, defaults={"value": Vote.DISLIKE}
        )
        return Response(
            {
                "detail": "Vote recorded.",
                "movie": movie.pk,
                "user_vote": Vote.DISLIKE,
                "likes_count": movie.votes.filter(value=Vote.LIKE).count(),
                "dislikes_count": movie.votes.filter(value=Vote.DISLIKE).count(),
            }
        )


class VoteListView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        votes = Vote.objects.select_related("movie", "user").all()
        serializer = VoteSerializer(votes, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = VoteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        movie = serializer.validated_data["movie"]
        if Vote.objects.filter(user=request.user, movie=movie).exists():
            return Response(
                {"detail": "You already voted for this movie."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class VoteDetailView(APIView):
    permission_classes = [IsOwnerOrStaffOrReadOnly]

    def get_object(self, pk):
        return get_object_or_404(Vote, pk=pk)

    def get(self, request, pk):
        serializer = VoteSerializer(self.get_object(pk))
        return Response(serializer.data)

    def put(self, request, pk):
        return self._update(request, pk, partial=False)

    def patch(self, request, pk):
        return self._update(request, pk, partial=True)

    def _update(self, request, pk, partial):
        vote = self.get_object(pk)
        self.check_object_permissions(request, vote)
        serializer = VoteSerializer(vote, data=request.data, partial=partial)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        vote = self.get_object(pk)
        self.check_object_permissions(request, vote)
        vote.delete()
        return Response({"message": "Vote deleted."}, status=status.HTTP_204_NO_CONTENT)


class FavoriteListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        favorites = Favorite.objects.filter(user=request.user).select_related(
            "movie", "movie__creator"
        )
        serializer = FavoriteSerializer(
            favorites, many=True, context={"request": request}
        )
        return Response(serializer.data)

    def post(self, request):
        serializer = FavoriteSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        movie = serializer.validated_data["movie"]
        if Favorite.objects.filter(user=request.user, movie=movie).exists():
            return Response(
                {"detail": "Movie is already in your favorites."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        favorite = serializer.save(user=request.user)
        return Response(
            FavoriteSerializer(favorite, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class FavoriteByMovieView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, movie_id):
        favorite = get_object_or_404(Favorite, user=request.user, movie_id=movie_id)
        favorite.delete()
        return Response(
            {"message": "Movie removed from favorites."},
            status=status.HTTP_204_NO_CONTENT,
        )


class FavoriteDetailView(APIView):
    permission_classes = [IsOwnerOrStaffOrReadOnly]

    def get_object(self, pk):
        return get_object_or_404(Favorite, pk=pk)

    def get(self, request, pk):
        serializer = FavoriteSerializer(self.get_object(pk))
        return Response(serializer.data)

    def delete(self, request, pk):
        favorite = self.get_object(pk)
        self.check_object_permissions(request, favorite)
        favorite.delete()
        return Response(
            {"message": "Favorite deleted."}, status=status.HTTP_204_NO_CONTENT
        )


class WatchlistListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        entries = Watchlist.objects.filter(user=request.user).select_related(
            "movie", "movie__creator"
        )
        serializer = WatchlistSerializer(
            entries, many=True, context={"request": request}
        )
        return Response(serializer.data)

    def post(self, request):
        serializer = WatchlistSerializer(
            data=request.data, context={"request": request}
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        movie = serializer.validated_data["movie"]
        if Watchlist.objects.filter(user=request.user, movie=movie).exists():
            return Response(
                {"detail": "Movie is already in your watchlist."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        entry = serializer.save(user=request.user)
        return Response(
            WatchlistSerializer(entry, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class WatchlistByMovieView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, movie_id):
        entry = get_object_or_404(Watchlist, user=request.user, movie_id=movie_id)
        entry.delete()
        return Response(
            {"message": "Movie removed from watchlist."},
            status=status.HTTP_204_NO_CONTENT,
        )


class MovieCommentListCreateView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated()]
        return [AllowAny()]

    def get(self, request, pk):
        movie = get_object_or_404(Movie, pk=pk)
        comments = movie.comments.select_related("author")
        serializer = CommentSerializer(
            comments, many=True, context={"request": request}
        )
        return Response(serializer.data)

    def post(self, request, pk):
        movie = get_object_or_404(Movie, pk=pk)
        serializer = CommentSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            comment = serializer.save(movie=movie, author=request.user)
            return Response(
                CommentSerializer(comment, context={"request": request}).data,
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CommentDetailView(APIView):
    permission_classes = [IsAuthorOrStaffOrReadOnly]

    def get_object(self, pk):
        return get_object_or_404(Comment, pk=pk)

    def get(self, request, pk):
        serializer = CommentSerializer(self.get_object(pk))
        return Response(serializer.data)

    def patch(self, request, pk):
        comment = self.get_object(pk)
        self.check_object_permissions(request, comment)
        serializer = CommentSerializer(comment, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        comment = self.get_object(pk)
        self.check_object_permissions(request, comment)
        comment.delete()
        return Response(
            {"message": "Comment deleted."}, status=status.HTTP_204_NO_CONTENT
        )


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def put(self, request):
        return self._update(request, partial=False)

    def patch(self, request):
        return self._update(request, partial=True)

    def _update(self, request, partial):
        serializer = UserSerializer(
            request.user, data=request.data, partial=partial
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([AllowAny])
def register_user(request):
    serializer = UserRegistrationSerializer(data=request.data)
    if not serializer.is_valid():
        logger.warning("Registration rejected for %s", request.data.get("username"))
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    user = serializer.save()
    logger.info("New user registered: %s", user.username)
    refresh = RefreshToken.for_user(user)
    return Response(
        {
            "message": "User registered successfully.",
            "user": UserSerializer(user).data,
            "tokens": {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_user(request):
    token = request.data.get("refresh")
    if not token:
        return Response(
            {"detail": "A refresh token is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        RefreshToken(token).blacklist()
    except TokenError:
        return Response(
            {"detail": "Invalid or expired refresh token."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response({"detail": "Logged out."})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_profile(request):
    return Response(UserSerializer(request.user).data)


@api_view(["GET"])
@permission_classes([AllowAny])
def movie_lookup(request):
    title = request.query_params.get("title", "").strip()
    if not title:
        return Response(
            {"detail": "The title query parameter is required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    api_key = getattr(settings, "OMDB_API_KEY", "").strip()
    if not api_key:
        return Response(
            {
                "detail": "OMDb lookup is not configured. Set OMDB_API_KEY to enable it."
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    try:
        response = requests.get(
            "https://www.omdbapi.com/",
            params={"apikey": api_key, "t": title, "plot": "short"},
            timeout=8,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError):
        logger.warning("OMDb lookup failed for %r", title)
        return Response(
            {"detail": "OMDb is temporarily unavailable."},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    if payload.get("Response") != "True":
        return Response(
            {"detail": payload.get("Error", "Movie not found.")},
            status=status.HTTP_404_NOT_FOUND,
        )

    def clean(value):
        if not value or value == "N/A":
            return ""
        return str(value).strip()

    def parse_year(value):
        digits = "".join(char for char in str(value or "") if char.isdigit())
        return int(digits[:4]) if len(digits) >= 4 else None

    try:
        rating = float(payload.get("imdbRating") or 0)
    except (TypeError, ValueError):
        rating = 0

    return Response(
        {
            "title": clean(payload.get("Title")),
            "year": parse_year(payload.get("Year")),
            "director": clean(payload.get("Director")),
            "actors": clean(payload.get("Actors")),
            "genre": clean(payload.get("Genre")),
            "country": clean(payload.get("Country")),
            "rating": rating,
            "description": clean(payload.get("Plot")),
            "poster_url": clean(payload.get("Poster")),
        }
    )
