from __future__ import annotations

from datetime import date, timedelta
from typing import Any


from django.db.models import(
    Avg,
    Case,
    CharField,
    Count,
    Exists,
    F,
    Max,
    Min,
    OuterRef,
    Prefetch,
    Q,
    QuerySet,
    Subquery,
    Value,
    When,
)
from django.db.models.functions import Coalesce, Concat, TruncMonth
from django.utils import timezone
from django.utils.text import slugify

from apps.blog.models import Category, Comment, Post, Tag, User
from apps.blog.constants import PostStatus

PAGE_SIZE = 10
NEWEST_POSTS_LIMIT = 5
TOP_AUTHORS_LIMIT = 5
PUBLISHED_FEED_LIMIT = 50
POSTS_WITH_TAGS_LIMIT = 20
EDITEDD_AFTER = timedelta(hours=1)
UNCATEGORIZED_NAME = "Uncategorized"
HOT_COMMENT_COUNT = 10
NORMAL_COMMENT_COUNT = 3
POPULARITY_HOT = "hot"
POPULARITY_NORMAL = "normal"
POPULARITY_QUIET = "quiet"
AVERAGE_DECIMAL_PLACES = 2

def categories_by_name() -> QuerySet[Category]:
    return Category.objects.order_by("name")

def published_posts() -> QuerySet[Post]:
    return Post.objects.filter(status=PostStatus.PUBLISHED).order_by("-created_at")

def newest_published_posts() -> QuerySet[Post]:
    return published_posts()[:NEWEST_POSTS_LIMIT]

def post_by_slug(slug: str) -> Post | None:
    return Post.objects.filter(slug=slug).first()

def active_users_count() -> int:
    return User.objects.filter(is_active=True, is_staff=False).count()

def has_drafts() -> bool:
    return Post.objects.filter(status=PostStatus.DRAFT).exists()

def published_posts_page(page: int) -> QuerySet[Post]:
    start = (page - 1) * PAGE_SIZE
    return published_posts()[start : start + PAGE_SIZE]

def posts_with_word_in_title(word: str) -> QuerySet[Post]:
    return Post.objects.filter(title__icontains=word)

def users_with_email_domain(domain: str) -> QuerySet[User]:
    return User.objects.filter(email__iendswith=f"@{domain}")

def posts_without_category() -> QuerySet[Post]:
    return Post.objects.filter(category__isnull=True)

def categories_by_slugs(slugs: list[str]) -> QuerySet[Category]:
    return Category.objects.filter(slug__in=slugs)

def posts_in_month(year: int, month: int) -> QuerySet[Post]:
    return Post.objects.filter(created_at__year=year, created_at__month=month)

def posts_last_days(days: int) -> QuerySet[Post]:
    threshold = timezone.now() - timedelta(days=days)
    return Post.objects.filter(created_at__gte=threshold)

def posts_between(start: date, end: date) -> QuerySet[Post]:
    return Post.objects.filter(created_at__date__gte=start, created_at__date__lte=end)

def author_published_posts(email: str) -> QuerySet[Post]:
    return Post.objects.filter(status=PostStatus.PUBLISHED, author__email__iexact=email)

def posts_with_tag(tag_slug: str) -> QuerySet[Post]:
    return Post.objects.filter(tags__slug=tag_slug)

def comments_in_category(category_slug: str) -> QuerySet[Comment]:
    return Comment.objects.filter(post__category__slug=category_slug)

def users_with_published_posts() -> QuerySet[User]:
    return User.objects.filter(posts__status=PostStatus.PUBLISHED).distinct()

def posts_without_tags() -> QuerySet[Post]:
    return Post.objects.filter(tags__isnull=True)

def users_without_comments() -> QuerySet[User]:
    return User.objects.filter(comments__isnull=True)

def posts_with_both_tags(first_slug: str, second_slug: str) -> QuerySet[Post]:
    return Post.objects.filter(tags__slug=first_slug).filter(tags__slug=second_slug).distinct()

def search_posts(text: str) -> QuerySet[Post]:
    return Post.objects.filter(Q(title__icontains=text) | Q(content__icontains=text))

def published_posts_missing_info() -> QuerySet[Post]:
    return (
        Post.objects.filter(status=PostStatus.PUBLISHED)
        .filter(Q(category__isnull=True) | Q(tags__isnull=True))
        .distinct()
    )

