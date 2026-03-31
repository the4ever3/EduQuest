from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from competitions.models import Competition, CompetitionAttempt, CompetitionRegistration
from competitions.pdf_utils import build_simple_pdf
from competitions.services import (
    get_or_start_attempt,
    publish_competition_results,
    publish_due_competition_results,
    register_user_for_competition,
    submit_competition_attempt,
)
from config.translations import translate_request


def _staff_required(user):
    return user.is_authenticated and user.is_staff


def competition_list_view(request):
    publish_due_competition_results()
    now = timezone.now()
    upcoming = Competition.objects.filter(is_active=True, start_at__gt=now).select_related('subject')[:8]
    live = Competition.objects.filter(is_active=True, start_at__lte=now, end_at__gt=now).select_related('subject')
    published = Competition.objects.filter(results_published=True).select_related('subject').order_by('-results_published_at')[:8]

    registration_ids = set()
    if request.user.is_authenticated:
        registration_ids = set(
            CompetitionRegistration.objects.filter(user=request.user).values_list('competition_id', flat=True)
        )

    return render(
        request,
        'competitions/list.html',
        {
            'upcoming_competitions': upcoming,
            'live_competitions': live,
            'published_competitions': published,
            'registration_ids': registration_ids,
        },
    )


def competition_detail_view(request, competition_id: int):
    competition = get_object_or_404(
        Competition.objects.select_related('subject').prefetch_related('questions'),
        pk=competition_id,
        is_active=True,
    )
    registration = None
    if request.user.is_authenticated:
        registration = CompetitionRegistration.objects.filter(user=request.user, competition=competition).first()

    return render(
        request,
        'competitions/detail.html',
        {
            'competition': competition,
            'registration': registration,
            'results_preview': competition.results.select_related('user')[:10] if competition.results_published else [],
        },
    )


@login_required
@require_POST
def competition_register_view(request, competition_id: int):
    competition = get_object_or_404(Competition, pk=competition_id, is_active=True)
    success, message_key = register_user_for_competition(request.user, competition)
    if success:
        messages.success(request, translate_request(request, message_key))
    else:
        messages.error(request, translate_request(request, message_key))
    return redirect('competitions:detail', competition_id=competition.id)


@login_required
def competition_enter_view(request, competition_id: int):
    competition = get_object_or_404(
        Competition.objects.select_related('subject').prefetch_related('questions'),
        pk=competition_id,
        is_active=True,
    )
    registration = CompetitionRegistration.objects.filter(user=request.user, competition=competition).first()
    if not registration:
        messages.error(request, translate_request(request, 'msg_competition_not_registered'))
        return redirect('competitions:detail', competition_id=competition.id)

    now = timezone.now()
    if not competition.is_live(now=now):
        messages.warning(request, translate_request(request, 'msg_competition_not_live'))
        return redirect('competitions:detail', competition_id=competition.id)

    attempt, _ = get_or_start_attempt(request.user, competition)
    if attempt.is_submitted:
        return redirect('competitions:my_result', competition_id=competition.id)

    deadline = competition.attempt_deadline(attempt.started_at)
    if now >= deadline:
        submit_competition_attempt(request.user, competition, attempt.answers or {})
        messages.warning(request, translate_request(request, 'msg_competition_time_over'))
        return redirect('competitions:my_result', competition_id=competition.id)

    questions = list(competition.questions.all())
    if not questions:
        messages.error(request, translate_request(request, 'msg_competition_no_questions'))
        return redirect('competitions:detail', competition_id=competition.id)

    remaining_seconds = int((deadline - now).total_seconds())
    return render(
        request,
        'competitions/enter.html',
        {
            'competition': competition,
            'attempt': attempt,
            'questions': questions,
            'remaining_seconds': max(0, remaining_seconds),
            'deadline': deadline,
        },
    )


