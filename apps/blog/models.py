"""Blog models: categories, tags, posts and comments"""
from django.db.models import(
    CASCADE,
    SET_NULL,
    CharField,
    DateTimeField,
    ForeignKey,
    ManyToManyField,
    Model,
    SlugField,
    TextChoices,
    TextField
)

from apps.auths.models import User



class Category(Model):
    """A group of posts such as news or tutorials"""
    NAME_MAX_LENGTH = 100
    name = CharField(max_length=NAME_MAX_LENGTH, unique=True)
    slug = SlugField(unique=True)

    class Meta:
        verbose_name = 'category'
        verbose_name_plural = 'categories'
        ordering = ['name']
    
    def __str__(self) -> str:
        """Return the category name"""
        return self.name


class Tag(Model):
    NAME_MAX_LENGTH = 50
    name = CharField(max_length=NAME_MAX_LENGTH, unique=True)
    slug = SlugField(unique=True)

    class Meta:
        verbose_name = 'tag'
        verbose_name_plural = 'tags'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Post(Model):
    """A blog post written by a user"""
    TITLE_MAX_LENGTH = 200
    AUTHOR_RELATED_NAME = 'posts'

    class Status(TextChoices):
        """Publication state of a post"""

        DRAFT = 'draft', 'Draft'
        PUBLISHED = 'published', 'Published'
    STATUS_MAX_LENGTH = max(len(choice.value) for choice in Status)

    title = CharField(max_length=TITLE_MAX_LENGTH)
    slug = SlugField(unique=True)
    content = TextField()
    status = CharField(
        max_length=STATUS_MAX_LENGTH, 
        choices=Status.choices, 
        default=Status.DRAFT
        )
    author = ForeignKey(
        User, 
        on_delete=CASCADE, 
        related_name=AUTHOR_RELATED_NAME
        )
    category = ForeignKey(
        Category, 
        on_delete=SET_NULL, 
        null=True, 
        blank=True
        )
    tags = ManyToManyField(Tag, blank=True)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'post'
        verbose_name_plural = 'posts'
        ordering = ['-created_at']
    
    def __str__(self) -> str:
        return self.title

class Comment(Model):

    RELATED_NAME = 'comments'
    post = ForeignKey(Post, on_delete=CASCADE, related_name=RELATED_NAME)
    author = ForeignKey(User, on_delete=CASCADE, related_name=RELATED_NAME)
    body = TextField()
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'comment'
        verbose_name_plural = 'comments'
        ordering = ['created_at']
    
    def __str__(self) -> str:
        return f'Comment by {self.author} on {self.post}'