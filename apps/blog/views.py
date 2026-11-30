"""Category, tag, post, and comment endpoints"""

import json

from django.core.cache import cache
from django.db.models import Count, QuerySet
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import NotAuthenticated, NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from apps.blog.constants import(
    CACHE_TIMEOUT_SECONDS,
    CATEGORIES_CACHE_KEY,
    POST_PAGE_SIZE,
    TAGS_CACHE_KEY,
)
from apps.blog.mixins import PostLookupMixin, SerializerValidationMixin
from apps.blog.models import Category, Post, Tag
from apps.blog.permissions import IsPostAuthor, IsPostAuthorOrStaff
from apps.blog.serializers import(
    CategorySerializer,
    CommentSerializer,
    CommentWriteSerializer,
    PostDetailSerializer,
    PostListSerializer,
    PostWriteSerializer,
    TagSerializer,
)
from apps.blog.tasks import send_new_comment_email


class PostPagination(PageNumberPagination):
    """Ten published posts per page"""

    page_size = POST_PAGE_SIZE

def annotated_posts() -> QuerySet[Post]:
    """Posts with author category tags and comment count already loaded"""

    return(
        Post.objects.select_related('author', 'category')
        .prefetch_related('tags')
        .annotate(comments_count=Count('comments'))
    )

class CategoryViewSet(ViewSet):
    """The list of categories. The answer is cached"""

    permission_classes = (AllowAny,)

    def list(self, request: Request) -> Response:
        cached = cache.get(CATEGORIES_CACHE_KEY)
        if cached is not None:
            return Response(cached)
        categories = Category.objects.order_by('name')
        data = json.loads(json.dumps(CategorySerializer(categories, many=True).data))
        cache.set(CATEGORIES_CACHE_KEY, data, CACHE_TIMEOUT_SECONDS)
        return Response(data)


class TagViewSet(ViewSet):
    """The list of tags, the answer is cached"""

    permission_classes = (AllowAny,)

    def list(self, request: Request) -> Response:
        cached = cache.get(TAGS_CACHE_KEY)
        if cached is not None:
            return Response(cached)
        tags = Tag.objects.order_by('name')
        data = json.loads(json.dumps(TagSerializer(tags, many=True).data))
        cache.set(TAGS_CACHE_KEY, data, CACHE_TIMEOUT_SECONDS)
        return Response(data)

class PostViewSet(SerializerValidationMixin, PostLookupMixin, ViewSet):
    """READ published posts and let the author change their own posts"""

    def get_permissions(self) -> list:
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        if self.action == 'comments' and self.request.method == 'GET':
            return [AllowAny()]
        if self.action == 'destroy':
            return [IsAuthenticated(), IsPostAuthorOrStaff()]
        if self.action == 'partial_update':
            return [IsAuthenticated(), IsPostAuthor()]
        return[IsAuthenticated()]

    def list(self, request: Request) -> Response:
        """Published posts newest first"""

        queryset = annotated_posts().filter(status=Post.Status.PUBLISHED).order_by('-created_at')
        category_slug = request.query_params.get('category')
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        paginator = PostPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return paginator.get_paginated_response(PostListSerializer(page, many=True).data)

    def retrieve(self, request: Request, pk: str | None = None) -> Response:
        """One post. A draft is visible only to its author"""

        post = self.get_readble_post(request, pk)
        return self.response(PostDetailSerializer(post).data)


    def create(self, request: Request) -> Response:
        """Create a post owned by the signed-in user"""

        serializer = self.validate_or_400(PostWriteSerializer(data=request.data))
        post = serializer.save(author=request.user)
        post = annotated_posts().get(pk=post.pk)
        return Response(PostDetailSerializer(post).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request: Request, pk: str | None = None) -> Response:

        """Change post only the author may do this. The slug stays as it is"""

        post = self.get_readable_post(request, pk)
        self.check_object_permissions(request, post)
        serializer = self.validate_or_400(
            PostWriteSerializer(post, data=request.data, partial=True)
        )
        serializer.save()
        post = annotated_posts().get(pk=post.pk)
        return Response(PostDetailSerializer(post).data)

    def destroy(self, request: Request, pk: str | None = None) -> Response:
        """Delete post the author or a staff user may do this"""

        post = self.get_deletable_post(request, pk)
        self.check_object_permissions(request, post)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=('get', 'post'), url_path='comments')
    def comments(self, request: Request, pk: str | None = None) -> Response:
        """List comments of a published post or add one"""
        post = self.get_published_post(pk)
        if request.method == 'GET':
            comments = post.comments.select_related('author').order_by('created_at')
            return Response(CommentSerializer(comments, many=True).data)

        if not request.user.is_authenticated:
            raise NotAuthenticated()

        serializer = self.validate_or_400(CommentWriteSerializer(data=request.data))
        comment = serializer.save(author=request.user, post=post)
        if comment.author_id != post.author_id:
            send_new_comment_email.delay(comment.id)
        comment = post.comments.select_related('author').get(pk=comment.pk)
        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)

    def get_readable_post(self, request: Request, pk: str | None) -> Post:
        """Return the post, hide someone else's draft"""

        post = self.get_loaded_post(pk)
        if post.status != Post.Status.DRAFT:
            return post
        is_author = request.user.is_authenticated and post.author_id == request.user.id
        if not is_author:
            raise NotFound()
        return post

    def get_deletable_post(self, request: Request, pk: str | None) -> Post:
        """Return the post, a staff user may also see someone else's draft in order to delete it"""

        post = self.get_loaded_post(pk)
        if post.status != Post.Status.DRAFT:
            return post
        user = request.user
        is_author = user.is_authenticated and post.author_id == user.id
        is_staff = user.is_authenticated and user.is_staff
        if not is_author and not is_staff:
            raise NotFound()
        return post

    def get_published_post(self, pk: str | None) -> Post:
        """Return the post only when it is published"""

        post = self.get_post(pk or '')
        if post.status != Post.Status.PUBLISHED:
            raise NotFound()
        return post

    def get_loaded_post(self, pk: str | None) -> Post:
        post = self.get_post(pk or '')
        return annotated_posts().get(pk=post.pk)