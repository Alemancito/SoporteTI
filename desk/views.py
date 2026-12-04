from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q, Case, When, Value, IntegerField
from django.shortcuts import render, redirect, get_object_or_404
from django.http import FileResponse, Http404
from django.utils import timezone
from datetime import datetime, time, timedelta
from django.views.decorators.http import require_POST
from .models import User, Ticket, Event, Notification
from .forms import AccountForm, TicketForm, AssignForm, StatusForm, CommentForm
from .states import change_state
from .reports import ReportGenerator, ExcelStrategy, PdfStrategy

def admin(user):
    return user.role == User.Role.ADMIN or user.is_superuser
def staff(user):
    return admin(user) or user.role == User.Role.TECH
def require_admin(user):
    if not admin(user):
        raise PermissionDenied
def visible(user):
    qs = Ticket.objects.select_related("requester","technician","category")
    if admin(user):
        return qs
    if user.role == User.Role.TECH:
        return qs.filter(Q(technician=user)|Q(requester=user))
    return qs.filter(requester=user)
def notify(user,ticket,message):
    Notification.objects.create(user=user,ticket=ticket,message=message[:250])
def event(user,ticket,comment,previous="",current=""):
    Event.objects.create(author=user,ticket=ticket,comment=comment,previous=previous,current=current)
def filtered(request,qs):
    q=request.GET.get("q","").strip()
    if q:
        condition=Q(title__icontains=q)|Q(description__icontains=q)
        code=q.upper().removeprefix("INC-")
        if code.isdecimal() and len(code)<=18:
            condition |= Q(pk=int(code))
        qs=qs.filter(condition)
    for key in ("status","priority","category"):
        value=request.GET.get(key)
        if value and (key!="category" or (value.isascii() and value.isdecimal() and len(value)<=18)):
            qs=qs.filter(**{key:value})
    for key,lookup in [("from","created_at__gte"),("to","created_at__lt")]:
        from django.utils.dateparse import parse_date
        try:
            value=parse_date(request.GET.get(key,""))
        except ValueError:
            value=None
        if value:
            try:
                day = value + timedelta(days=1) if key=="to" else value
                bound = timezone.make_aware(datetime.combine(day,time.min))
                qs=qs.filter(**{lookup:bound})
            except (OverflowError,ValueError):
                pass
    return qs.order_by(Case(When(priority="critical",then=Value(0)),When(priority="high",then=Value(1)),When(priority="medium",then=Value(2)),default=Value(3),output_field=IntegerField()),"-created_at")
def page(request,qs,title,**extra):
    from .models import Category
    return render(request,"tickets.html",{"title":title,"rows":filtered(request,qs),"categories":Category.objects.all(),"statuses":Ticket.Status.choices,"priorities":Ticket.Priority.choices,**extra})
@login_required
def home(request):
    qs=visible(request.user)
    stats=[(label,qs.filter(status=key).count()) for key,label in Ticket.Status.choices]
    return render(request,"home.html",{"stats":stats,"rows":qs[:8]})
@login_required
def users(request):
    require_admin(request.user)
    return render(request,"users.html",{"accounts":User.objects.order_by("username")})
@login_required
def user_edit(request,pk=None):
    require_admin(request.user)
    obj=get_object_or_404(User,pk=pk) if pk else None
    if obj and (obj.is_superuser or obj==request.user):
        raise PermissionDenied
    original_role=obj.role if obj else None
    form=AccountForm(request.POST if request.method=="POST" else None,instance=obj)
    if request.method=="POST" and form.is_valid():
        if obj and original_role==User.Role.TECH and form.cleaned_data["role"]!=User.Role.TECH and obj.assigned.exclude(status="done").exists():
            form.add_error("role","Reasigne sus tickets activos primero.")
        else:
            form.save()
            messages.success(request,"Usuario guardado.")
            return redirect("users")
    return render(request,"form.html",{"form":form,"title":"Editar usuario" if pk else "Nuevo usuario"})
@login_required
@require_POST
def user_toggle(request,pk):
    require_admin(request.user)
    user=get_object_or_404(User,pk=pk)
    if user==request.user or user.is_superuser:
        raise PermissionDenied
    if user.is_active and user.assigned.exclude(status="done").exists():
        messages.error(request,"Reasigne las incidencias pendientes antes de desactivar.")
    else:
        user.is_active=not user.is_active
        user.save(update_fields=["is_active"])
        messages.success(request,"Estado de usuario actualizado.")
    return redirect("users")
@login_required
def tickets(request):
    return page(request,visible(request.user),"Incidencias")
@login_required
def ticket_new(request):
    form=TicketForm(request.POST if request.method=="POST" else None,request.FILES if request.method=="POST" else None)
    if request.method=="POST" and form.is_valid():
        with transaction.atomic():
            ticket=form.save(commit=False)
            ticket.requester=request.user
            ticket.priority=ticket.urgency
            ticket.save()
            event(request.user,ticket,"Incidencia registrada.",current=ticket.status)
        messages.success(request,"Incidencia registrada correctamente.")
        return redirect("detail",pk=ticket.pk)
    return render(request,"form.html",{"form":form,"title":"Nueva incidencia"})
def can_edit(user,t):
    return t.status=="open" and not t.technician_id and (admin(user) or t.requester_id==user.pk)
