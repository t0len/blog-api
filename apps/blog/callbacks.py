import json
from typing import Any

from django.http import HttpRequest

from django.urls import reverse 

PUBLISHED_STATUS = 'published'
DRAFT_STATUS = 'draft'


TOP_AUTHORS_LIMIT = 5
PRODUCTION_ENV_ID = "production"


def environment_callback(request: HttpRequest) -> list[str]:
    from django.conf import settings

    if settings.ENV_ID == PRODUCTION_ENV_ID:
        return ["Production", "danger"]
    return ["Local", "warning"]

def draft_badge(request: HttpRequest) -> int:
    from apps.blog.constants import PostStatus
    from apps.blog.models import Post

    return Post.objects.filter(status=PostStatus.DRAFT).count()

def superuser_required(request: HttpRequest) -> bool:
    return bool(request.user.is_superuser)

def posts_all_link(request: HttpRequest) -> str:
    return reverse("admin:blog_post_changelist")

def posts_published_link(request: HttpRequest) -> str:
    return f"{reverse('admin:blog_post_changelist')}?status__exact=published"

def posts_drafts_link(request: HttpRequest) -> str:
    return f"{reverse('admin:blog_post_changelist')}?status__exact=draft"

def posts_all_active(request: HttpRequest) -> bool:
    from apps.blog.models import Post
    return request.GET.get("status__exact") not in {PUBLISHED_STATUS, DRAFT_STATUS}

def posts_published_active(request: HttpRequest) -> bool:
    return request.GET.get("status__exact") == PUBLISHED_STATUS

def posts_drafts_active(request: HttpRequest) -> bool:
    return request.GET.get("status__exact") == DRAFT_STATUS

def dashboard_callback(request: HttpRequest, context: dict[str, Any]) -> dict[str, Any]:
    from django.db.models import Count
    from apps.auths.models import User
    from apps.blog.models import Post, Comment, Category
    from apps.blog.constants import PostStatus

    users_total = User.objects.count()
    published = Post.objects.filter(status=PostStatus.PUBLISHED).count()
    drafts = Post.objects.filter(status=PostStatus.DRAFT).count()
    comments_total = Comment.objects.count()
    posts_total = published + drafts
    published_share = round(published * 100 / posts_total, 1) if posts_total else 0
    draft_share = round(100 - published_share, 1) if posts_total else 0

    categories = Category.objects.annotate(posts_count=Count("post")).order_by("name")

    posts_chart = json.dumps(
        {
            "labels" : [category.name for category in categories],
            "datasets" : [
                {
                    "label": "Posts",
                    "data": [category.posts_count for category in categories],
                    "backgroundColor": "var(--color-primary-600)",
                    "displayYAxis": True,
                }
            ]
        }
    )
    top_authors = User.objects.annotate(posts_count=Count("posts")).order_by("-posts_count", "email")[:TOP_AUTHORS_LIMIT]
    authors_table = {
        "headers": ["Author", "Email", "Posts"],
        "rows": [
            {
                f"{author.first_name} {author.last_name}".strip() or author.email,
                author.email,
                author.posts_count,
            }
            for author in top_authors
        ]
    }

    context.update(
        {
            "users_total": users_total,
            "published_total": published,
            "drafts_total": drafts,
            "comments_total": comments_total,
            "users_url": reverse("admin:auths_user_changelist"),
            "published_url": posts_published_link(request),
            "drafts_url": posts_drafts_link(request),
            "comments_url": reverse("admin:blog_comment_changelist"),
            "published_share": published_share,
            "published_share_label": f"{published_share}%",
            "draft_share_label": f"{draft_share}%",
            "draft_share": draft_share,
            "posts_chart": posts_chart,
            "authors_table": authors_table,
        }
    )
    return context