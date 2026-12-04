from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from desk import views
urlpatterns = [
    path("login/", LoginView.as_view(template_name="login.html"), name="login"),
    path("salir/", LogoutView.as_view(), name="logout"),
    path("", views.home, name="home"),
    path("usuarios/", views.users, name="users"),
    path("usuarios/nuevo/", views.user_edit, name="user_new"),
    path("usuarios/<int:pk>/editar/", views.user_edit, name="user_edit"),
    path("usuarios/<int:pk>/desactivar/", views.user_toggle, name="user_toggle"),
    path("incidencias/", views.tickets, name="tickets"),
    path("incidencias/nueva/", views.ticket_new, name="ticket_new"),
    path("incidencias/<int:pk>/", views.detail, name="detail"),
    path("incidencias/<int:pk>/editar/", views.ticket_edit, name="ticket_edit"),
    path("incidencias/<int:pk>/eliminar/", views.ticket_delete, name="ticket_delete"),
    path("incidencias/<int:pk>/evidencia/", views.evidence, name="evidence"),
    path("asignaciones/", views.assignments, name="assignments"),
    path("seguimiento/", views.tracking, name="tracking"),
    path("historial/", views.history, name="history"),
    path("reportes/<str:fmt>/", views.export, name="export"),
    path("notificaciones/", views.notifications, name="notifications"),
    path("notificaciones/<int:pk>/abrir/", views.notification_open, name="notification_open"),
]
