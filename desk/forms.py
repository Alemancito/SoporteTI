from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import User, Ticket

class AccountForm(forms.ModelForm):
    password = forms.CharField(label="Contraseña", widget=forms.PasswordInput, required=False, help_text="Obligatoria al crear; al editar, dejar vacía para conservarla.")
    class Meta:
        model = User
        fields = ["username","first_name","last_name","email","department","role","password"]
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.original_password = self.instance.password
    def clean_password(self):
        value = self.cleaned_data["password"]
        if not value and not self.instance.pk:
            raise ValidationError("Ingrese una contraseña.")
        if value:
            validate_password(value, self.instance)
        return value
    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data["password"]:
            user.set_password(self.cleaned_data["password"])
        else:
            user.password = self.original_password
        if commit:
            user.save()
        return user

class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["title","category","urgency","description","attachment"]
        widgets = {"description":forms.Textarea(attrs={"rows":4}),"attachment":forms.FileInput(attrs={"accept":"image/png,image/jpeg"})}
    def clean_attachment(self):
        value = self.cleaned_data.get("attachment")
        if value and hasattr(value, "image"):
            if value.image.format not in ("JPEG","PNG") or value.size > 5*1024*1024:
                raise ValidationError("Solo JPG o PNG de hasta 5 MB.")
        return value

class AssignForm(forms.Form):
    technician = forms.ModelChoiceField(label="Técnico responsable", queryset=User.objects.none())
    priority = forms.ChoiceField(label="Prioridad", choices=Ticket.Priority.choices)
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields["technician"].queryset = User.objects.filter(role=User.Role.TECH,is_active=True).order_by("username")

class StatusForm(forms.Form):
    status = forms.ChoiceField(label="Nuevo estado", choices=Ticket.Status.choices)
    solution = forms.CharField(label="Solución aplicada", required=False, max_length=4000, widget=forms.Textarea(attrs={"rows":3}), help_text="Obligatoria al resolver la incidencia.")
    def __init__(self,*args,ticket=None,**kwargs):
        super().__init__(*args,**kwargs)
        if ticket:
            from .states import STATES
            allowed = STATES[ticket.status].allowed
            self.fields["status"].choices=[(key,label) for key,label in Ticket.Status.choices if key in allowed]

class CommentForm(forms.Form):
    comment = forms.CharField(label="Comentario", max_length=2000, widget=forms.Textarea(attrs={"rows":2}))
