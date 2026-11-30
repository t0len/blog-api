"""serializers for registration login and current user"""

from django.contrib.auth.password_validation import validate_password
from django.core.validators import EmailValidator
from rest_framework import serializers

from apps.auths.constants import INVALID_LOGIN_MESSAGE
from apps.auths.models import User


class UserSerializer(serializers.ModelSerializer):
    """Public profile. Email cannot be changed through this serializer"""
    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name')
        read_only_fields = ('id', 'email')

class RegistrationSerializer(serializers.ModelSerializer):
    """Create a user. The password is accepted and never returned"""
    password = serializers.CharField(write_only = True)

    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'password')
        read_only_fields = ('id',)
        extra_kwargs = {'email': {'validators': [EmailValidator()]}}

    def validate_email(self, value: str) -> str:

        email = value.lower()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError('A user with this email already exists')
        return email

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def create(self, validated_data: dict) -> User:
        return User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
        )


class LoginSerializer(serializers.Serializer):

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs: dict) -> dict:
        email = attrs['email'].lower()
        user = User.objects.filter(email=email).first()
        password_ok = user is not None and user.check_password(attrs['password'])
        if user is None or not password_ok or not user.is_active:
            raise serializers.ValidationError(INVALID_LOGIN_MESSAGE)
        attrs['user'] = user
        return attrs