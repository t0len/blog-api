from __future__ import annotations

import random
import time
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.utils.text import slugify
from django.utils import timezone
from faker import Faker
from datetime import datetime, timedelta

from apps.auths.models import User
from apps.blog.models import Category, Post, Comment, Tag
from apps.blog.constants import PostStatus


DEFAULT_USERS = 20
DEFAULT_POSTS = 100
DEFAULT_COMMENTS = 500

SEED_PASSWORD = "password123"

PUBLISHED_POST_RATIO = 0.7
UNCATEGORIZED_POST_RATIO = 0.1
INACTIVE_USER_RATIO = 0.2
STAFF_USER_COUNT = 3

MIN_TAGS_PER_POST = 0
MAX_TAGS_PER_POST = 5
MIN_COMMENT_SENTENCES = 1
MAX_COMMENT_SENTENCES = 3
POST_PARAGRAPH_COUNT = 4


POST_DATE_SPAN_DAYS = 365
EDITED_POST_RATIO = 0.3
MIN_EDIT_DELAY_DAYS = 1
MAX_EDIT_DELAY_DAYS = 30
SECONDS_PER_DAY = 24 * 60 * 60

SUMMARY_LABEL_WIDTH = 11
SUMMARY_COUNT_WIDTH = 4

CATEGORY_NAMES = (
    "Python",
    "Django",
    "Devops",
    "Databases",
    "Frontend",
    "Testing",
    "Architecture",
    "Career"
)

TAG_NAMES = (
    "ORM",
    "REST",
    "Docker",
    "PostgreSQL",
    "Redis",
    "Celery",
    "Pytest",
    "Git",
    "Linux",
    "Nginx",
    "AWS",
    "CI",
    "Async",
    "Security",
    "Caching",
    "Migrations",
    "Templates",
    "JavaScript",
    "HTMX",
    "Performance",
)

fake = Faker()

def scaled_count(total: int, ratio: float) -> int:
    return round(total * ratio)

def unique_slug(base: str, used: set[str]) -> str:
    candidate = base
    suffix = 2
    while candidate in used:
        candidate = f"{base}-{suffix}"
        suffix += 1
    used.add(candidate)
    return candidate


def assign_post_dates(posts: list[Post], now: datetime) -> None:
    span_seconds = POST_DATE_SPAN_DAYS * SECONDS_PER_DAY
    for post in posts:
        created_at = now - timedelta(seconds=random.randint(0, span_seconds))
        if random.random() < EDITED_POST_RATIO:
            delay_days = random.randint(MIN_EDIT_DELAY_DAYS, MAX_EDIT_DELAY_DAYS)
            updated_at = created_at + timedelta(days=delay_days)
            if updated_at > now:
                updated_at = now
        else:
            updated_at = created_at
        post.created_at = created_at
        post.updated_at = updated_at

def assign_comment_dates(comments: list[Comment], now: datetime) -> None:
    for comment in comments:
        start = comment.post.created_at
        span_seconds = int((now - start).total_seconds())
        if span_seconds < 0:
            span_seconds = 0
        comment.created_at = start + timedelta(seconds=random.randint(0, span_seconds))

def unique_email(first_name: str, last_name: str, used: set[str]) -> str:
    local = slugify(f"{first_name}.{last_name}") or "user"
    email = f"{local}@example.com"
    suffix = 2
    while email in used:
        email = f"{local}{suffix}@example.com"
        suffix += 1
    used.add(email)
    return email


