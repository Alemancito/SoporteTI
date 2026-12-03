from django.core.management.base import BaseCommand
from django.db import transaction
from desk.models import User,Category
class Command(BaseCommand):
    help="Crea categorías y cuentas locales de demostración; no modifica contraseñas existentes."
    @transaction.atomic
    def handle(self,*args,**kwargs):
        for name in ("Hardware","Software","Red","Impresoras"):
            Category.objects.get_or_create(name=name)
        for username,role,first_name,department in [("admin","admin","Administrador","TI"),("tecnico","tech","Carlos","TI"),("empleado","employee","Ana","Administración"),("tecnico2","tech","Luis","TI")]:
            user,created=User.objects.get_or_create(username=username,defaults={"role":role,"first_name":first_name,"department":department})
            if created:
                user.set_password("DemoSoporte2026!")
                user.save()
        self.stdout.write(self.style.SUCCESS("Datos demo disponibles. Contraseña inicial: DemoSoporte2026! (solo local)."))
