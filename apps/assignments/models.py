"""
assignments/models.py — Gestion experte des Travaux Pratiques (TP).
"""
import os
from django.db import models
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from apps.core.models import BaseModel

def validate_file_size(value):
    """Limite la taille du fichier à 150 Mo."""
    filesize = value.size
    if filesize > 150 * 1024 * 1024:
        raise ValidationError(_("La taille maximale du fichier est de 150 Mo."))

def assignment_file_path(instance, filename):
    """Chemin de stockage sécurisé pour les énoncés de TP."""
    return f"assignments/enonces/class_{instance.classroom.id}/{filename}"

def submission_file_path(instance, filename):
    """Chemin de stockage sécurisé pour les rendus étudiants."""
    return f"assignments/submissions/tp_{instance.assignment.id}/user_{instance.student.id}/{filename}"

class Assignment(BaseModel):
    """
    Travail Pratique créé par un professeur pour une classe spécifique.
    """
    title = models.CharField(max_length=300, verbose_name=_("Titre du TP"))
    description = models.TextField(verbose_name=_("Énoncé / Instructions"))
    
    classroom = models.ForeignKey(
        'classes.Classroom',
        on_delete=models.CASCADE,
        related_name='assignments',
        null=True,
        blank=True,
        verbose_name=_("Classe assignée")
    )
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_tps',
        limit_choices_to={'role': 'teacher'},
        null=True,
        blank=True,
        verbose_name=_("Professeur")
    )
    
    deadline = models.DateTimeField(verbose_name=_("Date limite de rendu"))
    
    attachment = models.FileField(
        upload_to=assignment_file_path,
        null=True,
        blank=True,
        validators=[validate_file_size],
        verbose_name=_("Fichier joint (PDF/Doc)")
    )
    
    max_grade = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=20.00,
        verbose_name=_("Note maximale")
    )

    MAX_ATTEMPTS_CHOICES = [(1, '1'), (2, '2'), (3, '3'), (0, 'Ilimité')]
    ASSIGNMENT_TYPES = [('individual', 'Individuel'), ('group', 'Groupe')]

    assignment_type = models.CharField(max_length=15, choices=ASSIGNMENT_TYPES, default='individual', verbose_name=_("Type de devoir"))
    max_attempts = models.PositiveIntegerField(default=1, choices=MAX_ATTEMPTS_CHOICES, verbose_name=_("Tentatives autorisées"))
    allow_late_submissions = models.BooleanField(default=False, verbose_name=_("Autoriser les retards"))
    grading_rubric = models.TextField(blank=True, verbose_name=_("Rubrique d'évaluation (critères)"))
    late_penalty_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, verbose_name=_("Pénalité de retard (%)"))

    class Meta:
        verbose_name = _("Travail Pratique")
        verbose_name_plural = _("Travaux Pratiques")
        ordering = ['deadline']

    def __str__(self):
        return f"{self.title} - {self.classroom.name}"

    def is_late(self):
        from django.utils import timezone
        return timezone.now() > self.deadline

class Submission(BaseModel):
    """
    Rendu d'un étudiant pour un TP. Un étudiant peut avoir un historique s'il modifie son rendu.
    """
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions',
        verbose_name=_("TP associé")
    )
    
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tp_submissions',
        limit_choices_to={'role': 'student'},
        null=True,
        blank=True,
        verbose_name=_("Étudiant")
    )
    
    file = models.FileField(
        upload_to=submission_file_path,
        validators=[validate_file_size],
        verbose_name=_("Fichier rendu")
    )
    
    comment = models.TextField(blank=True, verbose_name=_("Note de l'étudiant"))
    
    is_latest = models.BooleanField(
        default=True, 
        verbose_name=_("Dernière version")
    )

    class Meta:
        verbose_name = _("Soumission")
        verbose_name_plural = _("Soumissions")
        ordering = ['-created_at']

    def __str__(self):
        return f"Rendu {self.student.get_full_name()} - {self.assignment.title}"

    def clean(self):
        """Validation : interdiction de soumettre après la deadline."""
        from django.utils import timezone
        if timezone.now() > self.assignment.deadline:
            raise ValidationError(_("La date limite est dépassée. Soumission impossible."))

class Grade(BaseModel):
    """
    Évaluation d'une soumission par le professeur.
    """
    submission = models.OneToOneField(
        Submission,
        on_delete=models.CASCADE,
        related_name='evaluation',
        verbose_name=_("Soumission")
    )
    
    graded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='evaluated_tps',
        limit_choices_to={'role': 'teacher'},
        null=True,
        blank=True,
        verbose_name=_("Correcteur")
    )
    
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name=_("Note")
    )
    
    feedback = models.TextField(blank=True, verbose_name=_("Commentaire / Feedback"))

    class Meta:
        verbose_name = _("Note")
        verbose_name_plural = _("Notes")

    def __str__(self):
        return f"Note {self.score}/{self.submission.assignment.max_grade} pour {self.submission.student}"

    def clean(self):
        """Validation : la note ne peut pas dépasser la note maximale du TP."""
        if self.score > self.submission.assignment.max_grade:
            raise ValidationError(_("La note ne peut pas être supérieure à la note maximale définie."))
