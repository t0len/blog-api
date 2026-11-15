from __future__ import annotations

from datetime import date 
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import connection
from django.db.models import Count, Model, QuerySet
from django.test.utils import CaptureQueriesContext
from django.utils import timezone


from apps.blog.models import Post, User
from apps.blog.queries import QUERIES
from apps.blog.constants import PostStatus


PREVIEW_LIMIT = 5
SAMPLE_DAY_SPAN = 400
MUTATING_QUERIES = frozenset(range(40, 45))

SAMPLE_ARGUMENTS: dict[int, dict[str, Any]]= {
    4: {"slug": "post"},
    7: {"page": 1},
    8: {"word": "django"},
    9: {"domain": "example.com"},
    11: {"slugs": ["python", "django"]},
    12: {"year": 2026, "month": 1},
    13: {"days": SAMPLE_DAY_SPAN},
    14: {"start": date(2026, 1, 1), "end": date(2026, 12, 31)},
    15: {"email": "user@example.com"},
    16: {"tag_slug": "orm"},
    17: {"category_slug" : "django"},
    21: {"first_slug": "orm", "second_slug": "reset"},
    22: {"text": "django"},
    34: {"min_posts": 1},
    37: {"text": "a"},
    40: {"name": "Django ORM"},
    41: {"days": 30},
    42: {"category_slug": "python", "tag_slug": "orm"},
    43: {"source_slug": "testing", "target_slug": "django"},
}



class Command(BaseCommand):
    help = "Run the blog ORM queries"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--number", type=int, help="Run only this query number")
        parser.add_argument("--sql", action="store_true", help="Print sql for each query")

    def handle(self, *args: Any, **options: Any) -> None:
        number = options["number"]
        show_sql = options["sql"]
        if number is None:
            numbers = [query_number for query_number in sorted(QUERIES) if query_number not in MUTATING_QUERIES]
        else:
            if number not in QUERIES:
                raise CommandError(f"Query {number} does not exist")
            numbers = [number]
        self._fill_samples()
        for index, query_number in enumerate(numbers):
            if index:
                self.stdout.write("")
            self._run_query(query_number, show_sql)

    def _fill_samples(self) -> None:
        post = Post.objects.order_by("pk").only("slug", "title", "created_at").first()
        if post is not None:
            word = _sample_word(post.title)
            created_on = timezone.localtime(post.created_at).date()
            SAMPLE_ARGUMENTS[4] = {"slug": post.slug}
            SAMPLE_ARGUMENTS[8] = {"word": word}
            SAMPLE_ARGUMENTS[12] = {"year": created_on.year, "month": created_on.month}
            SAMPLE_ARGUMENTS[14] = {"start": created_on, "end": created_on}
            SAMPLE_ARGUMENTS[22] = {"text": word}
        email = (
            User.objects.filter(posts__status=PostStatus.PUBLISHED)
            .order_by("email")
            .values_list("email", flat=True)
            .first()
        )
        if email:
            SAMPLE_ARGUMENTS[15] = {"email": email}
        tagged = (
            Post.objects.annotate(tag_count = Count("tags"))
            .filter(tag_count__gte=2)
            .order_by("pk")
            .first()
        )
        if tagged is not None:
            first_slug, second_slug = tagged.tags.order_by("slug").values_list("slug", flat=True)[:2]
            SAMPLE_ARGUMENTS[21] = {"first_slug": first_slug, "second_slug": second_slug}
        user = User.objects.exclude(first_name="").order_by("pk").only("first_name", "last_name").first()
        if user is not None and user.last_name:
            SAMPLE_ARGUMENTS[37] = {"text": f"{user.first_name} {user.last_name[:3]}"}

    def _run_query(self, number: int, show_sql: bool) -> None:
        function = QUERIES[number]
        arguments = SAMPLE_ARGUMENTS.get(number, {})
        annotations_names: list[str] = []
        with CaptureQueriesContext(connection) as context:
            result = function(**arguments)
            if isinstance(result, QuerySet):
                annotations_names = list(result.query.annotations)
                result = list(result)
        query_count = len(context.captured_queries)
        query_word = "query" if query_count == 1 else "queries"
        self.stdout.write(f"#{number} {function.__name__} - {query_count} SQL {query_word}")
        if show_sql:
            for captured in context.captured_queries:
                self.stdout.write(captured["sql"])
        self._write_result(result, annotations_names)

    def _write_result(self, result: object, annotations_names: list[str]) -> None:
        if isinstance(result, list):
            total = len(result)
            noun = "row" if total == 1 else "rows"
            for row in result[:PREVIEW_LIMIT]:
                self.stdout.write(f"  {_format_row(row, annotations_names)}")
            self.stdout.write(f" ({total} {noun})")
            return
        self.stdout.write(f" {result}")

def _sample_word(title:str) -> str:
    for part in title.replace(".", " ").split():
        if len(part) >= 3:
            return part
    return title

def _format_row(row: object, annotation_names: list[str]) -> str:
    if isinstance(row, Model) and annotation_names:
        extra = {name: getattr(row, name) for name in annotation_names}
        return f"{row} {extra}"
    return str(row) 