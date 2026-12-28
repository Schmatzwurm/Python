from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import Http404

from families.models import get_membership

from .models import Topic, Entry
from .forms import TopicForm, EntryForm


def index(request):
    """Send signed-in users to their family dashboard."""
    if request.user.is_authenticated:
        return redirect('families:dashboard')
    return render(request, 'learning_logs/index.html')

@login_required
def topics(request):
    """Show the user's topics and family-visible topics from other members."""
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    family = membership.family
    topics = Topic.objects.filter(owner=request.user).order_by('date_added')
    public_topics = (Topic.objects
        .filter(public=True, owner__family_membership__family=family)
        .exclude(owner=request.user)
        .order_by('date_added'))

    context = {'topics': topics, 'public_topics': public_topics}
    return render(request, 'learning_logs/topics.html', context)

@login_required
def topic(request, topic_id):
    """Show a topic if it is owned by the user or visible in their family."""
    topic = Topic.objects.get(id=topic_id)
    membership = get_membership(request.user)
    is_owner = topic.owner_id == request.user.id
    same_family = (
        membership is not None
        and Topic.objects.filter(
            pk=topic.pk,
            owner__family_membership__family=membership.family,
        ).exists()
    )

    if not is_owner and not (topic.public and same_family):
        raise Http404

    entries = topic.entry_set.order_by('-date_added')
    context = {'topic': topic, 'entries': entries, 'is_owner': is_owner}
    return render(request, 'learning_logs/topic.html', context)

@login_required
def new_topic(request):
    """Add a new topic."""
    if request.method != 'POST':
        # No data submitted; create a blank form.
        form = TopicForm()
    else:
        # POST data submitted; process data.
        form = TopicForm(data=request.POST)
        if form.is_valid():
            new_topic = form.save(commit=False)
            new_topic.owner = request.user
            new_topic.save()
            return redirect('learning_logs:topics')

    # Display a blank or invalid form.
    context = {'form': form}
    return render(request, 'learning_logs/new_topic.html', context)

@login_required
def edit_topic(request, topic_id):
    """Edit a topic's text or visibility."""
    topic = Topic.objects.get(id=topic_id)
    if topic.owner != request.user:
        raise Http404

    if request.method != 'POST':
        form = TopicForm(instance=topic)
    else:
        form = TopicForm(instance=topic, data=request.POST)
        if form.is_valid():
            form.save()
            return redirect('learning_logs:topic', topic_id=topic.id)

    context = {'topic': topic, 'form': form}
    return render(request, 'learning_logs/edit_topic.html', context)


@login_required
def new_entry(request, topic_id):
    """Add a new entry for a particular topic."""
    topic = Topic.objects.get(id=topic_id)
    if topic.owner != request.user:
        raise Http404

    if request.method != 'POST':
        # No data submitted; create a blank form.
        form = EntryForm()
    else:
        # POST data submitted; process data.
        form = EntryForm(data=request.POST)
        if form.is_valid():
            new_entry = form.save(commit=False)
            new_entry.topic = topic
            new_entry.save()
            return redirect('learning_logs:topic', topic_id=topic_id)

    # Display a blank or invalid form.
    context = {'topic': topic, 'form': form}
    return render(request, 'learning_logs/new_entry.html', context)

@login_required
def edit_entry(request, entry_id):
    """Edit an existing entry."""
    entry = Entry.objects.get(id=entry_id)
    topic = entry.topic
    if topic.owner != request.user:
        raise Http404

    if request.method != 'POST':
        # Initial request; pre-fill form with the current entry.
        form = EntryForm(instance=entry)
    else:
        # POST data submitted; process data.
        form = EntryForm(instance=entry, data=request.POST)
        if form.is_valid():
            form.save()
            return redirect('learning_logs:topic', topic_id=topic.id)

    context = {'entry': entry, 'topic': topic, 'form': form}
    return render(request, 'learning_logs/edit_entry.html', context)