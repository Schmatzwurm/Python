from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render

from families.models import get_membership

from .forms import QuizAnswerForm, QuizMatchForm, QuizQuestionForm
from .models import (
    QUIZ_ROUNDS,
    QuizAnswer,
    QuizMatch,
    QuizMatchQuestion,
    QuizQuestion,
    ensure_default_questions,
)


def _accessible_match(membership, user, match_id):
    return (
        QuizMatch.objects.for_user(membership.family, user)
        .filter(pk=match_id)
        .select_related('player1', 'player2', 'winner')
        .first()
    )


def _match_questions(match):
    return list(
        match.questions.select_related('question').prefetch_related(
            'answers__player'
        )
    )


def _current_question(match, questions):
    players = {match.player1_id, match.player2_id}
    for index, match_question in enumerate(questions):
        answered_players = {
            answer.player_id for answer in match_question.answers.all()
        }
        if not players.issubset(answered_players):
            return index, match_question
    return len(questions), None


def _finalize_if_complete(match, questions=None):
    if match.status == QuizMatch.Status.FINISHED:
        return
    if questions is None:
        questions = _match_questions(match)
    if not questions:
        return

    players = {match.player1_id, match.player2_id}
    for match_question in questions:
        answered_players = {
            answer.player_id for answer in match_question.answers.all()
        }
        if not players.issubset(answered_players):
            return

    match.status = QuizMatch.Status.FINISHED
    match.winner = None
    if match.player1_score > match.player2_score:
        match.winner = match.player1
    elif match.player2_score > match.player1_score:
        match.winner = match.player2
    match.save(update_fields=['status', 'winner', 'updated_at'])


def _answer_for(match_question, user):
    return next(
        (
            answer
            for answer in match_question.answers.all()
            if answer.player_id == user.id
        ),
        None,
    )


def _answer_text(question, answer):
    if answer is None:
        return '—'
    return f'{answer.selected_option}: {question.option_text(answer.selected_option)}'


def _match_context(match, user, form=None):
    questions = _match_questions(match)
    _finalize_if_complete(match, questions)
    current_index, current_match_question = _current_question(match, questions)
    other_player = match.get_other_player(user)
    current_answer = (
        _answer_for(current_match_question, user)
        if current_match_question is not None
        else None
    )
    if (
        form is None
        and current_match_question is not None
        and current_answer is None
    ):
        form = QuizAnswerForm(question=current_match_question.question)

    review = []
    if match.status == QuizMatch.Status.FINISHED:
        for match_question in questions:
            question = match_question.question
            review.append(
                {
                    'position': match_question.position,
                    'question': question,
                    'correct_text': question.option_text(
                        question.correct_option
                    ),
                    'user_answer': _answer_text(
                        question, _answer_for(match_question, user)
                    ),
                    'opponent_answer': _answer_text(
                        question, _answer_for(match_question, other_player)
                    ),
                }
            )

    if match.status != QuizMatch.Status.FINISHED:
        result_text = ''
    elif match.winner is None:
        result_text = 'Unentschieden!'
    elif match.winner_id == user.id:
        result_text = 'Du hast gewonnen!'
    else:
        result_text = f'{other_player.username} hat gewonnen.'

    return {
        'match': match,
        'other_player': other_player,
        'questions': questions,
        'current_question': current_match_question,
        'current_round': current_index + 1 if current_match_question else len(questions),
        'current_answer': current_answer,
        'current_answer_text': _answer_text(
            current_match_question.question, current_answer
        )
        if current_match_question is not None
        else '',
        'form': form,
        'review': review,
        'user_score': match.score_for(user),
        'opponent_score': match.score_for(other_player),
        'result_text': result_text,
    }


