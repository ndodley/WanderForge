from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .cookies import clear_refresh_cookie, get_refresh_cookie, set_refresh_cookie
from .serializers import EmailTokenObtainPairSerializer, RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class LoginView(TokenObtainPairView):
    """POST email + password -> access token in JSON, refresh token in an httpOnly cookie."""
    serializer_class = EmailTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)  # raises 401 on bad credentials
        refresh = response.data.pop("refresh")             # never send it to JavaScript
        set_refresh_cookie(response, refresh)
        return response                                    # body: {"access": "..."}


class RefreshView(APIView):
    """POST (no body) -> reads the cookie, returns a new access token, rotates the cookie."""
    permission_classes = [permissions.AllowAny]
    authentication_classes = []  # works even when the access token has expired

    def post(self, request):
        refresh = get_refresh_cookie(request)
        if not refresh:
            return Response({"detail": "Not logged in."}, status=status.HTTP_401_UNAUTHORIZED)

        serializer = TokenRefreshSerializer(data={"refresh": refresh})
        try:
            serializer.is_valid(raise_exception=True)
        except (InvalidToken, TokenError):
            response = Response({"detail": "Session expired. Please log in again."}, status=status.HTTP_401_UNAUTHORIZED)
            clear_refresh_cookie(response)
            return response

        response = Response({"access": serializer.validated_data["access"]})
        new_refresh = serializer.validated_data.get("refresh")  # present because ROTATE_REFRESH_TOKENS=True
        if new_refresh:
            set_refresh_cookie(response, new_refresh)
        return response


class LogoutView(APIView):
    """POST (no body) -> blacklists the refresh token and deletes the cookie."""
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh = get_refresh_cookie(request)
        if refresh:
            try:
                RefreshToken(refresh).blacklist()
            except TokenError:
                pass  # already expired or blacklisted: still log the user out
        response = Response(status=status.HTTP_205_RESET_CONTENT)
        clear_refresh_cookie(response)
        return response


class MeView(generics.RetrieveUpdateAPIView):
    """GET or PATCH the logged-in user. Needs Authorization: Bearer <access>."""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
