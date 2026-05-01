from django.urls import path
from . import views

urlpatterns = [
    path('',         views.profiles_list_create, name='profiles-list-create'),
    path('search',   views.profiles_search,      name='profiles-search'),
    path('export',   views.profiles_export,      name='profiles-export'),
    path('<uuid:pk>', views.profile_detail,      name='profile-detail'),
]