@login_required
@require_POST
def competition_submit_view(request, competition_id: int):
    competition = get_object_or_404(Competition, pk=competition_id, is_active=True)
    registration = CompetitionRegistration.objects.filter(user=request.user, competition=competition).first()
    if not registration:
        messages.error(request, translate_request(request, 'msg_competition_not_registered'))
        return redirect('competitions:detail', competition_id=competition.id)

    attempt = CompetitionAttempt.objects.filter(competition=competition, user=request.user).first()
    if not attempt:
        messages.error(request, translate_request(request, 'msg_competition_not_started'))
        return redirect('competitions:enter', competition_id=competition.id)

    submitted_answers = {}
    for question in competition.questions.all():
        selected = request.POST.get(f'q_{question.id}')
        if selected:
            submitted_answers[str(question.id)] = selected

    attempt, message_key = submit_competition_attempt(request.user, competition, submitted_answers)
    if not attempt:
        messages.error(request, translate_request(request, message_key))
        return redirect('competitions:enter', competition_id=competition.id)

    if message_key == 'msg_competition_submit_success':
        messages.success(request, translate_request(request, message_key))
    elif message_key == 'msg_competition_time_over':
        messages.warning(request, translate_request(request, message_key))
    else:
        messages.info(request, translate_request(request, message_key))
    return redirect('competitions:my_result', competition_id=competition.id)


@login_required
def competition_my_result_view(request, competition_id: int):
    competition = get_object_or_404(Competition.objects.select_related('subject'), pk=competition_id, is_active=True)
    attempt = CompetitionAttempt.objects.filter(user=request.user, competition=competition).first()
    if not attempt:
        raise Http404

    my_rank = None
    top_results = []
    if competition.results_published:
        top_results = list(competition.results.select_related('user').order_by('position')[:20])
        my_rank = competition.results.filter(user=request.user).first()

    return render(
        request,
        'competitions/my_result.html',
        {
            'competition': competition,
            'attempt': attempt,
            'top_results': top_results,
            'my_rank': my_rank,
        },
    )


def competition_results_view(request, competition_id: int):
    competition = get_object_or_404(Competition.objects.select_related('subject'), pk=competition_id, is_active=True)
    if not competition.results_published:
        messages.warning(request, translate_request(request, 'msg_competition_results_not_published'))
        return redirect('competitions:detail', competition_id=competition.id)

    results = competition.results.select_related('user').order_by('position')
    return render(
        request,
        'competitions/results.html',
        {
            'competition': competition,
            'results': results,
        },
    )


def competition_results_pdf_view(request, competition_id: int):
    competition = get_object_or_404(Competition.objects.select_related('subject'), pk=competition_id, is_active=True)
    if not competition.results_published:
        messages.warning(request, translate_request(request, 'msg_competition_results_not_published'))
        return redirect('competitions:detail', competition_id=competition.id)

    lines = [
        f'Subject: {competition.subject.name}',
        f'Competition: {competition.title}',
        f'Start: {timezone.localtime(competition.start_at).strftime("%Y-%m-%d %H:%M")}',
        '',
        'No  Username  Score  Correct/Total  Token Reward',
        '-' * 64,
    ]
    for row in competition.results.select_related('user').order_by('position'):
        lines.append(
            f'{row.position:>2}  {row.user.username:<15}  {row.score:<5}  '
            f'{row.correct_count}/{row.total_questions:<10}  {row.token_reward}'
        )

    content = build_simple_pdf(f'Competition Results - {competition.title}', lines)
    response = HttpResponse(content, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="competition-{competition.id}-results.pdf"'
    return response


@user_passes_test(_staff_required)
def competition_admin_dashboard_view(request):
    competitions = (
        Competition.objects.select_related('subject')
        .annotate(
            question_count=Count('questions', distinct=True),
            registration_count=Count('registrations', distinct=True),
        )
        .order_by('-start_at')
    )
    return render(
        request,
        'competitions/admin_dashboard.html',
        {
            'competitions': competitions,
            'now': timezone.now(),
        },
    )


@user_passes_test(_staff_required)
@require_POST
def competition_publish_results_view(request, competition_id: int):
    competition = get_object_or_404(Competition, pk=competition_id)
    if publish_competition_results(competition, force=True):
        messages.success(request, translate_request(request, 'msg_competition_results_published'))
    else:
        messages.error(request, translate_request(request, 'msg_competition_results_publish_failed'))
    return redirect('competitions:admin_dashboard')