def edited_posts() -> QuerySet[Post]:
    return Post.objects.filter(updated_at__gt=F("created_at") + EDITEDD_AFTER)

def comments_by_post_author() -> QuerySet[Comment]:
    return Comment.objects.filter(author_id=F("post__author_id"))

def comments_before_post() -> QuerySet[Comment]:
    return Comment.objects.filter(created_at__lt=F("post__created_at"))

def published_authors_emails() -> list[str]:
    emails = (
        Post.objects.filter(status=PostStatus.PUBLISHED)
        .order_by("author__email")
        .values_list("author__email", flat=True)
        .distinct()
    )
    return list(emails)

def published_posts_overview() -> list[dict[str, Any]]:
    rows = Post.objects.filter(status=PostStatus.PUBLISHED).values(
        "title",
        author_email=F("author__email"),
        category_name=Coalesce(
            "category__name",
            Value(UNCATEGORIZED_NAME),
            output_field=CharField(),
        ),
    )
    return list(rows)

def posts_stats() -> dict[str, Any]:
    return Post.objects.aggregate(
        total=Count("id"),
        published=Count("id", filter=Q(status=PostStatus.PUBLISHED)),
        drafts=Count("id", filter=Q(status=PostStatus.DRAFT)),
        first_post_at=Min("created_at"),
        last_post_at=Max("created_at"),
    )

def average_comments_per_post() -> float:
    average = (
        Post.objects.filter(status=PostStatus.PUBLISHED)
        .annotate(comment_count=Count("comments"))
        .aggregate(average=Avg("comment_count", default=0.0))["average"]
    )
    if average is None:
        return 0.0
    return round(float(average), AVERAGE_DECIMAL_PLACES)

def categories_with_post_count() -> QuerySet[Category]:
    return Category.objects.annotate(post_count=Count("post")).order_by("-post_count", "name")

def categories_with_published_count() -> QuerySet[Category]:
    published = Q(post__status=PostStatus.PUBLISHED)
    return Category.objects.annotate(published_count=Count("post"), filter=published)

def top_authors() -> QuerySet[User]:
    published = Q(posts__status=PostStatus.PUBLISHED)
    return User.objects.annotate(published_count=Count("posts", filter=published)).order_by(
        "-published_count",
        "email",
    )[:TOP_AUTHORS_LIMIT]


def popular_tags(min_posts: int) -> QuerySet[Tag]:
    return Tag.objects.annotate(post_count=Count("post")).filter(post_count__gte=min_posts)

def posts_per_status() -> list[dict[str, Any]]:
    rows = (
        Post.objects.order_by()
        .values("status")
        .annotate(count=Count("id"))
        .order_by("status")
    )
    return list(rows)

def users_activity() -> QuerySet[User]:
    return User.objects.annotate(
        post_count=Count("posts", distinct=True),
        comment_count=Count("comments", distinct=True)
    )


def search_users_by_full_name(text: str) -> QuerySet[User]:
    full_name=Concat("first_name", Value(" "), "last_name", output_field=CharField())
    return User.objects.annotate(full_name=full_name).filter(full_name__icontains=text)

def published_posts_per_month() -> list[dict[str, Any]]:
    rows = (
        Post.objects.filter(status=PostStatus.PUBLISHED)
        .order_by()
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(count=Count("id"))
        .order_by("month")
    )
    return list(rows)

def posts_with_popularity() -> QuerySet[Post]:
    return Post.objects.annotate(comment_count=Count("comments")).annotate(
        popularity=Case(
            When(comment_count__gte=HOT_COMMENT_COUNT, then=Value(POPULARITY_HOT)),
            When(comment_count__gte=NORMAL_COMMENT_COUNT, then=Value(POPULARITY_NORMAL)),
            default=Value(POPULARITY_QUIET),
            output_field=CharField(),
        )
    )

def get_or_create_tag(name: str) -> tuple[Tag, bool]:
    return Tag.objects.get_or_create(slug=slugify(name), defaults={"name": name})

def publish_old_drafts(days: int) -> int:
    now = timezone.now()
    return Post.objects.filter(
        status=PostStatus.DRAFT,
        created_at__lt=now - timedelta(days=days),
    ).update(status=PostStatus.PUBLISHED, updated_at=now)

