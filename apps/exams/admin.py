"""
exams/admin.py — Administration avancée des examens.
"""
import csv
from django.contrib import admin
from django.http import HttpResponse
from django.utils.html import format_html
from .models import Exam, Question, Choice, ExamAttempt, Answer, QuestionBank


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 3


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 0
    fields = ('text', 'question_type', 'points')


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('title', 'classroom', 'total_duration', 'published_badge', 'question_count', 'attempt_count', 'created_at')
    list_filter = ('is_published', 'classroom', 'created_by')
    search_fields = ('title', 'classroom__name')
    inlines = [QuestionInline]
    raw_id_fields = ('created_by', 'classroom')
    list_per_page = 25
    date_hierarchy = 'created_at'
    actions = ['publish_exams', 'unpublish_exams', 'export_exams_csv', 'duplicate_exams']

    def published_badge(self, obj):
        if obj.is_published:
            return format_html('<span style="color:#10b981;font-weight:700;">&#9679; Publié</span>')
        return format_html('<span style="color:#f59e0b;font-weight:700;">&#9679; Brouillon</span>')
    published_badge.short_description = 'Statut'
    published_badge.admin_order_field = 'is_published'

    def question_count(self, obj):
        count = obj.questions.count()
        return format_html('<span style="background:#f3e8ff;color:#7c3aed;padding:2px 8px;border-radius:6px;font-size:11px;font-weight:700;">{}Q</span>', count)
    question_count.short_description = 'Questions'

    def attempt_count(self, obj):
        return obj.attempts.count()
    attempt_count.short_description = 'Tentatives'

    @admin.action(description="Publier les examens sélectionnés")
    def publish_exams(self, request, queryset):
        queryset.update(is_published=True)

    @admin.action(description="Dépublier les examens sélectionnés")
    def unpublish_exams(self, request, queryset):
        queryset.update(is_published=False)

    @admin.action(description="Exporter en CSV")
    def export_exams_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="examens.csv"'
        writer = csv.writer(response)
        writer.writerow(['Titre', 'Classe', 'Durée', 'Questions', 'Tentatives', 'Publié', 'Créé le'])
        for e in queryset.select_related('classroom'):
            writer.writerow([e.title, str(e.classroom), e.total_duration, e.questions.count(), e.attempts.count(), e.is_published, e.created_at.strftime('%Y-%m-%d')])
        return response

    @admin.action(description="Dupliquer les examens (brouillon)")
    def duplicate_exams(self, request, queryset):
        count = 0
        for exam in queryset:
            questions = list(exam.questions.all())
            exam.pk = None
            exam.title = f"[Copie] {exam.title}"
            exam.is_published = False
            exam.save()
            for q in questions:
                choices = list(q.choices.all())
                q.pk = None
                q.exam = exam
                q.save()
                for c in choices:
                    c.pk = None
                    c.question = q
                    c.save()
            count += 1
        self.message_user(request, f"{count} examen(s) dupliqué(s).")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('text_truncated', 'exam', 'type_badge', 'points')
    list_filter = ('question_type', 'exam')
    search_fields = ('text', 'exam__title')
    inlines = [ChoiceInline]
    list_per_page = 25

    def text_truncated(self, obj):
        return obj.text[:60] + '...' if len(obj.text) > 60 else obj.text
    text_truncated.short_description = 'Énoncé'

    def type_badge(self, obj):
        colors = {'qcm': '#0369a1', 'open': '#7c3aed', 'true_false': '#059669', 'code': '#c2410c'}
        color = colors.get(obj.question_type, '#64748b')
        return format_html('<span style="color:{};font-weight:700;font-size:11px;">{}</span>', color, obj.get_question_type_display())
    type_badge.short_description = 'Type'


@admin.register(ExamAttempt)
class ExamAttemptAdmin(admin.ModelAdmin):
    list_display = ('student', 'exam', 'start_time', 'submitted_badge', 'score')
    list_filter = ('is_submitted', 'exam')
    search_fields = ('student__first_name', 'student__last_name', 'exam__title')
    raw_id_fields = ('student', 'exam')
    list_per_page = 25
    date_hierarchy = 'start_time'

    def submitted_badge(self, obj):
        if obj.is_submitted:
            return format_html('<span style="color:#10b981;font-weight:700;">&#10003; Soumis</span>')
        return format_html('<span style="color:#f59e0b;font-weight:700;">&#9679; En cours</span>')
    submitted_badge.short_description = 'Statut'


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ('attempt', 'question', 'score_earned')
    raw_id_fields = ('attempt', 'question')
    list_per_page = 25


@admin.register(QuestionBank)
class QuestionBankAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'created_by', 'created_at')
    search_fields = ('title', 'subject__name')
    list_per_page = 25
