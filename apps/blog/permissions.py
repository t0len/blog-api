"""Who may change or delete a post"""

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.blog.models import Post

class IsPostAuthor(BasePermission):

    """Allow the change only to the user who wrote the post"""

    def has_object_permission(self, request: Request, view: APIView, obj: Post) -> bool:
        return request.user.is_authenticated and obj.author_id == request.user.id

class IsPostAuthorOrStaff(BasePermission):

    """Allow author, and also a staff user"""

    def has_object_permission(self, request: Request, view: APIView, obj: Post) -> bool:
        if not request.user.is_authenticated:
            return False
        return request.user.is_staff or obj.author.id == request.user.id