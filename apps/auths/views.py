"""User registration, login, and the profile of the current user"""


from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.auths.constants import ACCESS_TOKEN_HEADER, REFRESH_TOKEN_HEADER
from apps.auths.serializers import LoginSerializer, RegistrationSerializer, UserSerializer


class UserViewSet(ViewSet):
    """Register log in and read or chage the signed-in user."""

    permission_classes = (IsAuthenticated,)

    @action(detail=False, methods=('post',), permission_classes=(AllowAny,), url_path='register')
    def register(self, request: Request) -> Response:
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=('post',), permission_classes=(AllowAny,), url_path='login')
    def login(self, request: Request) -> Response:

        """Return the profile in the body and both tokens in headers"""

        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_200_OK,
            headers={
                ACCESS_TOKEN_HEADER: str(refresh.access_token),
                REFRESH_TOKEN_HEADER: str(refresh),
            },
        )

    @action(detail=False, methods=('get', 'patch'), url_path='me')
    def me(self, request: Request) -> Response:

        """Read the profile, or change the first and last name."""

        if request.method == 'PATCH':
            serializer = UserSerializer(request.user, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)

class HeaderTokenRefreshView(TokenRefreshView):

    """Issue a new access token in a header instead of the response body"""

    authentication_classes = ()
    permission_classes = (AllowAny,)

    def post(self, request: Request, *args: object, **kwargs: object) -> Response:
        response = super().post(request, *args, **kwargs)
        access = response.data.pop('access', None)
        response.data.pop('refresh', None)
        if access:
            response[ACCESS_TOKEN_HEADER] = access
        return response
    