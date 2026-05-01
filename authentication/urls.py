from django.urls import path
from . import views

urlpatterns = [
    path('github',          views.github_login,    name='github-login'),
    path('github/callback', views.github_callback, name='github-callback'),
    path('refresh',         views.token_refresh,   name='token-refresh'),
    path('logout',          views.auth_logout,      name='logout'),
    path('me',              views.me,               name='me'),
]