"""
assignments/views.py — Logique métier pour la gestion des TP et rendus.
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from .models import Assignment, Submission, Grade
from apps.classes.models import Classroom

# --- Protection des accès ---

def teacher_required(function):
    return user_passes_test(lambda u: u.is_authenticated and u.role == 'teacher')(function)

def student_required(function):
    return user_passes_test(lambda u: u.is_authenticated and u.role == 'student')(function)

# --- Vues Professeur ---

@login_required
@teacher_required
def tp_create(request, class_id):
    """Créer un TP pour une classe donnée."""
    classroom = get_object_or_404(Classroom, pk=class_id, teacher=request.user)
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        deadline_str = request.POST.get('deadline')
        attachment = request.FILES.get('attachment')
        max_grade = request.POST.get('max_grade', 20)
        
        if title and deadline_str:
            tp = Assignment.objects.create(
                title=title,
                description=description,
                classroom=classroom,
                created_by=request.user,
                deadline=deadline_str,
                attachment=attachment,
                max_grade=max_grade,
                assignment_type=request.POST.get('assignment_type', 'individual'),
                max_attempts=request.POST.get('max_attempts', 1),
                allow_late_submissions=request.POST.get('allow_late_submissions') == 'on',
                grading_rubric=request.POST.get('grading_rubric', ''),
                late_penalty_percentage=request.POST.get('late_penalty_percentage', 0)
            )
            messages.success(request, f"Le TP '{tp.title}' a été publié pour la classe {classroom.name}.")
            return redirect('assignments:tp_detail', tp_id=tp.pk)
            
    return render(request, 'assignments/tp_form.html', {'classroom': classroom})

@login_required
@teacher_required
def tp_submissions_list(request, tp_id):
    """Voir toutes les soumissions pour un TP."""
    tp = get_object_or_404(Assignment, pk=tp_id, created_by=request.user)
    submissions = tp.submissions.filter(is_latest=True).select_related('student')
    
    return render(request, 'assignments/submissions_list.html', {
        'tp': tp,
        'submissions': submissions
    })

# --- Vues Étudiant ---

@login_required
@student_required
def tp_submit(request, tp_id):
    """Soumettre ou modifier un rendu (avant la deadline)."""
    tp = get_object_or_404(Assignment, pk=tp_id)
    
    # Vérifier l'inscription à la classe
    if not tp.classroom.students.filter(id=request.user.id).exists():
        raise PermissionDenied("Vous n'êtes pas inscrit à cette classe.")
    
    # Vérifier la deadline
    if timezone.now() > tp.deadline:
        messages.error(request, "La date limite de rendu est passée.")
        return redirect('assignments:tp_detail', tp_id=tp.pk)
        
    if request.method == 'POST':
        file = request.FILES.get('file')
        comment = request.POST.get('comment', '')
        
        if file:
            # Marquer l'ancien rendu comme non-actuel pour garder l'historique
            Submission.objects.filter(assignment=tp, student=request.user).update(is_latest=False)
            
            # Créer le nouveau rendu
            Submission.objects.create(
                assignment=tp,
                student=request.user,
                file=file,
                comment=comment,
                is_latest=True
            )
            messages.success(request, "Votre rendu a été enregistré avec succès.")
            return redirect('assignments:tp_detail', tp_id=tp.pk)
            
    return render(request, 'assignments/tp_submit.html', {'tp': tp})

# --- Vues Communes / Sécurité ---

@login_required
def tp_detail(request, tp_id):
    """Détail du TP et état du rendu pour l'étudiant."""
    tp = get_object_or_404(Assignment, pk=tp_id)
    
    # Sécurité : Seul le prof du TP ou un élève de la classe peut voir
    is_teacher = (tp.created_by == request.user)
    is_student = tp.classroom.students.filter(id=request.user.id).exists()
    
    if not is_teacher and not is_student:
        raise PermissionDenied("Accès restreint.")
        
    user_submission = None
    if is_student:
        user_submission = tp.submissions.filter(student=request.user, is_latest=True).first()
        
    submission_count = tp.submissions.filter(is_latest=True).count()
    student_count = tp.classroom.students.count()
    submission_percentage = (submission_count / student_count * 100) if student_count > 0 else 0
        
    return render(request, 'assignments/tp_detail.html', {
        'tp': tp,
        'user_submission': user_submission,
        'is_teacher': is_teacher,
        'submission_count': submission_count,
        'student_count': student_count,
        'submission_percentage': submission_percentage
    })

@login_required
def download_submission(request, submission_id):
    """Protection de l'accès aux fichiers : seuls les profs ou l'auteur peuvent télécharger."""
    submission = get_object_or_404(Submission, pk=submission_id)
    
    is_author = (submission.student == request.user)
    is_teacher = (submission.assignment.created_by == request.user)
    
    if not is_author and not is_teacher:
        raise PermissionDenied("Vous ne pouvez pas accéder à ce fichier.")
        
    return FileResponse(submission.file.open(), as_attachment=True)

@login_required
@teacher_required
def tp_grade_submission(request, submission_id):
    """Noter et commenter de manière experte un rendu."""
    submission = get_object_or_404(Submission, pk=submission_id, assignment__created_by=request.user)
    
    if request.method == 'POST':
        score = request.POST.get('score')
        feedback = request.POST.get('feedback', '')
        
        Grade.objects.update_or_create(
            submission=submission,
            defaults={
                'score': score,
                'feedback': feedback,
                'graded_by': request.user
            }
        )
        messages.success(request, f"La note a été attribuée à {submission.student.get_full_name()}.")
        return redirect('assignments:tp_submissions', tp_id=submission.assignment.pk)
        
    return render(request, 'assignments/tp_grade.html', {'submission': submission})

@login_required
@student_required
def tp_list(request):
    """Liste des TP disponibles pour l'étudiant."""
    tps = Assignment.objects.filter(classroom__students=request.user).select_related('classroom', 'created_by').order_by('deadline')
    return render(request, 'assignments/tp_list.html', {'tps': tps})
