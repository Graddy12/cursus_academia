"""
classes/views.py — Vues pour la gestion des classes.
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.db import models
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from .models import Classroom, Module, Resource, Attendance, Announcement, Topic, Post
from apps.academic.models import Semester, GradingSheet

@login_required
def forum_list(request, pk):
    """Liste des sujets de discussion pour une classe."""
    classroom = get_object_or_404(Classroom, pk=pk)
    if not classroom.teacher == request.user and not classroom.students.filter(id=request.user.id).exists() and not classroom.co_teachers.filter(id=request.user.id).exists():
        messages.error(request, "Accès refusé.")
        return redirect('core:dashboard')
    
    topics = classroom.topics.all().annotate(replies_count=models.Count('posts'))
    return render(request, 'classes/forum/forum_list.html', {'classroom': classroom, 'topics': topics})

@login_required
def topic_detail(request, topic_id):
    """Détail d'un sujet et ses messages."""
    topic = get_object_or_404(Topic, pk=topic_id)
    classroom = topic.classroom
    if not classroom.teacher == request.user and not classroom.students.filter(id=request.user.id).exists() and not classroom.co_teachers.filter(id=request.user.id).exists():
        messages.error(request, "Accès refusé.")
        return redirect('core:dashboard')
    
    posts = topic.posts.all().select_related('author')
    return render(request, 'classes/forum/topic_detail.html', {'topic': topic, 'posts': posts})

@login_required
def create_topic(request, pk):
    """Créer un nouveau sujet de discussion."""
    classroom = get_object_or_404(Classroom, pk=pk)
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        if title and content:
            topic = Topic.objects.create(classroom=classroom, title=title, author=request.user)
            Post.objects.create(topic=topic, author=request.user, content=content)
            messages.success(request, "Sujet de discussion créé.")
            return redirect('classes:topic_detail', topic_id=topic.pk)
    return render(request, 'classes/forum/create_topic.html', {'classroom': classroom})

@login_required
def add_post(request, topic_id):
    """Ajouter une réponse à un sujet."""
    topic = get_object_or_404(Topic, pk=topic_id)
    if request.method == 'POST' and not topic.is_closed:
        content = request.POST.get('content')
        if content:
            Post.objects.create(topic=topic, author=request.user, content=content)
            messages.success(request, "votre message a été publié.")
    return redirect('classes:topic_detail', topic_id=topic_id)

# Décorateurs de sécurité / Validation de rôle
def teacher_required(function):
    return user_passes_test(lambda u: u.is_authenticated and u.role == 'teacher')(function)

def student_required(function):
    return user_passes_test(lambda u: u.is_authenticated and u.role == 'student')(function)

@login_required
def class_list(request):
    """Liste les classes selon le rôle de l'utilisateur."""
    if request.user.role == 'teacher':
        classes = Classroom.objects.filter(teacher=request.user) | Classroom.objects.filter(co_teachers=request.user)
        classes = classes.distinct()
    else:
        classes = Classroom.objects.filter(students=request.user)
    
    return render(request, 'classes/class_list.html', {'classes': classes})

@login_required
@teacher_required
def class_create(request):
    """Création d'une classe par un professeur avec options académiques."""
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        academic_year = request.POST.get('academic_year', '')
        semester_id = request.POST.get('semester')
        syllabus = request.FILES.get('syllabus')

        if name:
            semester = Semester.objects.filter(id=semester_id).first() if semester_id else None
            classroom = Classroom.objects.create(
                name=name,
                description=description,
                teacher=request.user,
                academic_year=academic_year,
                semester=semester,
                syllabus=syllabus
            )
            messages.success(request, f"La classe '{classroom.name}' a été créée avec succès.")
            return redirect('classes:detail', pk=classroom.pk)
        else:
            messages.error(request, "Le nom de la classe est obligatoire.")
    
    semestres = Semester.objects.all()
    return render(request, 'classes/class_form.html', {'semestres': semestres})

