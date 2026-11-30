"""Custom user model. Login is email, not username"""


from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db.models import BooleanField, CharField, EmailField
from apps.auths.managers import UserManager

class User(AbstractBaseUser, PermissionsMixin):

    """Project user. ''USERNAME_FIELD'' is email"""

    FIRST_NAME_MAX_LENGTH = 50
    LAST_NAME_MAX_LENGTH = 50
    first_name = CharField(max_length=FIRST_NAME_MAX_LENGTH)
    last_name = CharField(max_length=LAST_NAME_MAX_LENGTH)
    email = EmailField(unique=True)
    is_staff = BooleanField(default=False)
    is_active = BooleanField(default=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        verbose_name = 'user'
        verbose_name_plural = 'users'

    def __str__(self) -> str:
        """Return the email address"""
        return self.email

    def save(self, *args: object, **kwargs: object) -> None:
        """Keeps email lowercase even when the user is edited outside the manager"""
        self.email = self.email.lower()
        super().save(*args, **kwargs)