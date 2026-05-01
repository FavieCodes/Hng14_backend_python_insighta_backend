from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken


class CookieJWTAuthentication(JWTAuthentication):
    """Accept JWT from Authorization header OR access_token cookie."""

    def authenticate(self, request):
        # Try Authorization header first (CLI)
        header = self.get_header(request)
        if header:
            return super().authenticate(request)

        # Fall back to HTTP-only cookie (web portal)
        raw_token = request.COOKIES.get('access_token')
        if not raw_token:
            return None

        try:
            validated = self.get_validated_token(raw_token.encode())
            return self.get_user(validated), validated
        except InvalidToken:
            return None