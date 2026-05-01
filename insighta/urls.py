"""
URL configuration for insighta project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path, include
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.db import connection
from django.utils.timezone import now

def health(request):
    try:
        connection.ensure_connection()
        db_status = 'connected'
    except Exception:
        db_status = 'error'
    return JsonResponse({'status': 'ok', 'db': db_status, 'timestamp': now().isoformat()})

urlpatterns = [
    path('',                  TemplateView.as_view(template_name='index.html'),     name='docs'),
    path('dashboard',         TemplateView.as_view(template_name='dashboard.html'), name='dashboard'),
    path('login',             TemplateView.as_view(template_name='login.html'),     name='login'),
    path('health',            health,                                               name='health'),
    path('auth/',             include('authentication.urls')),
    path('api/profiles/',     include('profiles.urls')),
]
