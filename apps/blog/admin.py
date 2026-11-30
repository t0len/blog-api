from django.contrib import admin, messages
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django.db import models
from django.db.models import Count, QuerySet, TextField
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import (
    AutocompleteSelectFilter,
    BooleanRadioFilter,
    ChoicesDropdownFilter,
    MultipleRelatedDropdownFilter,
    RangeDateTimeFilter,
    RelatedDropdownFilter,
)
from unfold.contrib.forms.widgets import WysiwygWidget
from unfold.decorators import action, display
from unfold.forms import AdminPasswordChangeForm
from unfold.sections import TableSection


from apps.blog.models import Category, Comment, Post, Tag, User


BODY_PREVIEW_LENGTH = 80
COMMENT_INLINE_PAGE_SIZE = 10




def shorten(text: str, limit: int = BODY_PREVIEW_LENGTH) -> str:
    if len(text) <= limit:
        return text
    return f"{text[:limit]}..."




class CategoryPostsSection(TableSection):
    verbose_name = "Posts"
    related_name = "posts"
    fields = ["title", "status", "created_at"]




class PostCommentsSection(TableSection):
    verbose_name = "Comments"
    related_name = "comments"
    height = 280
    fields = ["author_email", "body_preview", "created_at"]


    def author_email(self, instance: Comment) -> str:
        return instance.author.email


    author_email.short_description = "Author"


    def body_preview(self, instance: Comment) -> str:
        return shorten(instance.body)


    body_preview.short_description = "Body"




class CommentInline(TabularInline):
    model = Comment
    tab = True
    per_page = COMMENT_INLINE_PAGE_SIZE
    extra = 0
    autocomplete_fields = ("author",)
    fields = ("author", "body", "created_at")
    readonly_fields = ("created_at",)




@admin.register(Category)
class CategoryAdmin(ModelAdmin):
    list_display = ("name", "posts_count")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    list_sections = (CategoryPostsSection,)


    def get_queryset(self, request: HttpRequest) -> QuerySet[Category]:
        return super().get_queryset(request).annotate(posts_count=Count("posts")).prefetch_related("posts")


    @display(description="Posts", ordering="posts_count")
    def posts_count(self, obj: Category) -> int:
        return obj.posts_count




@admin.register(Tag)
class TagAdmin(ModelAdmin):
    list_display = ("name", "posts_count")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


    def get_queryset(self, request: HttpRequest) -> QuerySet[Tag]:
        return super().get_queryset(request).annotate(posts_count=Count("posts"))


    @display(description="Posts", ordering="posts_count")
    def posts_count(self, obj: Tag) -> int:
        return obj.posts_count




@admin.register(Comment)
class CommentAdmin(ModelAdmin):
    list_display = ("post", "author", "body_preview", "created_at")
    list_select_related = ("post", "author")
    list_filter = (
        ("post", AutocompleteSelectFilter),
        ("author", AutocompleteSelectFilter),
        ("created_at", RangeDateTimeFilter),
    )
    list_filter_submit = True
    list_filter_sheet = False
    search_fields = ("body", "author__email", "post__title")
    autocomplete_fields = ("post", "author")


    @display(description="Body")
    def body_preview(self, obj: Comment) -> str:
        return shorten(obj.body)








