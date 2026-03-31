import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from adventure.models import AdventureNode, AdventureRunResult
from adventure.services.progress import (
    apply_runner_result,
    evaluate_runner_events,
    get_default_map,
    get_or_create_progress,
    is_node_unlocked,
    serialize_questions_for_runner,
)
from config.translations import translate_request


def _runner_ui_text(request) -> dict[str, str]:
    return {
        'start': translate_request(request, 'start'),
        'pause': translate_request(request, 'pause'),
        'resume': translate_request(request, 'resume'),
        'restart': translate_request(request, 'restart'),
        'continue': translate_request(request, 'continue'),
        'summary': translate_request(request, 'summary'),
        'accuracy': translate_request(request, 'accuracy'),
        'best_combo': translate_request(request, 'best_combo'),
        'correct': translate_request(request, 'correct_feedback'),
        'wrong': translate_request(request, 'wrong_feedback'),
        'perfect': translate_request(request, 'perfect_streak'),
        'too_slow': translate_request(request, 'too_slow'),
        'mission_complete': translate_request(request, 'mission_complete'),
        'game_over': translate_request(request, 'game_over'),
        'warmup': translate_request(request, 'round_warmup'),
        'rush': translate_request(request, 'round_rush'),
        'finale': translate_request(request, 'round_finale'),
        'tap_to_start': translate_request(request, 'tap_to_start'),
        'go': translate_request(request, 'go_label'),
        'round': translate_request(request, 'round_label'),
        'combo': translate_request(request, 'combo'),
        'playing': translate_request(request, 'playing_now'),
        'jump': translate_request(request, 'jump_instruction'),
        'lane': translate_request(request, 'lane_instruction'),
        'near_miss': translate_request(request, 'near_miss'),
        'boss_success': translate_request(request, 'boss_success'),
    }


@login_required
def adventure_index_view(request) -> HttpResponse:
    return redirect('adventure:map')


@login_required
def adventure_map_view(request) -> HttpResponse:
    map_obj = get_default_map()
    if not map_obj:
        raise Http404('Adventure map is not configured.')

    progress = get_or_create_progress(request.user, map_obj)
    completed_numbers = set()
    for item in progress.completed_nodes or []:
        try:
            completed_numbers.add(int(item))
        except (TypeError, ValueError):
            continue
    nodes = list(map_obj.nodes.order_by('node_number'))
    for node in nodes:
        node.is_completed_for_user = node.node_number in completed_numbers
        node.is_unlocked_for_user = is_node_unlocked(progress, node, user_xp=request.user.xp)
        node.is_current_for_user = bool(progress.current_node_id == node.id)

    return render(
        request,
        'adventure/map.html',
        {
            'adventure_map': map_obj,
            'progress': progress,
            'nodes': nodes,
        },
    )


@login_required
def adventure_play_view(request, node_id: int) -> HttpResponse:
    node = get_object_or_404(
        AdventureNode.objects.select_related('map'),
        pk=node_id,
    )
    progress = get_or_create_progress(request.user, node.map)
    if not is_node_unlocked(progress, node, user_xp=request.user.xp):
        messages.error(request, translate_request(request, 'msg_adventure_node_locked'))
        return redirect('adventure:map')

    questions = serialize_questions_for_runner(node)
    if not questions:
        messages.error(request, translate_request(request, 'msg_adventure_questions_missing'))
        return redirect('adventure:map')

    difficulty_settings = {
        'easy': {'baseSpeed': 2.4, 'timeLimit': 70, 'maxLives': 3},
        'medium': {'baseSpeed': 3.2, 'timeLimit': 65, 'maxLives': 3},
        'hard': {'baseSpeed': 4.0, 'timeLimit': 60, 'maxLives': 2},
    }
    runner_payload = {
        'node': {
            'id': node.id,
            'node_number': node.node_number,
            'topic': node.topic,
            'difficulty': node.difficulty,
            'is_boss': node.is_boss,
            'pass_score': node.pass_score,
        },
        'settings': difficulty_settings.get(node.difficulty, difficulty_settings['easy']),
        'questions': questions,
        'submit_url': reverse('adventure:submit', args=[node.id]),
    }
    return render(
        request,
        'adventure/runner_game.html',
        {
            'node': node,
            'runner_payload': json.dumps(runner_payload),
            'runner_ui_text': _runner_ui_text(request),
        },
    )


@login_required
@require_POST
def adventure_submit_view(request, node_id: int) -> HttpResponse:
    node = get_object_or_404(AdventureNode.objects.select_related('map'), pk=node_id)
    progress = get_or_create_progress(request.user, node.map)
    if not is_node_unlocked(progress, node, user_xp=request.user.xp):
        messages.error(request, translate_request(request, 'msg_adventure_node_locked'))
        return redirect('adventure:map')

    raw_events = request.POST.get('events', '[]')
    try:
        events = json.loads(raw_events)
        if not isinstance(events, list):
            events = []
    except json.JSONDecodeError:
        events = []

    evaluation = evaluate_runner_events(node, events)
    try:
        result, _ = apply_runner_result(request.user, node, evaluation)
    except PermissionError:
        messages.error(request, translate_request(request, 'msg_adventure_node_locked'))
        return redirect('adventure:map')

    if result.is_passed:
        messages.success(request, translate_request(request, 'msg_adventure_node_completed'))
    else:
        messages.info(request, translate_request(request, 'msg_adventure_try_again'))
    return redirect('adventure:result', result_id=result.id)


@login_required
def adventure_result_view(request, result_id: int) -> HttpResponse:
    result = get_object_or_404(
        AdventureRunResult.objects.select_related('node', 'node__map'),
        pk=result_id,
        user=request.user,
    )
    return render(
        request,
        'adventure/result.html',
        {
            'result': result,
            'progress': getattr(request.user, 'adventure_progress', None),
        },
    )