@login_required
def ticket_edit(request,pk):
    t=get_object_or_404(visible(request.user),pk=pk)
    if not can_edit(request.user,t):
        raise PermissionDenied
    if request.method=="POST":
        with transaction.atomic():
            t=get_object_or_404(Ticket.objects.select_for_update(),pk=pk)
            if not can_edit(request.user,t):
                raise PermissionDenied
            old=t.attachment
            form=TicketForm(request.POST,request.FILES,instance=t)
            if form.is_valid():
                obj=form.save(commit=False)
                obj.priority=obj.urgency
                obj.save()
                if old and old.name!=obj.attachment.name:
                    transaction.on_commit(lambda: old.delete(save=False))
                event(request.user,obj,"Datos de incidencia actualizados.")
                messages.success(request,"Cambios guardados.")
                return redirect("detail",pk=pk)
    else:
        form=TicketForm(instance=t)
    return render(request,"form.html",{"form":form,"title":"Editar incidencia"})
@login_required
@require_POST
def ticket_delete(request,pk):
    with transaction.atomic():
        t=get_object_or_404(Ticket.objects.select_for_update(),pk=pk)
        if not can_edit(request.user,t):
            raise PermissionDenied
        attachment=t.attachment
        t.delete()
        if attachment:
            transaction.on_commit(lambda: attachment.delete(save=False))
    messages.success(request,"Incidencia eliminada.")
    return redirect("tickets")
@login_required
def evidence(request,pk):
    t=get_object_or_404(visible(request.user),pk=pk)
    if not t.attachment:
        raise Http404
    try:
        return FileResponse(t.attachment.open("rb"),as_attachment=True,filename=t.attachment.name.split("/")[-1])
    except FileNotFoundError:
        raise Http404
@login_required
def detail(request,pk):
    t=get_object_or_404(visible(request.user),pk=pk)
    can_assign=admin(request.user) and t.status!="done"
    can_progress=t.technician_id is not None and (admin(request.user) or t.technician_id==request.user.pk) and t.status!="done"
    can_comment=admin(request.user) or request.user.pk in (t.requester_id,t.technician_id)
    af=AssignForm(initial={"technician":t.technician,"priority":t.priority})
    sf=StatusForm(ticket=t)
    cf=CommentForm()
    if request.method=="POST":
        action=request.POST.get("action")
        try:
            with transaction.atomic():
                t=get_object_or_404(Ticket.objects.select_for_update(),pk=pk)
                if action=="assign" and admin(request.user) and t.status!="done":
                    af=AssignForm(request.POST)
                    if af.is_valid():
                        old_tech_id=t.technician_id
                        t.technician=af.cleaned_data["technician"]
                        if old_tech_id and old_tech_id!=t.technician_id:
                            Notification.objects.filter(user_id=old_tech_id,ticket=t).delete()
                        t.priority=af.cleaned_data["priority"]
                        t.save()
                        event(request.user,t,f"Asignada a {t.technician}. Prioridad: {t.get_priority_display()}.")
                        notify(t.requester,t,f"{t.code} fue asignada a {t.technician}.")
                        notify(t.technician,t,f"Nueva asignación: {t.code}.")
                        messages.success(request,"Asignación guardada.")
                        return redirect("detail",pk=pk)
                elif action=="status" and t.status!="done" and t.technician_id and (admin(request.user) or t.technician_id==request.user.pk):
                    sf=StatusForm(request.POST,ticket=t)
                    if sf.is_valid():
                        previous=t.status
                        change_state(t,sf.cleaned_data["status"],sf.cleaned_data["solution"])
                        t.save()
                        event(request.user,t,f"Estado actualizado a {t.get_status_display()}.",previous,t.status)
                        if t.status=="done":
                            notify(t.requester,t,f"{t.code} fue resuelta.")
                        else:
                            notify(t.requester,t,f"{t.code}: {t.get_status_display()}.")
                        messages.success(request,"Estado actualizado.")
                        return redirect("detail",pk=pk)
                elif action=="comment" and (admin(request.user) or request.user.pk in (t.requester_id,t.technician_id)):
                    cf=CommentForm(request.POST)
                    if cf.is_valid():
                        event(request.user,t,cf.cleaned_data["comment"])
                        messages.success(request,"Comentario agregado.")
                        return redirect("detail",pk=pk)
                else:
                    raise PermissionDenied
        except ValidationError as exc:
            sf.add_error(None,exc)
    return render(request,"detail.html",{"t":t,"af":af,"sf":sf,"cf":cf,"can_assign":can_assign,"can_progress":can_progress,"can_comment":can_comment,"can_edit":can_edit(request.user,t)})
@login_required
def assignments(request):
    if not staff(request.user):
        raise PermissionDenied
    return page(request,visible(request.user).exclude(status="done"),"Asignaciones")
@login_required
def tracking(request):
    return page(request,visible(request.user).exclude(status="done"),"Seguimiento")
@login_required
def history(request):
    qs=visible(request.user)
    rows=filtered(request,qs)
    done=[t for t in rows if t.closed_at]
    average=round(sum((t.closed_at-t.created_at).total_seconds()/3600 for t in done)/len(done),2) if done else 0
    from django.db.models import Count
    departments=rows.order_by().values("requester__department").annotate(total=Count("id")).order_by("-total")
    return page(request,qs,"Historial y reportes",report=admin(request.user),total=rows.count(),resolved=len(done),average=average,departments=departments)
@login_required
def export(request,fmt):
    require_admin(request.user)
    strategies={"pdf":PdfStrategy(),"xlsx":ExcelStrategy()}
    if fmt not in strategies:
        raise Http404
    return ReportGenerator(strategies[fmt]).export(filtered(request,visible(request.user)))
@login_required
def notifications(request):
    qs=Notification.objects.filter(user=request.user)
    if request.method=="POST":
        qs.update(read=True)
        return redirect("notifications")
    return render(request,"notifications.html",{"rows":qs.filter(ticket__in=visible(request.user))})

@login_required
@require_POST
def notification_open(request,pk):
    n=get_object_or_404(Notification,user=request.user,pk=pk,ticket__in=visible(request.user))
    n.read=True
    n.save(update_fields=["read"])
    return redirect("detail",pk=n.ticket_id)

