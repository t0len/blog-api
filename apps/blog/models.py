from django.db import models

from apps.auths.models import User

from apps.blog.constants import (
    CATEGORY_NAME_MAX_LENGTH,
    TAG_NAME_MAX_LENGTH,
    POST_TITLE_MAX_LENGTH,
    POSTS_RELATED_NAME,
    COMMENTS_RELATED_NAME,
    PostStatus,
    POST_STATUS_MAX_LENGTH
)

class Category(models.Model):
    name = models.CharField(max_length=CATEGORY_NAME_MAX_LENGTH, unique=True)
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name = 'category'
        verbose_name_plural = 'categories'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField(max_length=TAG_NAME_MAX_LENGTH, unique=True)
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name = 'tag'
        verbose_name_plural = 'tags'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Post(models.Model):
    title = models.CharField(max_length=POST_TITLE_MAX_LENGTH)
    slug = models.SlugField(unique=True)
    content = models.TextField()
    status = models.CharField(max_length=POST_STATUS_MAX_LENGTH, choices=PostStatus.choices, default=PostStatus.DRAFT)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name=POSTS_RELATED_NAME)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    tags = models.ManyToManyField(Tag, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'post'
        verbose_name_plural = 'posts'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title

class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name=COMMENTS_RELATED_NAME)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name=COMMENTS_RELATED_NAME)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'comment'
        verbose_name_plural = 'comments'
        ordering = ['created_at']
    
    def __str__(self):
        return f'Comment by {self.author} on {self.post}'