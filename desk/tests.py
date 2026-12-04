from django.test import TestCase
from django.core.exceptions import ValidationError
from django.urls import reverse
from .models import User,Category,Ticket,Notification
from .states import change_state

class DeskTests(TestCase):
    def setUp(self):
        self.employee=User.objects.create_user(username="employee",password="test-pass-123")
        self.other=User.objects.create_user(username="other",password="test-pass-123")
        self.tech=User.objects.create_user(username="tech",role="tech",password="test-pass-123")
        self.admin=User.objects.create_user(username="admin",role="admin",password="test-pass-123")
        self.cat=Category.objects.create(name="Red")
        self.ticket=Ticket.objects.create(title="Red caída",description="La conexión de la oficina no funciona.",category=self.cat,requester=self.employee)
        self.url=reverse("detail",args=[self.ticket.pk])
    def test_login(self):
        self.assertTrue(self.client.login(username="employee",password="test-pass-123"))
        self.assertEqual(self.client.get(reverse("home")).status_code,200)
    def test_wrong_password(self):
        self.assertFalse(self.client.login(username="employee",password="incorrecta"))
    def test_create(self):
        self.client.force_login(self.employee)
        r=self.client.post(reverse("ticket_new"),{"title":"Impresora","category":self.cat.pk,"urgency":"medium","description":"La impresora no responde a los trabajos."})
        self.assertEqual(r.status_code,302)
        self.assertEqual(Ticket.objects.filter(requester=self.employee).count(),2)
    def test_invalid_form(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.post(reverse("ticket_new"),{"title":""}).status_code,200)
        self.assertEqual(Ticket.objects.count(),1)
    def test_privacy(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code,404)
        self.assertEqual(self.client.get(reverse("users")).status_code,403)
    def test_assign_and_resolve(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(self.url,{"action":"assign","technician":self.tech.pk,"priority":"high"}).status_code,302)
        self.client.force_login(self.tech)
        self.assertEqual(self.client.post(self.url,{"action":"status","status":"work"}).status_code,302)
        self.assertEqual(self.client.post(self.url,{"action":"status","status":"done","solution":""}).status_code,200)
        self.assertEqual(self.client.post(self.url,{"action":"status","status":"done","solution":"Se reemplazó el cable."}).status_code,302)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status,"done")
        self.assertTrue(Notification.objects.filter(user=self.employee,message__contains="resuelta").exists())
    def test_state_unit(self):
        with self.assertRaises(ValidationError):
            change_state(self.ticket,"done","solución")
        self.ticket.technician=self.tech
        change_state(self.ticket,"work")
        with self.assertRaises(ValidationError):
            change_state(self.ticket,"done","")
    def test_exports(self):
        self.client.force_login(self.admin)
        self.assertTrue(self.client.get(reverse("export",args=["pdf"])).content.startswith(b"%PDF"))
        self.assertTrue(self.client.get(reverse("export",args=["xlsx"])).content.startswith(b"PK"))

    def test_edit_preserves_password(self):
        self.client.force_login(self.admin)
        result=self.client.post(reverse("user_edit",args=[self.employee.pk]),{"username":self.employee.username,"first_name":"Ana","last_name":"","email":"","department":"Ventas","role":"employee","password":""})
        self.assertEqual(result.status_code,302)
        self.employee.refresh_from_db()
        self.assertTrue(self.employee.check_password("test-pass-123"))

    def test_technician_cannot_assign(self):
        self.client.force_login(self.tech)
        self.assertEqual(self.client.get(self.url).status_code,404)
        self.assertEqual(self.client.post(self.url,{"action":"assign","technician":self.tech.pk,"priority":"high"}).status_code,404)
    def test_employee_cannot_assign_own_ticket(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.post(self.url,{"action":"assign","technician":self.tech.pk,"priority":"high"}).status_code,403)
    def test_employee_edit_delete_unassigned(self):
        self.client.force_login(self.employee)
        r=self.client.post(reverse("ticket_edit",args=[self.ticket.pk]),{"title":"Nuevo título","category":self.cat.pk,"urgency":"low","description":"Descripción actualizada para la incidencia."})
        self.assertEqual(r.status_code,302)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.title,"Nuevo título")
        self.assertEqual(self.client.post(reverse("ticket_delete",args=[self.ticket.pk])).status_code,302)
        self.assertFalse(Ticket.objects.filter(pk=self.ticket.pk).exists())
    def test_assigned_ticket_cannot_be_deleted(self):
        self.ticket.technician=self.tech
        self.ticket.save()
        self.client.force_login(self.employee)
        self.assertEqual(self.client.post(reverse("ticket_delete",args=[self.ticket.pk])).status_code,403)
    def test_wait_resume_and_comment(self):
        self.ticket.technician=self.tech
        self.ticket.save()
        self.client.force_login(self.tech)
        for state in ["work","wait","work"]:
            self.assertEqual(self.client.post(self.url,{"action":"status","status":state}).status_code,302)
        self.assertEqual(self.client.post(self.url,{"action":"comment","comment":"Diagnóstico completado."}).status_code,302)
        self.assertTrue(self.ticket.events.filter(comment="Diagnóstico completado.").exists())
    def test_notification_read_and_ownership(self):
        n=Notification.objects.create(user=self.employee,ticket=self.ticket,message="Prueba")
        url=reverse("notification_open",args=[n.pk])
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(url).status_code,404)
        self.client.force_login(self.employee)
        self.assertEqual(self.client.post(url).status_code,302)
        n.refresh_from_db()
        self.assertTrue(n.read)
    def test_search_and_date_filter(self):
        from django.utils import timezone
        day=timezone.localdate().isoformat()
        self.client.force_login(self.admin)
        r=self.client.get(reverse("tickets"),{"q":self.ticket.code,"from":day,"to":day})
        self.assertEqual(r.status_code,200)
        self.assertContains(r,self.ticket.title)
        self.assertEqual(len(r.context["rows"]),1)
    def test_non_admin_cannot_export(self):
        self.client.force_login(self.employee)
        self.assertEqual(self.client.get(reverse("export",args=["xlsx"])).status_code,403)
    def test_reassign_hides_ticket_from_old_technician(self):
        self.ticket.technician=self.tech
        self.ticket.save()
        new=User.objects.create_user(username="tech2",role="tech",password="test-pass-123")
        Notification.objects.create(user=self.tech,ticket=self.ticket,message="Asignación anterior")
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(self.url,{"action":"assign","technician":new.pk,"priority":"high"}).status_code,302)
        self.client.force_login(self.tech)
        self.assertEqual(self.client.get(self.url).status_code,404)
        self.assertFalse(Notification.objects.filter(user=self.tech,ticket=self.ticket).exists())

    def test_active_technician_cannot_change_role(self):
        self.ticket.technician=self.tech
        self.ticket.save()
        self.client.force_login(self.admin)
        r=self.client.post(reverse("user_edit",args=[self.tech.pk]),{"username":"tech","first_name":"","last_name":"","email":"","department":"TI","role":"employee","password":""})
        self.assertEqual(r.status_code,200)
        self.tech.refresh_from_db()
        self.assertEqual(self.tech.role,"tech")
        self.client.post(reverse("user_toggle",args=[self.tech.pk]))
        self.tech.refresh_from_db()
        self.assertTrue(self.tech.is_active)
