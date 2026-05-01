import secrets
import requests
from django.conf import settings
from django.shortcuts import redirect
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .models import User
from .backends import CookieJWTAuthentication  # ← import from backends, not defined here

# In-memory state store (use Redis/cache in production)
PENDING_STATES = {}


@api_view(['GET'])
@permission_classes([AllowAny])
@authentication_classes([])
def github_login(request):
    state = secrets.token_hex(16)
    code_challenge = request.GET.get('code_challenge', '')
    port = request.GET.get('port', '')
    PENDING_STATES[state] = {'code_challenge': code_challenge, 'port': port}

    from urllib.parse import urlencode
    params = {
        'client_id':    settings.GITHUB_CLIENT_ID,
        'redirect_uri': settings.GITHUB_CALLBACK_URL,
        'scope':        'read:user user:email',
        'state':        state,
    }
    return redirect(f'https://github.com/login/oauth/authorize?{urlencode(params)}')


@api_view(['GET'])
@permission_classes([AllowAny])
@authentication_classes([])
def github_callback(request):
    code  = request.GET.get('code')
    state = request.GET.get('state')

    state_data = PENDING_STATES.pop(state, None)
    if not state_data:
        return Response({'status': 'error', 'message': 'Invalid state'}, status=400)

    # Exchange code for GitHub access token
    token_res = requests.post(
        'https://github.com/login/oauth/access_token',
        json={
            'client_id':     settings.GITHUB_CLIENT_ID,
            'client_secret': settings.GITHUB_CLIENT_SECRET,
            'code':          code,
            'redirect_uri':  settings.GITHUB_CALLBACK_URL,
        },
        headers={'Accept': 'application/json'},
    )
    gh_token = token_res.json().get('access_token')
    if not gh_token:
        return Response({'status': 'error', 'message': 'GitHub did not return a token'}, status=502)

    # Get GitHub user info
    user_res = requests.get(
        'https://api.github.com/user',
        headers={'Authorization': f'Bearer {gh_token}', 'User-Agent': 'insighta-labs'}
    )
    gh_user = user_res.json()

    # Upsert user
    user, created = User.objects.get_or_create(
        github_id=str(gh_user['id']),
        defaults={
            'username':  gh_user['login'],
            'email':     gh_user.get('email') or '',
            'avatar_url': gh_user.get('avatar_url', ''),
        }
    )
    if not created:
        user.username   = gh_user['login']
        user.email      = gh_user.get('email') or ''
        user.avatar_url = gh_user.get('avatar_url', '')
    user.last_login_at = timezone.now()
    user.save()

    if not user.is_active:
        return Response({'status': 'error', 'message': 'Account is deactivated'}, status=403)

    # Issue tokens
    refresh = RefreshToken.for_user(user)
    refresh['role']     = user.role
    refresh['username'] = user.username
    access_token  = str(refresh.access_token)
    refresh_token = str(refresh)

    # CLI flow: redirect to local callback server
    port = state_data.get('port')
    if port:
        return redirect(
            f'http://localhost:{port}/callback'
            f'?access_token={access_token}'
            f'&refresh_token={refresh_token}'
            f'&username={user.username}'
        )

    # Web flow: set HTTP-only cookies
    response = redirect('/dashboard')
    response.set_cookie('access_token',  access_token,  httponly=True, samesite='Lax', secure=not settings.DEBUG, max_age=3 * 60)
    response.set_cookie('refresh_token', refresh_token, httponly=True, samesite='Lax', secure=not settings.DEBUG, max_age=5 * 60)
    return response


@api_view(['POST'])
@permission_classes([AllowAny])
@authentication_classes([])
def token_refresh(request):
    old_token = request.data.get('refresh_token') or request.COOKIES.get('refresh_token')
    if not old_token:
        return Response({'status': 'error', 'message': 'Refresh token required'}, status=400)

    try:
        refresh     = RefreshToken(old_token)
        new_access  = str(refresh.access_token)
        refresh.blacklist()

        user_id     = refresh.get('user_id')
        user        = User.objects.get(id=user_id)
        new_refresh_obj = RefreshToken.for_user(user)
        new_refresh_obj['role']     = user.role
        new_refresh_obj['username'] = user.username
        new_refresh  = str(new_refresh_obj)

        data     = {'status': 'success', 'access_token': new_access, 'refresh_token': new_refresh}
        response = Response(data)
        if request.COOKIES.get('refresh_token'):
            response.set_cookie('access_token',  new_access,  httponly=True, samesite='Lax', secure=not settings.DEBUG, max_age=3 * 60)
            response.set_cookie('refresh_token', new_refresh, httponly=True, samesite='Lax', secure=not settings.DEBUG, max_age=5 * 60)
        return response
    except (TokenError, User.DoesNotExist):
        return Response({'status': 'error', 'message': 'Invalid or expired refresh token'}, status=401)


@api_view(['POST'])
def auth_logout(request):
    old_token = request.data.get('refresh_token') or request.COOKIES.get('refresh_token')
    if old_token:
        try:
            RefreshToken(old_token).blacklist()
        except Exception:
            pass
    response = Response({'status': 'success', 'message': 'Logged out'})
    response.delete_cookie('access_token')
    response.delete_cookie('refresh_token')
    return response


@api_view(['GET'])
def me(request):
    u = request.user
    return Response({'status': 'success', 'data': {
        'id':            str(u.id),
        'username':      u.username,
        'email':         u.email,
        'avatar_url':    u.avatar_url,
        'role':          u.role,
        'last_login_at': u.last_login_at,
    }})