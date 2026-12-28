import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Prefetch
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET

from families.models import get_membership

from .forms import (
    DirectConversationForm,
    DirectMessageForm,
    MessageForm,
    RoomForm,
)
from .models import (
    ChatMessage,
    ChatRoom,
    DirectConversation,
    DirectMessage,
    ensure_default_rooms,
)


@login_required
def index(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    family = membership.family
    ensure_default_rooms(family)
    rooms = (
        ChatRoom.objects.filter(family=family)
        .annotate(message_count=Count('messages'))
        .prefetch_related(
            Prefetch(
                'messages',
                queryset=ChatMessage.objects.select_related('author').order_by(
                    '-created_at', '-pk'
                )[:1],
                to_attr='latest_messages',
            )
        )
    )
    return render(request, 'chat/index.html', {'rooms': rooms})


@login_required
def room(request, room_id):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    family = membership.family
    ensure_default_rooms(family)
    chat_room = ChatRoom.objects.filter(pk=room_id, family=family).first()
    if chat_room is None:
        raise Http404

    if request.method == 'POST':
        form = MessageForm(data=request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.room = chat_room
            message.author = request.user
            message.save()
            return redirect('chat:room', room_id=chat_room.id)
    else:
        form = MessageForm()

    context = {
        'room': chat_room,
        'rooms': ChatRoom.objects.filter(family=family),
        'chat_messages': chat_room.messages.select_related('author'),
        'form': form,
    }
    return render(request, 'chat/room.html', context)


@login_required
def new_room(request):
    membership = get_membership(request.user)
    if membership is None:
        messages.error(request, 'Du bist noch keiner Familie zugeordnet.')
        return redirect('families:dashboard')

    if request.method != 'POST':
        form = RoomForm()
    else:
        form = RoomForm(data=request.POST)
        if form.is_valid():
            chat_room = ChatRoom.objects.create(
                family=membership.family,
                key=uuid.uuid4().hex,
                name=form.cleaned_data['name'],
            )
            return redirect('chat:room', room_id=chat_room.id)

    return render(request, 'chat/room_form.html', {'form': form})


def _direct_conversation(membership, user, conversation_id):
    return (
        DirectConversation.objects.for_user(membership.family, user)
        .filter(pk=conversation_id)
        .select_related('user1', 'user2')
        .first()
    )


@login_required
def direct_index(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    conversations = list(
        DirectConversation.objects.for_user(membership.family, request.user)
        .annotate(message_count=Count('messages'))
        .select_related('user1', 'user2')
        .prefetch_related(
            Prefetch(
                'messages',
                queryset=DirectMessage.objects.select_related('sender').order_by(
                    '-created_at', '-pk'
                )[:1],
                to_attr='latest_messages',
            )
        )
    )
    for conversation in conversations:
        conversation.other_user = conversation.get_other_user(request.user)
    return render(request, 'chat/direct.html', {'conversations': conversations})


@login_required
def new_conversation(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    family = membership.family
    if request.method != 'POST':
        form = DirectConversationForm(family=family, sender=request.user)
    else:
        form = DirectConversationForm(
            data=request.POST, family=family, sender=request.user
        )
        if form.is_valid():
            recipient = form.cleaned_data['recipient']
            recipient_membership = get_membership(recipient)
            if (
                recipient_membership is None
                or recipient_membership.family_id != family.id
            ):
                form.add_error(
                    'recipient', 'Der Empfänger muss in deiner Familie sein.'
                )
            else:
                user1, user2 = sorted(
                    (request.user, recipient), key=lambda user: user.id
                )
                conversation, _ = DirectConversation.objects.get_or_create(
                    family=family, user1=user1, user2=user2
                )
                return redirect(
                    'chat:conversation', conversation_id=conversation.id
                )

    return render(request, 'chat/conversation_form.html', {'form': form})


@login_required
def conversation(request, conversation_id):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    direct_conversation = _direct_conversation(
        membership, request.user, conversation_id
    )
    if direct_conversation is None:
        raise Http404
    other_user = direct_conversation.get_other_user(request.user)

    if request.method == 'POST':
        form = DirectMessageForm(data=request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.conversation = direct_conversation
            message.sender = request.user
            message.save()
            direct_conversation.updated_at = timezone.now()
            direct_conversation.save(update_fields=['updated_at'])
            return redirect(
                'chat:conversation', conversation_id=direct_conversation.id
            )
    else:
        form = DirectMessageForm()

    context = {
        'conversation': direct_conversation,
        'other_user': other_user,
        'direct_messages': direct_conversation.messages.select_related('sender'),
        'form': form,
    }
    return render(request, 'chat/conversation.html', context)


def _since_id(request):
    try:
        return max(0, int(request.GET.get('since_id', 0)))
    except (TypeError, ValueError):
        return 0


def _polling_response(queryset, since_id, sender_field):
    message_list = list(queryset[:100])
    payload = []
    for message in message_list:
        sender = getattr(message, sender_field)
        payload.append(
            {
                'id': message.id,
                'body': message.body,
                'sender_id': sender.id,
                'sender': sender.username,
                'created_at': message.created_at.isoformat(),
            }
        )
    response = JsonResponse(
        {
            'messages': payload,
            'last_id': message_list[-1].id if message_list else since_id,
        }
    )
    response['Cache-Control'] = 'no-store'
    return response


@login_required
@require_GET
def room_messages(request, room_id):
    membership = get_membership(request.user)
    if membership is None:
        return JsonResponse({'detail': 'Familie erforderlich.'}, status=403)

    chat_room = ChatRoom.objects.filter(
        pk=room_id, family=membership.family
    ).first()
    if chat_room is None:
        return JsonResponse({'detail': 'Nicht gefunden.'}, status=404)

    since_id = _since_id(request)
    messages = (
        chat_room.messages.select_related('author')
        .filter(id__gt=since_id)
        .order_by('id')
    )
    return _polling_response(messages, since_id, 'author')


@login_required
@require_GET
def direct_messages(request, conversation_id):
    membership = get_membership(request.user)
    if membership is None:
        return JsonResponse({'detail': 'Familie erforderlich.'}, status=403)

    direct_conversation = _direct_conversation(
        membership, request.user, conversation_id
    )
    if direct_conversation is None:
        return JsonResponse({'detail': 'Nicht gefunden.'}, status=404)

    since_id = _since_id(request)
    messages = (
        direct_conversation.messages.select_related('sender')
        .filter(id__gt=since_id)
        .order_by('id')
    )
    return _polling_response(messages, since_id, 'sender')
