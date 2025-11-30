from django.urls import path
from . import views

urlpatterns = [
    path("", views.monitor_dashboard, name="monitor_dashboard"),
    path("start/", views.api_start, name="api_start"),
    path("stop/", views.api_stop, name="api_stop"),
    path("chunks/", views.api_chunks, name="api_chunks"),
]
