from django.core.management.base import BaseCommand

from main.models import Movie


MOVIES = [
    {
        "title": "Inception",
        "description": (
            "A skilled thief who enters dreams to steal secrets is offered a "
            "chance to erase his past if he can plant an idea in a target mind."
        ),
        "director": "Christopher Nolan",
        "year": 2010,
        "rating": 8.8,
        "country": "USA, UK",
        "genre": "Sci-Fi, Thriller, Action",
        "actors": "Leonardo DiCaprio, Joseph Gordon-Levitt, Elliot Page, Tom Hardy",
        "poster_url": "https://picsum.photos/seed/inception/500/750",
        "trailer_url": "https://www.youtube.com/watch?v=YoHD9XEInc0",
    },
    {
        "title": "Interstellar",
        "description": (
            "A former pilot leads a mission through a wormhole to find a new "
            "home for humanity while time runs out on Earth."
        ),
        "director": "Christopher Nolan",
        "year": 2014,
        "rating": 8.7,
        "country": "USA, UK, Canada",
        "genre": "Sci-Fi, Adventure, Drama",
        "actors": "Matthew McConaughey, Anne Hathaway, Jessica Chastain, Michael Caine",
        "poster_url": "https://picsum.photos/seed/interstellar/500/750",
        "trailer_url": "https://www.youtube.com/watch?v=zSWdZVtXT7E",
    },
    {
        "title": "The Matrix",
        "description": (
            "A hacker discovers that reality is a simulation and joins a "
            "resistance fighting the machines that built it."
        ),
        "director": "Lana Wachowski, Lilly Wachowski",
        "year": 1999,
        "rating": 8.7,
        "country": "USA, Australia",
        "genre": "Sci-Fi, Action",
        "actors": "Keanu Reeves, Laurence Fishburne, Carrie-Anne Moss, Hugo Weaving",
        "poster_url": "https://picsum.photos/seed/thematrix/500/750",
        "trailer_url": "https://www.youtube.com/watch?v=vKQi3bBA1y8",
    },
    {
        "title": "Blade Runner 2049",
        "description": (
            "A young blade runner uncovers a secret that leads him to a former "
            "officer who vanished three decades earlier."
        ),
        "director": "Denis Villeneuve",
        "year": 2017,
        "rating": 8.0,
        "country": "USA, UK, Canada",
        "genre": "Sci-Fi, Thriller, Drama",
        "actors": "Ryan Gosling, Harrison Ford, Ana de Armas, Sylvia Hoeks",
        "poster_url": "https://picsum.photos/seed/bladerunner2049/500/750",
        "trailer_url": "https://www.youtube.com/watch?v=gCcx85zbxz4",
    },
    {
        "title": "Arrival",
        "description": (
            "A linguist is recruited to communicate with visitors from another "
            "world and discovers how language shapes time itself."
        ),
        "director": "Denis Villeneuve",
        "year": 2016,
        "rating": 7.9,
        "country": "USA, Canada",
        "genre": "Sci-Fi, Drama, Mystery",
        "actors": "Amy Adams, Jeremy Renner, Forest Whitaker, Michael Stuhlbarg",
        "poster_url": "https://picsum.photos/seed/arrival/500/750",
        "trailer_url": "https://www.youtube.com/watch?v=tFMo3UJ4B4g",
    },
    {
        "title": "Se7en",
        "description": (
            "Two detectives hunt a serial killer who builds his crimes around "
            "the seven deadly sins."
        ),
        "director": "David Fincher",
        "year": 1995,
        "rating": 8.6,
        "country": "USA",
        "genre": "Thriller, Crime, Mystery",
        "actors": "Morgan Freeman, Brad Pitt, Kevin Spacey, Gwyneth Paltrow",
        "poster_url": "https://picsum.photos/seed/se7en/500/750",
        "trailer_url": "https://www.youtube.com/watch?v=znmZoVkCjpI",
    },
    {
        "title": "Mad Max: Fury Road",
        "description": (
            "A drifter and a rebel warrior race across a desert wasteland to "
            "escape a tyrant and his army."
        ),
        "director": "George Miller",
        "year": 2015,
        "rating": 8.1,
        "country": "Australia, USA",
        "genre": "Action, Adventure, Sci-Fi",
        "actors": "Tom Hardy, Charlize Theron, Nicholas Hoult, Hugh Keays-Byrne",
        "poster_url": "https://picsum.photos/seed/madmaxfuryroad/500/750",
        "trailer_url": "https://www.youtube.com/watch?v=hEJnMQG9ev8",
    },
    {
        "title": "The Dark Knight",
        "description": (
            "Batman faces a criminal mastermind who pushes Gotham and its "
            "protector toward chaos."
        ),
        "director": "Christopher Nolan",
        "year": 2008,
        "rating": 9.0,
        "country": "USA, UK",
        "genre": "Action, Crime, Drama",
        "actors": "Christian Bale, Heath Ledger, Aaron Eckhart, Gary Oldman",
        "poster_url": "https://picsum.photos/seed/thedarkknight/500/750",
        "trailer_url": "https://www.youtube.com/watch?v=EXeTwQWrcwY",
    },
]


class Command(BaseCommand):
    help = "Populate the catalog with a curated set of science fiction, thriller and action movies."

    def handle(self, *args, **options):
        from django.contrib.auth.models import User

        creator, created = User.objects.get_or_create(
            username="kma_curator",
            defaults={"email": "curator@kmafilms.local"},
        )
        if created:
            creator.set_unusable_password()
            creator.save(update_fields=["password"])

        created_count = 0
        updated_count = 0
        for payload in MOVIES:
            _, was_created = Movie.objects.update_or_create(
                title=payload["title"],
                year=payload["year"],
                defaults={**payload, "creator": creator},
            )
            if was_created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(MOVIES)} movies "
                f"({created_count} created, {updated_count} updated)."
            )
        )
