from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinLengthValidator
from django.conf import settings

class User(AbstractUser):
    class Role(models.TextChoices):
        EMPLOYEE = "employee", "Empleado"
        TECH = "tech", "Técnico"
        ADMIN = "admin", "Administrador"
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.EMPLOYEE)
    department = models.CharField("Departamento", max_length=80, blank=True)
    def __str__(self):
        return self.get_full_name() or self.username

class Category(models.Model):
    name = models.CharField(max_length=40, unique=True)
    def __str__(self):
        return self.name

class Ticket(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Abierto"
        WORK = "work", "En proceso"
        WAIT = "wait", "En espera"
        DONE = "done", "Resuelto/Cerrado"
    class Priority(models.TextChoices):
        CRITICAL = "critical", "Crítica"
        HIGH = "high", "Alta"
        MEDIUM = "medium", "Media"
        LOW = "low", "Baja"
    title = models.CharField("Título", max_length=120)
    description = models.TextField("Descripción", validators=[MinLengthValidator(20)])
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name="Categoría")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="requested")
    technician = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="assigned")
    urgency = models.CharField("Urgencia", max_length=10, choices=[("high","Alta"),("medium","Media"),("low","Baja")], default="medium")
    priority = models.CharField("Prioridad", max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField("Estado", max_length=10, choices=Status.choices, default=Status.OPEN)
    attachment = models.ImageField("Evidencia JPG/PNG", upload_to="evidence/%Y/%m/", blank=True)
    solution = models.TextField("Solución", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        ordering = ["-created_at"]
    @property
    def code(self):
        return f"INC-{self.pk:04d}"
    def __str__(self):
        return f"{self.code} · {self.title}"

class Event(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="events")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    comment = models.TextField()
    previous = models.CharField(max_length=10, blank=True)
    current = models.CharField(max_length=10, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]

class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE)
    message = models.CharField(max_length=250)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]
