"""
projects/models.py — Gestion collaborative des projets étudiants.
"""
import os
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import ValidationError
from apps.core.models import BaseModel

def validate_is_zip(value):
    ext = os.path.splitext(value.name)[1]
    if ext.lower() != '.zip':
        raise ValidationError(_("Seuls les fichiers .zip sont autorisés."))

def project_file_path(instance, filename):
    # Sécurisation du chemin : projects/user_id/project_id/filename
    return f'projects/{instance.author.id}/{instance.id}/{filename}'

class Project(BaseModel):
    VISIBILITY = [
        ('public', _('Public (visible par tous)')),
        ('private', _('Privé (auteur uniquement)')),
    ]

    title = models.CharField(max_length=255, verbose_name=_("Titre du projet"))
    description = models.TextField(verbose_name=_("Description"))
    language = models.CharField(max_length=100, verbose_name=_("Langage de programmation"), null=True, blank=True)
    
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='student_projects',
        limit_choices_to={'role': 'student'},
        verbose_name=_("Auteur"),
        null=True, blank=True
    )
    
    file = models.FileField(
        upload_to=project_file_path,
        validators=[validate_is_zip],
        verbose_name=_("Archive du projet (ZIP)"),
        null=True, blank=True
    )
    
    visibility = models.CharField(
        max_length=10,
        choices=VISIBILITY,
        default='public',
        verbose_name=_("Visibilité")
    )

    class Meta:
        verbose_name = _("Projet")
        verbose_name_plural = _("Projets")
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.language})"

    @property
    def likes_count(self):
        return self.likes.count()

class Like(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='project_likes')
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='likes')

    class Meta:
        unique_together = ('user', 'project')
        verbose_name = _("Mention J'aime")
        verbose_name_plural = _("Mentions J'aime")

class ProjectComment(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='comments', verbose_name=_("Projet"))
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='project_comments', verbose_name=_("Auteur"))
    content = models.TextField(verbose_name=_("Commentaire"))

    class Meta:
        verbose_name = _("Commentaire sur projet")
        verbose_name_plural = _("Commentaires sur projets")
        ordering = ['created_at']

    def __str__(self):
        return f"Commentaire de {self.author} sur {self.project}"