@login_required
def index(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    family = membership.family
    ensure_default_questions(family)
    matches = list(
        QuizMatch.objects.for_user(family, request.user)
        .select_related('player1', 'player2', 'winner')[:20]
    )
    for match in matches:
        match.other_player = match.get_other_player(request.user)
        match.user_score = match.score_for(request.user)
        match.opponent_score = match.score_for(match.other_player)
    return render(
        request,
        'quiz/index.html',
        {
            'matches': matches,
            'question_count': QuizQuestion.objects.filter(
                family=family, active=True
            ).count(),
        },
    )


@login_required
def new_match(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    family = membership.family
    if request.method != 'POST':
        form = QuizMatchForm(family=family, sender=request.user)
    else:
        form = QuizMatchForm(
            data=request.POST, family=family, sender=request.user
        )
        if form.is_valid():
            opponent = form.cleaned_data['opponent']
            opponent_membership = get_membership(opponent)
            if (
                opponent_membership is None
                or opponent_membership.family_id != family.id
            ):
                form.add_error(
                    'opponent', 'Der Gegner muss in deiner Familie sein.'
                )
            else:
                ensure_default_questions(family)
                questions = QuizQuestion.objects.filter(
                    family=family, active=True
                )
                category = form.cleaned_data['category']
                difficulty = form.cleaned_data['difficulty']
                if category:
                    questions = questions.filter(category=category)
                if difficulty:
                    questions = questions.filter(difficulty=difficulty)
                questions = list(questions.order_by('key')[:QUIZ_ROUNDS])
                if not questions:
                    form.add_error(
                        None, 'Für diese Auswahl sind keine Fragen vorhanden.'
                    )
                else:
                    user1, user2 = sorted(
                        (request.user, opponent), key=lambda user: user.id
                    )
                    with transaction.atomic():
                        match = QuizMatch.objects.create(
                            family=family, player1=user1, player2=user2
                        )
                        for position, question in enumerate(questions, start=1):
                            QuizMatchQuestion.objects.create(
                                match=match,
                                question=question,
                                position=position,
                            )
                    return redirect('quiz:match', match_id=match.id)

    return render(request, 'quiz/match_form.html', {'form': form})


@login_required
def match_detail(request, match_id):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    match = _accessible_match(membership, request.user, match_id)
    if match is None:
        raise Http404
    return render(
        request, 'quiz/match.html', _match_context(match, request.user)
    )


@login_required
def answer(request, match_id, match_question_id):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    match = _accessible_match(membership, request.user, match_id)
    if match is None:
        raise Http404
    if request.method != 'POST':
        return redirect('quiz:match', match_id=match.id)

    match_question = (
        QuizMatchQuestion.objects.filter(
            pk=match_question_id, match=match
        )
        .select_related('question')
        .prefetch_related('answers__player')
        .first()
    )
    if match_question is None:
        raise Http404

    questions = _match_questions(match)
    current_index, current_match_question = _current_question(match, questions)
    if (
        current_match_question is None
        or current_match_question.id != match_question.id
    ):
        messages.error(request, 'Diese Frage ist gerade nicht aktiv.')
        return redirect('quiz:match', match_id=match.id)
    if _answer_for(current_match_question, request.user) is not None:
        messages.error(request, 'Du hast diese Frage bereits beantwortet.')
        return redirect('quiz:match', match_id=match.id)

    form = QuizAnswerForm(
        data=request.POST, question=current_match_question.question
    )
    if not form.is_valid():
        return render(
            request,
            'quiz/match.html',
            _match_context(match, request.user, form=form),
        )

    selected_option = form.cleaned_data['selected_option']
    is_correct = selected_option == current_match_question.question.correct_option
    with transaction.atomic():
        QuizAnswer.objects.create(
            match=match,
            match_question=current_match_question,
            player=request.user,
            selected_option=selected_option,
            is_correct=is_correct,
        )
        if is_correct:
            if match.player1_id == request.user.id:
                match.player1_score += 1
                match.save(update_fields=['player1_score', 'updated_at'])
            else:
                match.player2_score += 1
                match.save(update_fields=['player2_score', 'updated_at'])
        _finalize_if_complete(match)

    messages.success(request, 'Antwort gespeichert.')
    return redirect('quiz:match', match_id=match.id)


@login_required
def question_library(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    ensure_default_questions(membership.family)
    questions = QuizQuestion.objects.filter(
        family=membership.family
    ).select_related('created_by')
    return render(request, 'quiz/questions.html', {'questions': questions})


@login_required
def new_question(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    if request.method != 'POST':
        form = QuizQuestionForm()
    else:
        form = QuizQuestionForm(data=request.POST)
        if form.is_valid():
            question = form.save(commit=False)
            question.family = membership.family
            question.created_by = request.user
            question.save()
            messages.success(request, 'Frage wurde angelegt.')
            return redirect('quiz:questions')

    return render(request, 'quiz/question_form.html', {'form': form})
