from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("<str:username>/", views.get_user_profile, name="profile")
]