@admin.register(Post)
class PostAdmin(ModelAdmin):
    list_display = (
        "post_header",
        "status_label",
        "category",
        "tags_dropdown",
        "comments_count",
        "created_at",
    )
    list_display_links = ("post_header",)
    list_filter = (
        ("status", ChoicesDropdownFilter),
        ("category", RelatedDropdownFilter),
        ("tags", MultipleRelatedDropdownFilter),
        ("author", AutocompleteSelectFilter),
        ("created_at", RangeDateTimeFilter),
    )
    list_filter_submit = True
    list_filter_sheet = False
    search_fields = ("title", "content", "author__email")
    autocomplete_fields = ("author", "category", "tags")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")
    warn_unsaved_form = True
    list_sections = (PostCommentsSection,)
    inlines = (CommentInline,)
    actions = ("publish_selected", "move_to_drafts")
    actions_row = ("toggle_publish",)
    actions_list = ("publish_all_drafts",)
    actions_detail = ("open_comments",)
    actions_submit_line = ("save_and_publish",)
    formfield_overrides = {
        TextField: {"widget": WysiwygWidget},
    }
    fieldsets = (
        (
            "Content",
            {
                "classes": ["tab"],
                "fields": ("title", "slug", "content"),
            },
        ),
        (
            "Classification",
            {
                "classes": ["tab"],
                "fields": ("category", "tags", "status"),
            },
        ),
        (
            "Meta",
            {
                "classes": ["tab"],
                "fields": ("author", "created_at", "updated_at"),
            },
        ),
    )


    def get_queryset(self, request: HttpRequest) -> QuerySet[Post]:
        return (
            super()
            .get_queryset(request)
            .select_related("author", "category")
            .prefetch_related("tags", "comments", "comments__author")
            .annotate(comments_count=Count("comments", distinct=True))
        )


    @display(description="Post", header=True)
    def post_header(self, obj: Post) -> tuple[str, str]:
        name = f"{obj.author.first_name} {obj.author.last_name}".strip()
        return obj.title, name or obj.author.email


    @display(description="Status", label={"published": "success", "draft": "warning"})
    def status_label(self, obj: Post) -> tuple[str, str]:
        return obj.status, obj.get_status_display()


    @display(description="Tags", dropdown=True)
    def tags_dropdown(self, obj: Post) -> dict[str, object]:
        tags = list(obj.tags.all())
        return {
            "title": ", ".join(tag.name for tag in tags) if tags else "—",
            "items": [{"title": tag.name} for tag in tags] or [{"title": "—"}],
        }


    @display(description="Comments", ordering="comments_count")
    def comments_count(self, obj: Post) -> int:
        return obj.comments_count


    @admin.action(description="Publish selected")
    def publish_selected(self, request: HttpRequest, queryset: QuerySet[Post]) -> None:
        updated = queryset.update(status=Post.Status.PUBLISHED, updated_at=timezone.now())
        self.message_user(request, f"{updated} posts published.")


    @admin.action(description="Move to drafts")
    def move_to_drafts(self, request: HttpRequest, queryset: QuerySet[Post]) -> None:
        updated = queryset.update(status=Post.Status.DRAFT, updated_at=timezone.now())
        self.message_user(request, f"{updated} posts moved to drafts.")


    @action(description="Publish / unpublish", url_path="publish-or-unpublish")
    def toggle_publish(self, request: HttpRequest, object_id: str) -> HttpResponse:
        post = self.get_object(request, object_id)
        if post is None:
            self.message_user(request, "Post not found.", level=messages.ERROR)
            return redirect("admin:blog_post_changelist")
        if post.status == Post.Status.PUBLISHED:
            post.status = Post.Status.DRAFT
            message = f"{post.title} moved to drafts."
        else:
            post.status = Post.Status.PUBLISHED
            message = f"{post.title} published."
        post.save(update_fields=["status", "updated_at"])
        self.message_user(request, message)
        return redirect(request.headers.get("referer") or "admin:blog_post_changelist")


    @action(description="Publish all drafts", url_path="publish-all-drafts")
    def publish_all_drafts(self, request: HttpRequest) -> HttpResponse:
        updated = Post.objects.filter(status=Post.Status.DRAFT).update(
            status=Post.Status.PUBLISHED,
            updated_at=timezone.now(),
        )
        self.message_user(request, f"{updated} drafts published.")
        return redirect("admin:blog_post_changelist")


    @action(description="Open comments", url_path="open-comments")
    def open_comments(self, request: HttpRequest, object_id: str) -> HttpResponse:
        url = reverse("admin:blog_comment_changelist")
        return redirect(f"{url}?post__id__exact={object_id}")


    @action(description="Save & publish", url_path="save-and-publish")
    def save_and_publish(self, request: HttpRequest, obj: Post) -> None:
        obj.status = Post.Status.PUBLISHED
        obj.save(update_fields=["status", "updated_at"])




admin.site.unregister(Group)
admin.site.index_title = "Dashboard"




@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    pass



