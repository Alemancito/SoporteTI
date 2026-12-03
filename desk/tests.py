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
