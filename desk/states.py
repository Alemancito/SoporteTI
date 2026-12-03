"""State: cada estado define las transiciones que acepta el contexto Ticket."""
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Ticket

class TicketState:
    allowed = ()
    def transition(self, ticket, target, solution=""):
        if target not in self.allowed:
            raise ValidationError("No se permite este cambio de estado.")
        if not ticket.technician_id:
            raise ValidationError("Asigne un técnico antes de avanzar.")
        if target == Ticket.Status.DONE:
            if not solution.strip():
                raise ValidationError("Registre la solución antes de cerrar.")
            ticket.solution = solution.strip()
            ticket.closed_at = timezone.now()
        ticket.status = target

class OpenState(TicketState):
    allowed = (Ticket.Status.WORK,)
class WorkState(TicketState):
    allowed = (Ticket.Status.WAIT, Ticket.Status.DONE)
class WaitState(TicketState):
    allowed = (Ticket.Status.WORK,)
class DoneState(TicketState):
    allowed = ()

STATES = {"open":OpenState(), "work":WorkState(), "wait":WaitState(), "done":DoneState()}
def change_state(ticket, target, solution=""):
    STATES[ticket.status].transition(ticket, target, solution)
