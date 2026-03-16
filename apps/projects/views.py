"""
projects/views.py — Logique de partage et collaboration.
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import FileResponse, HttpResponseForbidden
from django.core.exceptions import PermissionDenied
from .models import Project, Like, ProjectComment

@login_required
def project_like(request, project_id):
    """Bascule la mention J'aime pour un projet."""
    project = get_object_or_404(Project, pk=project_id)
    like, created = Like.objects.get_or_create(user=request.user, project=project)
    
    if not created:
        like.delete()
        
    # Redirection vers la page précédente
    return redirect(request.META.get('HTTP_REFERER', 'projects:project_list'))

@login_required
def project_list(request):
    """Liste des projets publics avec recherche."""
    query = request.GET.get('q', '')
    language_filter = request.GET.get('lang', '')
    
    # Projets publics + Les miens (même si privés)
    projects = Project.objects.filter(
        Q(visibility='public') | Q(author=request.user)
    )
    
    if query:
        projects = projects.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        )
    
    if language_filter:
        projects = projects.filter(language__iexact=language_filter)

    # Pagination (6 projets par page)
    paginator = Paginator(projects, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Annotation pour savoir si l'utilisateur actuel a aimé
    for p in page_obj:
        p.is_liked = p.likes.filter(user=request.user).exists()

    return render(request, 'projects/project_list.html', {
        'projects': page_obj,
        'query': query,
        'lang': language_filter,
        'languages': ['Python', 'Java', 'C++', 'JavaScript', 'PHP', 'C#', 'Dart'],
    })

@login_required
def project_create(request):
    """Espace de création pour les étudiants."""
    if request.user.role != 'student' and not request.user.is_staff:
        messages.error(request, "Seuls les étudiants peuvent soumettre des projets.")
        return redirect('projects:project_list')

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        language = request.POST.get('language')
        visibility = request.POST.get('visibility')
        file = request.FILES.get('file')

        if title and file:
            project = Project.objects.create(
                title=title,
                description=description,
                language=language,
                visibility=visibility,
                author=request.user,
                file=file
            )
            messages.success(request, f"Projet '{title}' publié avec succès.")
            return redirect('projects:project_list')
        else:
            messages.error(request, "Veuillez remplir tous les champs obligatoires.")

    return render(request, 'projects/project_form.html')

@login_required
def project_download(request, project_id):
    """Accès sécurisé au téléchargement du ZIP."""
    project = get_object_or_404(Project, pk=project_id)
    
    # Sécurité : Si privé, seul l'auteur ou un prof peut télécharger
    is_author = (project.author == request.user)
    is_teacher = (request.user.role == 'teacher')
    
    if project.visibility == 'private' and not (is_author or is_teacher):
        raise PermissionDenied("Ce projet est privé.")
    
    return FileResponse(project.file.open(), as_attachment=True, filename=f"{project.title}.zip")

@login_required
def project_detail(request, project_id):
    """Détails d'un projet."""
    project = get_object_or_404(Project, pk=project_id)
    
    if project.visibility == 'private' and project.author != request.user and request.user.role != 'teacher':
        raise PermissionDenied("Ce projet est privé.")
    
    project.is_liked = project.likes.filter(user=request.user).exists()
    comments = project.comments.select_related('author').all()
        
    return render(request, 'projects/project_detail.html', {'project': project, 'comments': comments})

@login_required
def project_comment(request, project_id):
    """Ajouter un commentaire à un projet."""
    project = get_object_or_404(Project, pk=project_id)
    
    # Vérification de visibilité similaire à project_detail
    if project.visibility == 'private' and project.author != request.user and request.user.role != 'teacher':
        raise PermissionDenied("Ce projet est privé.")
        
    if request.method == 'POST':
        content = request.POST.get('content')
        if content:
            ProjectComment.objects.create(
                project=project,
                author=request.user,
                content=content
            )
            messages.success(request, "Votre commentaire a été publié.")
            
    return redirect('projects:detail', project_id=project.id)
