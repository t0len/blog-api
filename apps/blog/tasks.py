"""Send the post author an email when somebody else comments"""

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from apps.blog.models import Comment

@shared_task
def send_new_comment_email(comment_id: int) -> None:
    """Email the post author the comment id is loaded again inside the worker"""

    comment = (
        Comment.objects.select_related('author', 'post__author')
        .filter(pk=comment_id)
        .first()
    )

    if comment is None or comment.author_id == comment.post.author_id:
        return
    author = comment.author
    send_mail(
        subject=f'New comment on "{comment.post.title}"',
        message=f'{author.first_name}{author.last_name}\n\n{comment.body}',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[comment.post.author.email],
        fail_silently=False,
    )