class Command(BaseCommand):
    help = "Fill the database with fake data"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--users",
            type=int,
            default=DEFAULT_USERS,
            help=f"Number of users to create",
        )
        parser.add_argument(
            "--posts",
            type=int,
            default=DEFAULT_POSTS,
            help=f"Number of posts to create",
        )
        parser.add_argument(
            "--comments",
            type=int,
            default=DEFAULT_COMMENTS,
            help=f"Number of comments to create",
        )
        parser.add_argument("--clear", action="store_true", help="Delete existing data before seeding")

    def handle(self, *args: Any, **options: Any) -> None:
        started = time.perf_counter()
        users_count: int = options["users"]
        posts_count: int = options["posts"]
        comments_count: int = options["comments"]
        clear: bool = options["clear"]

        self._validate_counts(users_count, posts_count, comments_count)
        with transaction.atomic():
            if clear:
                self._clear()
            self._validate_relations(users_count, posts_count, comments_count)
            users_created = self._create_users(users_count)
            categories_created = self._create_named(Category, CATEGORY_NAMES)
            tags_created = self._create_named(Tag, TAG_NAMES)
            posts = self._create_posts(posts_count)
            posts_created = len(posts)
            comments_created = self._create_comments(comments_count, posts)

        rows = (
            ("Users", users_created),
            ("Categories", categories_created),
            ("Tags", tags_created),
            ("Posts", posts_created),
            ("Comments", comments_created),
        )

        for label, count in rows:
            self.stdout.write(f"{label:<{SUMMARY_LABEL_WIDTH}}{count:>{SUMMARY_COUNT_WIDTH}} created")

        elapsed = time.perf_counter() - started
        self.stdout.write(self.style.SUCCESS(f"Seeding completed in {elapsed:.2f} seconds"))

    def _validate_counts(self, users_count: int, posts_count: int, comments_count: int) -> None:
        counts = {
            "users": users_count,
            "posts": posts_count,
            "comments": comments_count,}
        for name, count in counts.items():
            if count < 0:
                raise CommandError(f"Invalid {name} count: {count}. Must be non-negative.")

    def _validate_relations(self, users_count: int, posts_count: int, comments_count: int) -> None:
        if posts_count > 0 and users_count == 0:
            raise CommandError("Cannot create posts without users. Please specify a positive number of users.")
        published_exists = Post.objects.filter(status=PostStatus.PUBLISHED).exists()
        will_publish = scaled_count(posts_count, PUBLISHED_POST_RATIO)
        if comments_count > 0 and not published_exists and not will_publish:
            raise CommandError("Cannot create comments without published posts. Please specify a positive number of posts to be published.")

    def _clear(self) -> None:
        Comment.objects.all().delete()
        Post.objects.all().delete()
        Tag.objects.all().delete()
        Category.objects.all().delete()
        User.objects.exclude(is_superuser=True).delete()

    def _create_users(self, count: int) -> int:
        if count == 0:
            return 0
        used_emails = {email.lower() for email in User.objects.values_list("email", flat=True)}
        password = make_password(SEED_PASSWORD)
        staff_count = min(STAFF_USER_COUNT, count)
        inactive_count = scaled_count(count, INACTIVE_USER_RATIO)
        users: list[User] = []
        for index in range(count):
            first_name = fake.first_name()
            last_name = fake.last_name()
            email = unique_email(first_name, last_name, used_emails)
            is_staff = index < staff_count
            is_active = True if is_staff or index >= staff_count + inactive_count else False
            user = User(
                first_name=first_name,
                last_name=last_name,
                email=email,
                password=password,
                is_staff=is_staff,
                is_active=is_active,
                is_superuser=False,
            )
            users.append(user)
        User.objects.bulk_create(users)
        return len(users)

    def _create_named(self, model: type[Category | type[Tag]], names: tuple[str, ...]) -> int:
        used_slugs = set(model.objects.values_list("slug", flat=True))
        objects = []
        for name in names:
            slug = slugify(name)
            if slug in used_slugs:
                continue
            used_slugs.add(slug)
            objects.append(model(name=name, slug=slug))
        model.objects.bulk_create(objects)
        return len(objects)

    def _create_posts(self, count: int) -> list[Post]:
        if count == 0:
            return []
        authors = list(User.objects.all())
        if not authors:
            raise CommandError("No users available to assign as authors for posts.")
        categories = list(Category.objects.all())
        tags = list(Tag.objects.all())
        used_slugs = {slug for slug in Post.objects.values_list("slug", flat=True)}
        published_count = scaled_count(count, PUBLISHED_POST_RATIO)
        uncategorized_count = scaled_count(count, UNCATEGORIZED_POST_RATIO)
        posts: list[Post] = []
        tag_plans: list[list[Tag]] = []
        for index in range(count):
            title = fake.sentence().rstrip(".")
            slug = unique_slug(slugify(title) or "post", used_slugs)
            status = PostStatus.PUBLISHED if index < published_count else PostStatus.DRAFT
            category = None
            if categories and index >= uncategorized_count:
                category = random.choice(categories)
            posts.append(
                Post(
                    title=title,
                    slug=slug,
                    content="\n\n".join(fake.paragraph() for _ in range(POST_PARAGRAPH_COUNT)),
                    author=random.choice(authors),
                    category=category,
                    status = status,
                )
            )
            tag_count = random.randint(MIN_TAGS_PER_POST, min(MAX_TAGS_PER_POST, len(tags)))
            tag_plans.append(random.sample(tags, tag_count) if tag_count else [])
        created = Post.objects.bulk_create(posts)
        now = timezone.now()
        assign_post_dates(created, now)
        Post.objects.bulk_update(created, ["created_at", "updated_at"])
        for post, chosen_tags in zip(created, tag_plans, strict=True):
            if chosen_tags:
                post.tags.set(chosen_tags)
        return created

    def _create_comments(self, count: int, new_posts: list[Post]) -> int:
        if count == 0:
            return 0
        new_published = [post for post in new_posts if post.status == PostStatus.PUBLISHED]
        published = Post.objects.filter(status=PostStatus.PUBLISHED)
        new_ids = [post.pk for post in new_published]
        if new_ids:
            published = published.exclude(pk__in=new_ids)
        published_posts = new_published + list(published)
        if not published_posts:
            raise CommandError("Cannot create comments because there are no published posts")
        authors = list(User.objects.all())
        if not authors:
            raise CommandError("Cannot create comments because there are no users")
        comments = [
            Comment(
                post=random.choice(published_posts),
                author=random.choice(authors),
                body=" ".join(
                    fake.sentence() for _ in range(random.randint(MIN_COMMENT_SENTENCES, MAX_COMMENT_SENTENCES))
                ),
            )
            for _ in range(count)
        ]
        created = Comment.objects.bulk_create(comments)
        now = timezone.now()
        assign_comment_dates(created, now)
        Comment.objects.bulk_update(created, ["created_at"])
        return len(created)