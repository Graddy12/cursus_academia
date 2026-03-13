"""
core/teacher_views.py — Views dédiées au dashboard professeur.
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Count
from django.core.paginator import Paginator
from apps.classes.models import Classroom
from apps.assignments.models import Assignment, Submission, Grade
from apps.exams.models import Exam, Question, ExamAttempt
from apps.projects.models import Project, Like


def teacher_required(function):
    """Décorateur : nécessite que l'utilisateur soit professeur."""
    return user_passes_test(
        lambda u: u.is_authenticated and u.role == 'teacher'
    )(function)


@login_required
@teacher_required
def teacher_dashboard(request):
    """
    Dashboard principal pour les professeurs.
    Affiche :
    - Classes actives
    - TP à corriger
    - Examens programmés
    - Statistiques rapides
    """
    teacher = request.user
    
    # Récupérer les données
    my_classes = Classroom.objects.filter(teacher=teacher, is_active=True)
    
    # TP à corriger (soumissions non notées)
    pending_submissions = Submission.objects.filter(
        assignment__classroom__teacher=teacher,
        is_latest=True,
        evaluation__isnull=True
    ).select_related('student', 'assignment')
    
    # Examens programmés
    upcoming_exams = Exam.objects.filter(
        created_by=teacher,
        is_published=True
    ).order_by('created_at')[:5]
    
    # Statistiques rapides
    total_students = sum([c.students.count() for c in my_classes])
    total_tps = Assignment.objects.filter(created_by=teacher).count()
    total_exams = Exam.objects.filter(created_by=teacher).count()
    
    context = {
        'my_classes': my_classes,
        'pending_submissions_count': pending_submissions.count(),
        'pending_submissions': pending_submissions[:5],
        'upcoming_exams': upcoming_exams,
        'total_students': total_students,
        'total_tps': total_tps,
        'total_exams': total_exams,
    }
    
    return render(request, 'teacher/dashboard.html', context)


@login_required
@teacher_required
def classes_management(request):
    """
    Vue de gestion des classes.
    Affiche toutes les classes du professeur avec statistiques.
    """
    teacher = request.user
    classes = Classroom.objects.filter(teacher=teacher).annotate(
        student_count=Count('students'),
        tp_count=Count('assignments'),
        exam_count=Count('exams')
    )
    
    context = {
        'classes': classes,
    }
    
    return render(request, 'teacher/classes_management.html', context)


@login_required
@teacher_required
def tp_management(request):
    """
    Vue de gestion des TP.
    Liste tous les TP avec leur état de correction.
    """
    teacher = request.user
    tps = Assignment.objects.filter(created_by=teacher).select_related(
        'classroom'
    ).prefetch_related('submissions')
    
    # Enrichir avec les statistiques
    tp_list = []
    for tp in tps:
        submissions = tp.submissions.filter(is_latest=True)
        graded = submissions.exclude(evaluation__isnull=True).count()
        total = submissions.count()
        
        tp_list.append({
            'tp': tp,
            'total_submissions': total,
            'graded_count': graded,
            'pending_count': total - graded,
        })
    
    # Pagination
    paginator = Paginator(tp_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'teacher/tp_management.html', context)


@login_required
@teacher_required
def exams_management(request):
    """
    Vue de gestion des évaluations.
    Liste toutes les évaluations avec les options de gestion.
    """
    teacher = request.user
    exams = Exam.objects.filter(created_by=teacher).annotate(
        attempt_count=Count('examattempt')
    ).order_by('-created_at')
    
    context = {
        'exams': exams,
    }
    
    return render(request, 'teacher/exams_management.html', context)


