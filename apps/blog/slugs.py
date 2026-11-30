"""Turn a title into a unique post slug"""


from django.utils.text import slugify

from apps.blog.models import Post

def make_unique_slug(title: str) -> str:

    """Build ''my-post'', then ''my-post-2'', and so on until the slug is free"""
    base = slugify(title) or 'post'
    slug = base
    suffix = 2
    while Post.objects.filter(slug=slug).exists():
        slug = f'{base}-{suffix}'
        suffix += 1
    return slug