@login_required
def class_detail(request, pk):
    """Voir le détail d'une classe (et le code pour le prof)."""
    classroom = get_object_or_404(Classroom, pk=pk)
    
    # Sécurisation : Seul le prof proprio, un co-prof ou un étudiant inscrit peut voir
    is_teacher = classroom.teacher == request.user or classroom.co_teachers.filter(id=request.user.id).exists()
    is_student = classroom.students.filter(id=request.user.id).exists()

    if not is_teacher and not is_student:
        messages.error(request, "Accès refusé.")
        return redirect('core:dashboard')
        
    modules = classroom.modules.all().prefetch_related('resources')
    announcements = classroom.announcements.all()
    
    context = {
        'classroom': classroom,
        'is_teacher': is_teacher,
        'modules': modules,
        'announcements': announcements,
        'students': classroom.students.all() if is_teacher else None,
        'co_teachers': classroom.co_teachers.all() if is_teacher else None,
    }
    return render(request, 'classes/class_detail.html', context)

@login_required
@teacher_required
def add_module(request, pk):
    """Ajouter un module à une classe."""
    classroom = get_object_or_404(Classroom, pk=pk, teacher=request.user)
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        order = request.POST.get('order', 0)
        file = request.FILES.get('file')
        if title:
            Module.objects.create(
                classroom=classroom, 
                title=title, 
                description=description, 
                order=order,
                file=file
            )
            messages.success(request, f"Le module '{title}' a été ajouté.")
        return redirect('classes:detail', pk=pk)
    return render(request, 'classes/modals/add_module.html', {'classroom': classroom})

@login_required
@teacher_required
def add_resource(request, module_id):
    """Ajouter une ressource à un module."""
    module = get_object_or_404(Module, pk=module_id, classroom__teacher=request.user)
    if request.method == 'POST':
        title = request.POST.get('title')
        res_type = request.POST.get('resource_type')
        url = request.POST.get('url', '')
        file = request.FILES.get('file')
        if title and res_type:
            Resource.objects.create(module=module, title=title, resource_type=res_type, url=url, file=file)
            messages.success(request, f"La ressource '{title}' a été ajoutée.")
        return redirect('classes:detail', pk=module.classroom.pk)
    return render(request, 'classes/modals/add_resource.html', {'module': module})

@login_required
@teacher_required
def export_gradebook(request, pk):
    """Exporter le carnet de notes en CSV."""
    import csv
    from django.http import HttpResponse
    from apps.assignments.models import Assignment, Submission, Grade
    
    classroom = get_object_or_404(Classroom, pk=pk, teacher=request.user)
    assignments = classroom.assignments.all()
    students = classroom.students.all()
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="gradebook_{classroom.name}.csv"'
    
    writer = csv.writer(response)
    header = ['Étudiant', 'Email'] + [a.title for a in assignments] + ['Moyenne']
    writer.writerow(header)
    
    for student in students:
        row = [student.get_full_name(), student.email]
        total_score = 0
        count = 0
        for a in assignments:
            submission = Submission.objects.filter(assignment=a, student=student, is_latest=True).first()
            score = ""
            if submission and hasattr(submission, 'evaluation'):
                score = submission.evaluation.score
                total_score += score
                count += 1
            row.append(score)
        
        avg = (total_score / count) if count > 0 else 0
        row.append(f"{avg:.2f}")
        writer.writerow(row)
        
    return response

@login_required
@teacher_required
def add_announcement(request, pk):
    """Créer une annonce pour la classe."""
    classroom = get_object_or_404(Classroom, pk=pk, teacher=request.user)
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        is_pinned = request.POST.get('is_pinned') == 'on'
        if title and content:
            Announcement.objects.create(classroom=classroom, author=request.user, title=title, content=content, is_pinned=is_pinned)
            messages.success(request, "Annonce publiée.")
        return redirect('classes:detail', pk=pk)
    return render(request, 'classes/announcement_form.html', {'classroom': classroom})

