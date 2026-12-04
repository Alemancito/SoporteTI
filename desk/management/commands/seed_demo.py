from django.core.management.base import BaseCommand
from django.db import transaction
from desk.models import User,Category,Ticket,Event,Notification
from desk.states import change_state
from django.conf import settings
from django.core.management.base import CommandError
class Command(BaseCommand):
    help="Crea categorías y cuentas locales de demostración; no modifica contraseñas existentes."
    def add_arguments(self,parser):
        parser.add_argument("--tickets",action="store_true",help="Agrega incidencias ficticias de demostración")
    @transaction.atomic
    def handle(self,*args,**kwargs):
        if not settings.DEBUG:
            raise CommandError("Las cuentas demo solo se permiten con DEBUG activo.")
        for name in ("Hardware","Software","Red","Impresoras"):
            Category.objects.get_or_create(name=name)
        for username,role,first_name,department in [("admin","admin","Administrador","TI"),("tecnico","tech","Carlos","TI"),("empleado","employee","Ana","Administración"),("tecnico2","tech","Luis","TI")]:
            user,created=User.objects.get_or_create(username=username,defaults={"role":role,"first_name":first_name,"department":department})
            if created:
                user.set_password("DemoSoporte2026!")
                user.save()
        if kwargs["tickets"]:
            employee=User.objects.get(username="empleado",role="employee",is_active=True)
            admin=User.objects.get(username="admin",role="admin",is_active=True)
            tech=User.objects.get(username="tecnico",role="tech",is_active=True)
            for title,category,priority,state in [
                ("[DEMO] Sin conexión a la red","Red","high","open"),
                ("[DEMO] Impresora no responde","Impresoras","medium","work"),
                ("[DEMO] Error de aplicación","Software","high","wait"),
                ("[DEMO] Teclado dañado","Hardware","low","done"),
            ]:
                ticket,created=Ticket.objects.get_or_create(title=title,requester=employee,defaults={"description":"Incidencia ficticia creada para demostrar el funcionamiento del sistema.","category":Category.objects.get(name=category),"urgency":priority,"priority":priority})
                if not created:
                    continue
                Event.objects.create(ticket=ticket,author=employee,comment="Registro de ejemplo (dato ficticio).",current="open")
                if state!="open":
                    ticket.technician=tech
                    ticket.save()
                    Event.objects.create(ticket=ticket,author=admin,comment="Asignación de ejemplo a técnico.")
                    Notification.objects.create(user=tech,ticket=ticket,message=f"Nueva asignación de ejemplo: {ticket.code}")
                    for target in (["work"] if state=="work" else ["work",state]):
                        previous=ticket.status
                        change_state(ticket,target,"Se sustituyó el teclado." if target=="done" else "")
                        ticket.save()
                        Event.objects.create(ticket=ticket,author=tech,comment=f"Estado de ejemplo: {ticket.get_status_display()}",previous=previous,current=target)
                    if state=="done":
                        Notification.objects.create(user=employee,ticket=ticket,message=f"{ticket.code} resuelta (ejemplo).")
            self.stdout.write(self.style.SUCCESS("Incidencias ficticias preparadas."))
        self.stdout.write(self.style.SUCCESS("Datos demo disponibles. Contraseña inicial: DemoSoporte2026! (solo local)."))
