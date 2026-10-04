from django.db import models

CATEGORY_NAME_MAX_LENGTH = 100
TAG_NAME_MAX_LENGTH = 50
POST_TITLE_MAX_LENGTH = 200

POSTS_RELATED_NAME = 'posts'
COMMENTS_RELATED_NAME = 'comments'

class PostStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    PUBLISHED = 'published', 'Published'

POST_STATUS_MAX_LENGTH = max(len(status.value) for status in PostStatus)