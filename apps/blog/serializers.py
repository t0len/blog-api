"""Read and write shapes for categories, tags, posts and comments"""

from rest_framework import serializers

from apps.auths.models import User
from apps.blog.constants import POST_TEXT_FIELD
from apps.blog.models import Category, Comment, Post, Tag
from apps.blog.slugs import make_unique_slug

class CategorySerializer(serializers.ModelSerializer):
    """Category fields returned by the list endpoints"""

    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')

class TagSerializer(serializers.ModelSerializer):
    """Tag fields returned by the list endpoint"""

    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')

class AuthorSerializer(serializers.ModelSerializer):
    """The author object nested inside a post or a comment"""

    class Meta:
        model = User
        fields = ('id', 'first_name', 'last_name')


class PostListSerializer(serializers.ModelSerializer):
    """One row of the post list, the text of the post is not included"""

    author = AuthorSerializer(read_only=True)
    category  = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    comments_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = (
            'id',
            'title',
            'slug',
            'author',
            'category',
            'tags',
            'comments_count',
            'created_at',
        )

class PostDetailSerializer(PostListSerializer):
    """One post, including its text and the time of the last change"""

    body = serializers.CharField(source=POST_TEXT_FIELD, read_only=True)

    class Meta(PostListSerializer.Meta):
        fields = (*PostListSerializer.Meta.fields, 'body', 'updated_at')

class PostWriteSerializer(serializers.ModelSerializer):
    """Fields a client may send when creating or changing a post"""

    body = serializers.CharField(source=POST_TEXT_FIELD)

    class Meta:
        model = Post
        fields = ('title', 'body', 'category', 'tags', 'status')

    def create(self, validated_data: dict) -> Post:
        """Set the slug from the title the author is passed in by the view"""

        validated_data['slug'] = make_unique_slug(validated_data['title'])
        return super().create(validated_data)

class CommentSerializer(serializers.ModelSerializer):

    """A comment as the client reads it"""

    author = AuthorSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'author', 'body', 'created_at')

class CommentWriteSerializer(serializers.ModelSerializer):
    """The only field the client sends when writing a comment"""

    class Meta:
        model = Comment
        fields = ('body',)