@login_required
@teacher_required
def take_attendance(request, pk):
    """Marquer les présences pour une séance."""
    classroom = get_object_or_404(Classroom, pk=pk, teacher=request.user)
    if request.method == 'POST':
        present_student_ids = request.POST.getlist('students')
        notes = request.POST.get('notes', '')
        
        attendance = Attendance.objects.create(classroom=classroom, notes=notes)
        attendance.students_present.set(present_student_ids)
        
        messages.success(request, f"La feuille de présence du {attendance.date} a été enregistrée.")
        return redirect('classes:detail', pk=pk)
        
    return render(request, 'classes/attendance_form.html', {'classroom': classroom})

@login_required
@student_required
def class_join(request):
    """Rejoindre une classe via un code."""
    if request.method == 'POST':
        code = request.POST.get('code', '').strip().upper()
        classroom = Classroom.objects.filter(invitation_code=code, is_active=True).first()
        
        if classroom:
            if classroom.students.filter(id=request.user.id).exists():
                messages.warning(request, "Vous êtes déjà membre de cette classe.")
            else:
                classroom.students.add(request.user)
                messages.success(request, f"Vous avez rejoint la classe '{classroom.name}'.")
            return redirect('classes:detail', pk=classroom.pk)
        else:
            messages.error(request, "Code d'invitation invalide ou classe inactive.")
            
    return render(request, 'classes/class_join.html')

@login_required
@teacher_required
def regenerate_code(request, pk):
    """Génère un nouveau code d'invitation pour la classe."""
    classroom = get_object_or_404(Classroom, pk=pk, teacher=request.user)
    import string
    import random
    new_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    classroom.invitation_code = new_code
    classroom.save()
    messages.success(request, f"Le code d'invitation a été régénéré : {new_code}")
    return redirect('classes:detail', pk=pk)

@login_required
@teacher_required
def archive_class(request, pk):
    """Archive une classe (la rend inactive)."""
    classroom = get_object_or_404(Classroom, pk=pk, teacher=request.user)
    classroom.is_active = not classroom.is_active
    classroom.save()
    status = "archivée" if not classroom.is_active else "réactivée"
    messages.success(request, f"La classe '{classroom.name}' a été {status}.")
    return redirect('classes:detail', pk=pk)

@login_required
@teacher_required
def delete_class(request, pk):
    """Supprime définitivement une classe."""
    classroom = get_object_or_404(Classroom, pk=pk, teacher=request.user)
    if request.method == 'POST':
        name = classroom.name
        # classroom.delete() # On pourrait aussi simplement l'archiver par sécurité
        classroom.delete()
        messages.success(request, f"La classe '{name}' a été supprimée.")
        return redirect('classes:class_list')
    return redirect('classes:detail', pk=pk)

@login_required
@student_required
def class_leave(request, pk):
    """Quitter une classe."""
    classroom = get_object_or_404(Classroom, pk=pk)
    if classroom.students.filter(id=request.user.id).exists():
        classroom.students.remove(request.user)
        messages.info(request, f"Vous avez quitté la classe '{classroom.name}'.")
    else:
        messages.error(request, "Vous n'êtes pas membre de cette classe.")
    return redirect('core:dashboard')

@login_required
@teacher_required
def submit_grading_sheet(request, pk):
    """Permet aux professeurs de soumettre leur fiche de cotation finale."""
    classroom = get_object_or_404(Classroom, pk=pk, teacher=request.user)
    
    if request.method == 'POST':
        file = request.FILES.get('grading_sheet')
        if not file:
            messages.error(request, "Veuillez sélectionner un fichier (Excel ou PDF).")
            return redirect('classes:detail', pk=pk)
            
        # Créer la fiche de cotation
        GradingSheet.objects.create(
            teacher=request.user,
            classroom=classroom,
            semester=classroom.semester,
            file=file,
            status='submitted'
        )
        
        messages.success(request, "Votre fiche de cotation a été soumise avec succès à l'administration.")
        return redirect('classes:detail', pk=pk)
        
    return redirect('classes:detail', pk=pk)
