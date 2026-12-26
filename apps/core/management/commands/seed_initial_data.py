from datetime import timedelta

from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.categories.models import Category
from apps.priorities.models import Priority
from apps.tickets.models import Comment, Ticket, TicketStatus
from config.environment import Environment


class InitialDataSeeder:
    """Crea los grupos de roles, las cuentas, los catálogos y los tickets iniciales sin duplicar las que ya existen."""

    DEFAULT_CATEGORIES = (
        ("Equipos", "Computadoras, monitores, teclados y otros equipos de trabajo."),
        ("Redes e internet", "Conexión a internet, red inalámbrica y red interna."),
        ("Software", "Instalación, actualización y fallas de programas."),
        ("Accesos y cuentas", "Contraseñas, permisos y acceso a sistemas."),
        ("Impresoras", "Impresión, escaneo y consumibles."),
        ("Correo electrónico", "Envío, recepción y configuración del correo electrónico."),
    )

    DEFAULT_PRIORITIES = (
        ("Baja", "No impide trabajar."),
        ("Media", "Dificulta el trabajo, pero existe una alternativa."),
        ("Alta", "Impide el trabajo de una persona."),
        ("Crítica", "Detiene el trabajo de un área completa."),
    )
    # Título, descripción, categoría, prioridad, estado, horas desde su creación, horas de resolución y comentario
    DEMO_TICKETS = (
        ("La impresora no responde", "La impresora de la oficina no imprime desde esta mañana.",
         "Impresoras", "Media", TicketStatus.OPEN, 3, None, None),
        ("Solicito acceso al sistema contable", "Necesito permisos para registrar facturas.",
         "Accesos y cuentas", "Baja", TicketStatus.OPEN, 20, None, None),
        ("Sin conexión a internet", "Mi computadora no se conecta a la red inalámbrica.",
         "Redes e internet", "Alta", TicketStatus.IN_PROGRESS, 6, None, "Estoy revisando el punto de acceso."),
        ("El correo no envía mensajes", "Los mensajes quedan en la bandeja de salida.",
         "Correo electrónico", "Alta", TicketStatus.RESOLVED, 50, 5, "Corregí la configuración de la cuenta."),
        ("La computadora no enciende", "El equipo no enciende al presionar el botón.",
         "Equipos", "Crítica", TicketStatus.CLOSED, 96, 3, "Reemplacé la fuente de poder."),
        ("Error al abrir la hoja de cálculo", "El programa se cierra al abrir cualquier archivo.",
         "Software", "Media", TicketStatus.CLOSED, 120, 30, "Reinstalé el programa."),
    )

    def __init__(self, environment, output):
        self.env = environment
        self.output = output

    def run(self):
        """Ejecuta la carga completa dentro de una transacción."""
        with transaction.atomic():
            Role.ensure_groups()
            supervisor = self.seed_supervisor()
            if self.env.get_bool("SEED_DEMO_USERS", False):
                self.seed_demo_users()
            self.seed_catalog(Category, self.DEFAULT_CATEGORIES, supervisor)
            self.seed_catalog(Priority, self.DEFAULT_PRIORITIES, supervisor)
            if self.env.get_bool("SEED_DEMO_USERS", False):
                self.seed_demo_tickets()

    def seed_supervisor(self):
        """Crea la cuenta del supervisor principal si no existe."""
        email = self.env.get_str("SUPERVISOR_EMAIL").lower()
        password = self.env.get_str("SUPERVISOR_PASSWORD")
        if not email or not password:
            self.output("No se creó el supervisor: faltan SUPERVISOR_EMAIL o SUPERVISOR_PASSWORD.")
            return None
        existing = User.objects.filter(email=email).first()
        if existing:
            self.output(f"El supervisor {email} ya existe.")
            return existing
        self.ensure_strong_password(password, "SUPERVISOR_PASSWORD")
        supervisor = User.objects.create_superuser(
            username=self.env.get_str("SUPERVISOR_USERNAME", "supervisor"),
            email=email,
            password=password,
            first_name=self.env.get_str("SUPERVISOR_FIRST_NAME", "Supervisor"),
            last_name=self.env.get_str("SUPERVISOR_LAST_NAME", "General"),
        )
        self.output(f"Supervisor creado: {email}.")
        return supervisor

    def seed_demo_users(self):
        """Crea una cuenta de técnico y otra de usuario para pruebas."""
        password = self.env.get_str("DEMO_USERS_PASSWORD")
        if not password:
            self.output("No se crearon cuentas de prueba: falta DEMO_USERS_PASSWORD.")
            return
        self.ensure_strong_password(password, "DEMO_USERS_PASSWORD")
        accounts = (
            ("tecnico", self.env.get_str("DEMO_TECHNICIAN_EMAIL").lower(), "Técnica", "De Soporte", Role.TECHNICIAN),
            ("usuario", self.env.get_str("DEMO_USER_EMAIL").lower(), "Usuario", "De Prueba", Role.USER),
        )
        for username, email, first_name, last_name, role in accounts:
            if not email:
                self.output(f"No se creó la cuenta de prueba de {role.label.lower()}: falta su correo electrónico.")
                continue
            if User.objects.filter(email=email).exists():
                continue
            User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role=role,
            )
            self.output(f"Cuenta de prueba creada: {email}.")

    def ensure_strong_password(self, password, variable):
        """Detiene la carga si la contraseña definida en el entorno es débil."""
        try:
            password_validation.validate_password(password)
        except ValidationError as error:
            raise CommandError(f"La contraseña de {variable} no es segura: {' '.join(error.messages)}")

    def seed_catalog(self, model, items, author):
        """Crea los registros base de un catálogo si todavía no existen."""
        for name, description in items:
            _, created = model.objects.get_or_create(
                name__iexact=name,
                defaults={"name": name, "description": description, "created_by": author, "updated_by": author},
            )
            if created:
                self.output(f"{model._meta.verbose_name.capitalize()} creada: {name}.")

    def seed_demo_tickets(self):
        """Crea tickets ficticios en todos los estados si todavía no hay ninguno."""
        requester = self.find_demo_account("DEMO_USER_EMAIL", Role.USER)
        technician = self.find_demo_account("DEMO_TECHNICIAN_EMAIL", Role.TECHNICIAN)
        if Ticket.objects.exists() or not requester or not technician:
            return
        now = timezone.now()
        for title, description, category, priority, status, age, resolution, comment in self.DEMO_TICKETS:
            created_at = now - timedelta(hours=age)
            resolved_at = created_at + timedelta(hours=resolution) if resolution else None
            closed_at = resolved_at + timedelta(hours=1) if status == TicketStatus.CLOSED else None
            ticket = Ticket.objects.create(
                title=title,
                description=description,
                category=Category.objects.get(name__iexact=category),
                priority=Priority.objects.get(name__iexact=priority),
                status=status,
                requester=requester,
                assigned_to=None if status == TicketStatus.OPEN else technician,
                resolved_at=resolved_at,
                closed_at=closed_at,
            )
            updated_at = closed_at or resolved_at or created_at
            Ticket.objects.filter(pk=ticket.pk).update(created_at=created_at, updated_at=updated_at)
            if comment:
                note = Comment.objects.create(ticket=ticket, author=technician, body=comment)
                Comment.objects.filter(pk=note.pk).update(created_at=resolved_at or created_at + timedelta(hours=1))
        self.output(f"Tickets de prueba creados: {len(self.DEMO_TICKETS)}.")

    def find_demo_account(self, variable, role):
        """Devuelve la cuenta de prueba activa que tiene el rol indicado, o None."""
        account = User.objects.filter(email=self.env.get_str(variable).lower(), is_active=True).first()
        return account if account and account.role == role else None


class Command(BaseCommand):
    """Carga el supervisor principal, los datos de prueba y los catálogos base."""

    help = "Carga el supervisor principal, los datos de prueba y los catálogos base."

    def handle(self, *args, **options):
        InitialDataSeeder(Environment(), self.stdout.write).run()
        self.stdout.write(self.style.SUCCESS("Datos iniciales listos."))
