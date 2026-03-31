from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from competitions.models import Competition
from competitions.services import publish_due_competition_results
from config.translations import translate_request
from courses.models import Level, Subject, SubjectCertificate, UserLevelAccess
from courses.services import has_level_access, is_subject_completed
from games.models import GameType, UserGameAccess
from users.models import User
from users.services import spend_tokens


def home_view(request):
    publish_due_competition_results()
    now = timezone.now()
    subjects = Subject.objects.all()[:3]
    top_users = User.objects.order_by('-xp', '-token')[:5]
    game_types = GameType.objects.filter(is_active=True).order_by('min_level_required')[:6]
    competition_announcements = Competition.objects.filter(is_active=True, start_at__gt=now).select_related('subject')[:4]
    competition_results_news = Competition.objects.filter(results_published=True).select_related('subject').order_by('-results_published_at')[:4]
    return render(
        request,
        'courses/home.html',
        {
            'subjects': subjects,
            'top_users': top_users,
            'game_types': game_types,
            'competition_announcements': competition_announcements,
            'competition_results_news': competition_results_news,
        },
    )


def subjects_view(request):
    subjects = Subject.objects.prefetch_related('levels').all()
    return render(request, 'courses/subjects.html', {'subjects': subjects})


@login_required
def subject_detail_view(request, subject_id: int):
    subject = get_object_or_404(Subject.objects.prefetch_related('levels__games'), pk=subject_id)
    levels = list(subject.levels.all())
    certificate = SubjectCertificate.objects.filter(user=request.user, subject=subject).first()
    unlocked_game_ids = set(
        UserGameAccess.objects.filter(user=request.user, game__level__subject=subject).values_list('game_id', flat=True)
    )
    for level in levels:
        level.user_has_access = has_level_access(request.user, level)
        for game in level.games.all():
            level_allowed = request.user.level >= game.min_level_required
            game.needs_token_unlock = game.token_unlock_cost > 0 and game.id not in unlocked_game_ids
            game.user_can_play = level.user_has_access and level_allowed and (not game.needs_token_unlock)
            game.lock_reason = ''
            if not level_allowed:
                game.lock_reason = translate_request(request, 'min_level_required_value', level=game.min_level_required)
            elif not level.user_has_access:
                game.lock_reason = translate_request(request, 'level_locked_reason')
            elif game.needs_token_unlock:
                game.lock_reason = translate_request(request, 'token_with_count', count=game.token_unlock_cost)
    return render(
        request,
        'courses/subject_detail.html',
        {
            'subject': subject,
            'levels': levels,
            'subject_completed': is_subject_completed(request.user, subject),
            'certificate': certificate,
        },
    )


@login_required
def unlock_level_view(request, level_id: int):
    if request.method != 'POST':
        return redirect('courses:subject_list')

    level = get_object_or_404(Level, pk=level_id)
    if has_level_access(request.user, level):
        messages.info(request, translate_request(request, 'msg_level_already_open'))
        return redirect('courses:subject_detail', subject_id=level.subject_id)

    if not spend_tokens(request.user, level.token_unlock_cost):
        messages.error(request, translate_request(request, 'msg_not_enough_tokens'))
        return redirect('courses:subject_detail', subject_id=level.subject_id)

    UserLevelAccess.objects.get_or_create(user=request.user, level=level)
    messages.success(request, translate_request(request, 'msg_level_opened'))
    return redirect('courses:subject_detail', subject_id=level.subject_id)


@login_required
def certificate_list_view(request):
    certificates = SubjectCertificate.objects.filter(user=request.user).select_related('subject')
    return render(
        request,
        'courses/certificate_list.html',
        {
            'certificates': certificates,
            'profile_complete': request.user.is_certificate_profile_complete(),
        },
    )


@login_required
def certificate_detail_view(request, certificate_id: int):
    certificate = get_object_or_404(
        SubjectCertificate.objects.select_related('subject', 'user'),
        pk=certificate_id,
        user=request.user,
    )
    return render(
        request,
        'courses/certificate_detail.html',
        {
            'certificate': certificate,
        },
    )


@login_required
def certificate_download_view(request, certificate_id: int):
    certificate = get_object_or_404(
        SubjectCertificate.objects.select_related('subject', 'user'),
        pk=certificate_id,
        user=request.user,
    )
    html = render(
        request,
        'courses/certificate_download.html',
        {
            'certificate': certificate,
        },
    ).content
    response = HttpResponse(html, content_type='text/html; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{certificate.certificate_code}.html"'
    return response

# Create your views here.
