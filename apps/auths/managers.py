from __future__ import annotations
from django.contrib.auth.base_user import BaseUserManager

from typing import TYPE_CHECKING, Any

from apps.auths.constants import (
    EMAIL_REQUIRED_ERROR,
    PASSWORD_REQUIRED_ERROR,
    SUPERUSER_STAFF_ERROR,
    SUPERUSER_FLAG_ERROR,
)

if TYPE_CHECKING:
    from apps.auths.models import User


class UserManager(BaseUserManager):

    use_in_migrations = True

    def create_user(self, email: str, password: str, **extra_fields: Any) -> User:
        """
        Create and save a User with the given email and password.
        """
        if not email:
            raise ValueError(EMAIL_REQUIRED_ERROR)
        if not password:
            raise ValueError(PASSWORD_REQUIRED_ERROR)

        normalized_email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, password: str, **extra_fields: Any) -> User:
        """
        Create and save a SuperUser with the given email and password.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError(SUPERUSER_STAFF_ERROR)
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(SUPERUSER_FLAG_ERROR)

        return self.create_user(email, password, **extra_fields)