def tag_category_posts(category_slug: str, tag_slug: str) -> int:
    tag = Tag.objects.get(slug=tag_slug)
    post_ids = list(Post.objects.filter(category__slug=category_slug).values_list("pk", flat=True))
    if post_ids:
        tag.posts.add(*post_ids)
    return len(post_ids)

def merge_categories(source_slug: str, target_slug: str) -> int:
    source = Category.objects.get(slug=source_slug)
    target = Category.objects.get(slug=target_slug)
    moved = Post.objects.filter(category=source).update(category=target)
    source.delete()
    return moved

def delete_inactive_users_comments() -> int:
    deleted, _details = Comment.objects.filter(author__is_active=False).delete()
    return deleted

def published_feed() -> list[str]:
    posts = published_posts().select_related("author", "category")[:PUBLISHED_FEED_LIMIT]
    lines: list[str] = []
    for post in posts:
        category_name = post.category.name if post.category_id else UNCATEGORIZED_NAME
        lines.append(f"{post.title} | {post.author.email} | {category_name}")
    return lines

def newest_posts_with_tags() -> list[str]:
    posts = Post.objects.prefetch_related("tags").order_by("-created_at")[:POSTS_WITH_TAGS_LIMIT]
    lines: list[str] = []
    for post in posts:
        tag_names = ", ".join(tag.name for tag in post.tags.all())
        lines.append(f"{post.title}: {tag_names}")
    return lines

def categories_with_published_posts() -> dict[str, list[str]]:
    published = Post.objects.filter(status=PostStatus.PUBLISHED).order_by("-created_at")
    categories = Category.objects.prefetch_related(
        Prefetch("post_set", queryset=published, to_attr="published_posts")
    )
    return {
        category.name: [post.title for post in category.published_posts]
        for category in categories
    }

def posts_with_last_comment() -> QuerySet[Post]:
    newest_comment = Comment.objects.filter(post=OuterRef("pk")).order_by("-created_at", "-pk")
    return Post.objects.filter(status=PostStatus.PUBLISHED).annotate(
        last_comment=Subquery(newest_comment.values("body")[:1])
    )

def posts_with_staff_comments() -> QuerySet[Post]:
    staff_comments = Comment.objects.filter(post=OuterRef("pk"), author__is_staff=True)
    return Post.objects.filter(Exists(staff_comments))

def users_with_draft_as_latest_post() -> QuerySet[User]:
    latest_status = Post.objects.filter(author=OuterRef("pk")).order_by("-created_at", "-pk")
    return User.objects.annotate(
        latest_post_status=Subquery(latest_status.values("status")[:1])
    ).filter(latest_post_status = PostStatus.DRAFT)



QUERIES = {
    1: categories_by_name,
    2: published_posts,
    3: newest_published_posts,
    4: post_by_slug,
    5: active_users_count,
    6: has_drafts,
    7: published_posts_page,
    8: posts_with_word_in_title,
    9: users_with_email_domain,
    10: posts_without_category,
    11: categories_by_slugs,
    12: posts_in_month,
    13: posts_last_days,
    14: posts_between,
    15: author_published_posts,
    16: posts_with_tag,
    17: comments_in_category,
    18: users_with_published_posts,
    19: posts_without_tags,
    20: users_without_comments,
    21: posts_with_both_tags,
    22: search_posts,
    23: published_posts_missing_info,
    24: edited_posts,
    25: comments_by_post_author,
    26: comments_before_post,
    27: published_authors_emails,
    28: published_posts_overview,
    29: posts_stats,
    30: average_comments_per_post,
    31: categories_with_post_count,
    32: categories_with_published_count,
    33: top_authors,
    34: popular_tags,
    35: posts_per_status,
    36: users_activity,
    37: search_users_by_full_name,
    38: published_posts_per_month,
    39: posts_with_popularity,
    40: get_or_create_tag,
    41: publish_old_drafts,
    42: merge_categories,
    43: tag_category_posts,
    44: delete_inactive_users_comments,
    45: published_feed,
    46: newest_posts_with_tags,
    47: categories_with_published_posts,
    48: posts_with_last_comment,
    49: posts_with_staff_comments,
    50: users_with_draft_as_latest_post
}