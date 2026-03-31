from django.contrib.auth.views import LogoutView
from django.urls import path

from users.views import EduQuestLoginView, profile_edit_view, profile_view, register_view

app_name = 'users'

urlpatterns = [
    path('register/', register_view, name='register'),
    path(
        'login/',
        EduQuestLoginView.as_view(),
        name='login',
    ),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', profile_view, name='profile'),
    path('profile/edit/', profile_edit_view, name='profile_edit'),
]
