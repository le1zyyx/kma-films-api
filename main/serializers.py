from urllib.parse import urlparse

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Comment, Favorite, Movie, Vote, Watchlist

YOUTUBE_HOSTS = ("youtube.com", "youtu.be", "youtube-nocookie.com")


def is_youtube_url(value):
    host = (urlparse(value).hostname or "").lower()
    return any(host == domain or host.endswith(f".{domain}") for domain in YOUTUBE_HOSTS)


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )
    password_check = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=30)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=30)

    class Meta:
        model = User
        fields = (
            "username",
            "email",
            "password",
            "password_check",
            "first_name",
            "last_name",
        )
        extra_kwargs = {"email": {"required": True}}

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_check"]:
            raise serializers.ValidationError(
                {"password_check": "Passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_check")
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    favorites_count = serializers.SerializerMethodField()
    watchlist_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "date_joined",
            "favorites_count",
            "watchlist_count",
            "comments_count",
        )
        read_only_fields = ("id", "date_joined")

    def validate_email(self, value):
        value = value.strip().lower()
        duplicates = User.objects.filter(email__iexact=value)
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def get_favorites_count(self, obj):
        return obj.favorites.count()

    def get_watchlist_count(self, obj):
        return obj.watchlist_entries.count()

    def get_comments_count(self, obj):
        return obj.comments.count()


class MovieSerializer(serializers.ModelSerializer):
    creator = serializers.PrimaryKeyRelatedField(read_only=True)
    creator_username = serializers.CharField(source="creator.username", read_only=True)
    likes_count = serializers.SerializerMethodField()
    dislikes_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    user_vote = serializers.SerializerMethodField()

    class Meta:
        model = Movie
        fields = (
            "id",
            "title",
            "description",
            "director",
            "year",
            "rating",
            "country",
            "genre",
            "actors",
            "poster_url",
            "trailer_url",
            "creator",
            "creator_username",
            "likes_count",
            "dislikes_count",
            "comments_count",
            "user_vote",
            "created_at",
        )
        read_only_fields = ("id", "creator", "created_at")

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Title cannot be blank.")
        return value

    def validate_rating(self, value):
        if not 0 <= value <= 10:
            raise serializers.ValidationError("Rating must be between 0 and 10.")
        return value

    def validate_trailer_url(self, value):
        if value and not is_youtube_url(value):
            raise serializers.ValidationError("Trailer URL must point to YouTube.")
        return value

    def get_likes_count(self, obj):
        if hasattr(obj, "likes_count"):
            return obj.likes_count
        return obj.votes.filter(value=Vote.LIKE).count()

    def get_dislikes_count(self, obj):
        if hasattr(obj, "dislikes_count"):
            return obj.dislikes_count
        return obj.votes.filter(value=Vote.DISLIKE).count()

    def get_comments_count(self, obj):
        if hasattr(obj, "comments_count"):
            return obj.comments_count
        return obj.comments.count()

    def get_user_vote(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return 0
        vote = obj.votes.filter(user=request.user).only("value").first()
        return vote.value if vote else 0


class VoteSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    movie_title = serializers.CharField(source="movie.title", read_only=True)

    class Meta:
        model = Vote
        fields = ("id", "user", "movie", "movie_title", "value", "created_at")
        read_only_fields = ("id", "created_at")
        validators = []


class FavoriteSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    movie = MovieSerializer(read_only=True)
    movie_id = serializers.PrimaryKeyRelatedField(
        source="movie", queryset=Movie.objects.all(), write_only=True
    )

    class Meta:
        model = Favorite
        fields = ("id", "user", "movie", "movie_id", "added_at")
        read_only_fields = ("id", "added_at")
        validators = []


class WatchlistSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    movie = MovieSerializer(read_only=True)
    movie_id = serializers.PrimaryKeyRelatedField(
        source="movie", queryset=Movie.objects.all(), write_only=True
    )

    class Meta:
        model = Watchlist
        fields = ("id", "user", "movie", "movie_id", "added_at")
        read_only_fields = ("id", "added_at")
        validators = []


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.PrimaryKeyRelatedField(read_only=True)
    author_username = serializers.CharField(source="author.username", read_only=True)
    body = serializers.CharField(min_length=2, max_length=2000)

    class Meta:
        model = Comment
        fields = (
            "id",
            "movie",
            "author",
            "author_username",
            "body",
            "created_at",
        )
        read_only_fields = ("id", "movie", "author", "created_at")
