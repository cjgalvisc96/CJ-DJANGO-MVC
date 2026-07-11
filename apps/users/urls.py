"""User routes mounted under ``/api/v1/users/``."""

from django.urls import path

from apps.users.apis import MeApi, UserDetailApi, UserListApi

urlpatterns = [
    path("", UserListApi.as_view(), name="list"),
    path("me/", MeApi.as_view(), name="me"),
    path("<uuid:user_id>/", UserDetailApi.as_view(), name="detail"),
]