@login_required
@teacher_required
def projects_review(request):
    """
    Vue pour consulter et évaluer les projets étudiants.
    Permet aux professeurs de :
    - Voir les projets des étudiants
    - Laisser des étoiles
    - Laisser des commentaires
    """
    # Récupérer les projets des étudiants inscrits aux classes du professeur
    teacher = request.user
    class_ids = Classroom.objects.filter(teacher=teacher).values_list('id', flat=True)
    student_ids = Classroom.objects.filter(teacher=teacher).values_list(
        'students__id', flat=True
    )
    
    projects = Project.objects.filter(author_id__in=student_ids).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(projects, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Ajouter info sur les likes de l'utilisateur
    for project in page_obj:
        project.is_liked = project.likes.filter(user=request.user).exists()
    
    context = {
        'page_obj': page_obj,
    }
    
    return render(request, 'teacher/projects_review.html', context)


@login_required
@teacher_required
def submissions_to_grade(request):
    """
    Vue dédiée à la correction.
    Affiche uniquement les soumissions en attente de notation.
    """
    teacher = request.user
    
    pending = Submission.objects.filter(
        assignment__created_by=teacher,
        is_latest=True,
        evaluation__isnull=True
    ).select_related(
        'student', 'assignment__classroom'
    ).order_by('assignment__deadline', 'created_at')
    
    # Pagination
    paginator = Paginator(pending, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'total_pending': pending.count(),
    }
    
    return render(request, 'teacher/submissions_to_grade.html', context)


@login_required
@teacher_required
def exam_create_view(request, class_id):
    """
    Vue de création d'évaluation.
    Permet de créer une évaluation et ses questions avec programmation.
    """
    classroom = get_object_or_404(Classroom, pk=class_id, teacher=request.user)
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        total_duration = request.POST.get('total_duration')
        passing_score = request.POST.get('passing_score', 50)
        is_randomized = request.POST.get('is_randomized') == 'on'
        available_from = request.POST.get('available_from')
        available_until = request.POST.get('available_until')
        time_per_question = request.POST.get('time_per_question')
        
        if title and total_duration:
            exam = Exam.objects.create(
                title=title,
                description=description,
                classroom=classroom,
                created_by=request.user,
                total_duration=int(total_duration),
                passing_score=float(passing_score),
                is_randomized=is_randomized,
                available_from=available_from if available_from else None,
                available_until=available_until if available_until else None,
                time_per_question=int(time_per_question) if time_per_question else None,
                is_published=False
            )
            messages.success(request, f"Évaluation '{exam.title}' créée. Veuillez ajouter des questions.")
            return redirect('teacher:exam_questions', exam_id=exam.pk)
    
    context = {
        'classroom': classroom,
    }
    
    return render(request, 'teacher/exam_form.html', context)


@login_required
@teacher_required  
def exam_questions_management(request, exam_id):
    """
    Vue de gestion des questions d'évaluation.
    Permet d'ajouter, modifier, supprimer des questions.
    """
    exam = get_object_or_404(Exam, pk=exam_id, created_by=request.user)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'add_question':
            question_text = request.POST.get('question_text')
            question_type = request.POST.get('question_type')
            points = request.POST.get('points', 1)
            
            if question_text and question_type:
                question = Question.objects.create(
                    exam=exam,
                    text=question_text,
                    question_type=question_type,
                    points=float(points)
                )
                messages.success(request, "Question ajoutée avec succès.")
                
                # Si QCM, rediriger pour ajouter les choix
                if question_type == 'mcq':
                    return redirect('teacher:question_choices', question_id=question.pk)
        
        elif action == 'publish':
            if exam.questions.exists():
                exam.is_published = True
                exam.save()
                messages.success(request, "Évaluation publiée et accessible aux étudiants.")
                return redirect('teacher:exams_management')
            else:
                messages.error(request, "Veuillez d'abord ajouter des questions à l'évaluation.")
    
    questions = exam.questions.all()
    
    context = {
        'exam': exam,
        'questions': questions,
    }
    
    return render(request, 'teacher/exam_questions.html', context)


@login_required
@teacher_required
def delete_classroom(request, class_id):
    """
    Supprime une classe (avec confirmation).
    Seul le professeur créateur peut supprimer sa classe.
    """
    classroom = get_object_or_404(Classroom, pk=class_id, teacher=request.user)
    
    if request.method == 'POST':
        # Confirmation de suppression reçue
        classroom_name = classroom.name
        classroom.delete()
        messages.success(request, f"Classe '{classroom_name}' supprimée avec succès.")
        return redirect('teacher:classes_mgt')
    
    # Afficher la page de confirmation
    context = {
        'classroom': classroom,
        'students_count': classroom.students.count(),
        'assignments_count': classroom.assignments.count(),
    }
    
    return render(request, 'teacher/classroom_delete_confirm.html', context)
