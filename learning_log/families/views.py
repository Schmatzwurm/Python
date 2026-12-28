from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from chat.models import ChatMessage, DirectConversation
from documents.models import Document
from planning.models import Event, Task
from quiz.models import QuizMatch
from social.models import Post

from .models import get_membership


@login_required
def dashboard(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    family = membership.family
    recent_posts = Post.objects.visible_to(family, request.user).select_related(
        'author'
    )[:5]
    now = timezone.now()
    upcoming_events = Event.objects.filter(
        family=family, start_at__gte=now
    ).order_by('start_at')[:3]
    open_tasks = Task.objects.filter(
        family=family, is_done=False
    ).order_by('created_at')[:5]
    recent_chat_messages = ChatMessage.objects.filter(
        room__family=family
    ).select_related('author', 'room').order_by('-created_at')[:3]
    recent_documents = Document.objects.filter(family=family).select_related(
        'uploaded_by'
    )[:4]
    document_count = Document.objects.filter(family=family).count()
    recent_direct_conversations = list(
        DirectConversation.objects.for_user(family, request.user)
        .select_related('user1', 'user2')[:3]
    )
    for direct_conversation in recent_direct_conversations:
        direct_conversation.other_user = direct_conversation.get_other_user(
            request.user
        )
    recent_quiz_matches = list(
        QuizMatch.objects.for_user(family, request.user)
        .select_related('player1', 'player2', 'winner')[:3]
    )
    for quiz_match in recent_quiz_matches:
        quiz_match.other_player = quiz_match.get_other_player(request.user)
        quiz_match.user_score = quiz_match.score_for(request.user)
        quiz_match.opponent_score = quiz_match.score_for(
            quiz_match.other_player
        )
    context = {
        'family': family,
        'membership': membership,
        'members': family.memberships.select_related('user'),
        'recent_posts': recent_posts,
        'upcoming_events': upcoming_events,
        'open_tasks': open_tasks,
        'recent_chat_messages': recent_chat_messages,
        'recent_documents': recent_documents,
        'document_count': document_count,
        'recent_direct_conversations': recent_direct_conversations,
        'recent_quiz_matches': recent_quiz_matches,
    }
    return render(request, 'families/dashboard.html', context)
