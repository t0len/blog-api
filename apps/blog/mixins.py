"""Shared helpers for finding a post and checking incoming data"""

from rest_framework.exceptions import NotFound
from rest_framework.serializers import Serializer

from apps.blog.models import Post

class SerializerValidationMixin:
    """Stop with 400 when the serializer rejects the payload"""

    def validate_or_400(self, serializer: Serializer) -> Serializer:
        serializer.is_valid(raise_exception=True)
        return serializer

class PostLookupMixin:
    """Load a post by the end id from the url or answer 404"""

    def get_post(self, pk: str) -> Post:
        if not str(pk).isdigit():
            raise NotFound()
        post = Post.objects.filter(pk=int(pk)).first()
        if post is None:
            raise NotFound()
        return post