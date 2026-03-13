"""
classes/models.py — Gestion des classes et des invitations.
"""
import string
import random
from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models import BaseModel
from django.conf import settings

def generate_invitation_code(length=8):
    """Génère un code alphanumérique aléatoire unique."""
    characters = string.ascii_uppercase + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

class Classroom(BaseModel):
    """
    Représente une classe créée par un professeur.
    """
    name = models.CharField(max_length=200, verbose_name=_("Nom de la classe"))
    description = models.TextField(blank=True, verbose_name=_("Description"))
    
    # Nouvelles métadonnées académiques
    academic_year = models.CharField(max_length=20, blank=True, verbose_name=_("Année Académique"), help_text="Ex: 2024-2025")
    semester = models.ForeignKey(
        'academic.Semester',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_("Semestre")
    )
    syllabus = models.FileField(upload_to='syllabuses/', null=True, blank=True, verbose_name=_("Syllabus / Plan de cours"))
    
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='managed_classes',
        limit_choices_to={'role': 'teacher'},
        verbose_name=_("Professeur Principal")
    )

    co_teachers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='co_managed_classes',
        blank=True,
        limit_choices_to={'role': 'teacher'},
        verbose_name=_("Co-enseignants")
    )
    
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='enrolled_classes',
        blank=True,
        limit_choices_to={'role': 'student'},
        verbose_name=_("Étudiants")
    )
    
    invitation_code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name=_("Code d'invitation")
    )
    
    is_active = models.BooleanField(default=True, verbose_name=_("Active"))

    class Meta:
        verbose_name = _("Classe")
        verbose_name_plural = _("Classes")
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.invitation_code:
            self.invitation_code = self.generate_unique_code()
        super().save(*args, **kwargs)

    def generate_unique_code(self):
        code = generate_invitation_code()
        while Classroom.objects.filter(invitation_code=code).exists():
            code = generate_invitation_code()
        return code

class Module(BaseModel):
    """Organisation du cours en chapitres ou modules."""
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='modules')
    title = models.CharField(max_length=200, verbose_name=_("Titre du module"))
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='modules/', null=True, blank=True, verbose_name=_("Support de cours (PDF/Word)"))
    order = models.PositiveIntegerField(default=0, verbose_name=_("Ordre d'affichage"))

    class Meta:
        ordering = ['order', 'created_at']
        verbose_name = _("Module")
        
    def __str__(self):
        return f"{self.classroom.name} - {self.title}"

class Resource(BaseModel):
    """Documents, vidéos et liens pédagogiques."""
    RESOURCE_TYPES = [
        ('pdf', _('Document PDF')),
        ('video', _('Lien Vidéo')),
        ('link', _('Lien externe')),
        ('file', _('Fichier divers')),
    ]
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='resources')
    title = models.CharField(max_length=200)
    resource_type = models.CharField(max_length=10, choices=RESOURCE_TYPES)
    file = models.FileField(upload_to='resources/', null=True, blank=True)
    url = models.URLField(blank=True, help_text="Pour les vidéos ou liens externes")
    description = models.TextField(blank=True)

    def __str__(self):
        return self.title

class Attendance(BaseModel):
    """Feuille de présence pour une séance de cours."""
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField(auto_now_add=True)
    students_present = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='attendances_present')
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Présences - {self.classroom.name} - {self.date}"

class Announcement(BaseModel):
    """Annonces publiques pour la classe."""
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='announcements')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    content = models.TextField()
    is_pinned = models.BooleanField(default=False)

    class Meta:
        ordering = ['-is_pinned', '-created_at']

    def __str__(self):
        return self.title

class Topic(BaseModel):
    """Sujet de discussion dans le forum de la classe."""
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='topics')
    title = models.CharField(max_length=200, verbose_name=_("Titre du sujet"))
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    is_closed = models.BooleanField(default=False)

    def __str__(self):
        return self.title

class Post(BaseModel):
    """Message dans un sujet de forum."""
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='posts')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Post by {self.author} on {self.topic}"

class Schedule(BaseModel):
    """Emploi du temps hebdomadaire pour une classe."""
    DAYS = [
        ('MON', _('Lundi')),
        ('TUE', _('Mardi')),
        ('WED', _('Mercredi')),
        ('THU', _('Jeudi')),
        ('FRI', _('Vendredi')),
        ('SAT', _('Samedi')),
        ('SUN', _('Dimanche')),
    ]
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='schedules')
    day = models.CharField(max_length=3, choices=DAYS, verbose_name=_("Jour"))
    start_time = models.TimeField(verbose_name=_("Heure de début"))
    end_time = models.TimeField(verbose_name=_("Heure de fin"))
    room = models.CharField(max_length=50, blank=True, verbose_name=_("Salle de cours"))
    subject_name = models.CharField(max_length=200, blank=True, verbose_name=_("Matière (si différente du nom de classe)"))

    class Meta:
        ordering = ['day', 'start_time']
        verbose_name = _("Emploi du temps")
        verbose_name_plural = _("Emplois du temps")

    def __str__(self):
        return f"{self.get_day_display()} - {self.classroom.name} ({self.start_time}-{self.end_time})"
