from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone

from families.models import get_membership

from .forms import EventForm, TaskForm
from .models import Event, Task


def _membership_or_redirect(request):
    membership = get_membership(request.user)
    if membership is None:
        messages.error(request, 'Du bist noch keiner Familie zugeordnet.')
        return None, redirect('families:dashboard')
    return membership, None


def _event_form(request, family, event=None):
    if request.method != 'POST':
        return EventForm(instance=event), False

    form = EventForm(data=request.POST, instance=event)
    if not form.is_valid():
        return form, False

    saved_event = form.save(commit=False)
    saved_event.family = family
    if event is None:
        saved_event.created_by = request.user
    saved_event.save()
    return None, True


def _task_form(request, family, task=None):
    if request.method != 'POST':
        return TaskForm(family=family, instance=task), False

    form = TaskForm(data=request.POST, family=family, instance=task)
    if not form.is_valid():
        return form, False

    saved_task = form.save(commit=False)
    saved_task.family = family
    if task is None:
        saved_task.created_by = request.user
    saved_task.save()
    return None, True


@login_required
def calendar(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    now = timezone.now()
    events = Event.objects.filter(family=membership.family).select_related(
        'created_by'
    )
    context = {
        'upcoming_events': events.filter(start_at__gte=now),
        'past_events': events.filter(start_at__lt=now),
    }
    return render(request, 'planning/calendar.html', context)


@login_required
def new_event(request):
    membership, response = _membership_or_redirect(request)
    if response is not None:
        return response

    form, saved = _event_form(request, membership.family)
    if saved:
        messages.success(request, 'Termin wurde angelegt.')
        return redirect('planning:calendar')
    return render(request, 'planning/event_form.html', {'form': form, 'event': None})


@login_required
def edit_event(request, event_id):
    membership, response = _membership_or_redirect(request)
    if response is not None:
        return response

    event = Event.objects.filter(
        pk=event_id, family=membership.family
    ).first()
    if event is None:
        raise Http404

    form, saved = _event_form(request, membership.family, event)
    if saved:
        messages.success(request, 'Termin wurde gespeichert.')
        return redirect('planning:calendar')
    return render(
        request, 'planning/event_form.html', {'form': form, 'event': event}
    )


@login_required
def delete_event(request, event_id):
    membership, response = _membership_or_redirect(request)
    if response is not None:
        return response
    if request.method != 'POST':
        return redirect('planning:calendar')

    event = Event.objects.filter(
        pk=event_id, family=membership.family
    ).first()
    if event is None:
        raise Http404
    event.delete()
    messages.success(request, 'Termin wurde gelöscht.')
    return redirect('planning:calendar')


@login_required
def tasks(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    tasks = Task.objects.filter(family=membership.family).select_related(
        'assignee', 'created_by'
    )
    context = {
        'open_tasks': tasks.filter(is_done=False).order_by(
            F('due_date').asc(nulls_last=True), 'created_at'
        ),
        'done_tasks': tasks.filter(is_done=True).order_by('-completed_at'),
    }
    return render(request, 'planning/tasks.html', context)


@login_required
def new_task(request):
    membership, response = _membership_or_redirect(request)
    if response is not None:
        return response

    form, saved = _task_form(request, membership.family)
    if saved:
        messages.success(request, 'Aufgabe wurde angelegt.')
        return redirect('planning:tasks')
    return render(request, 'planning/task_form.html', {'form': form, 'task': None})


@login_required
def edit_task(request, task_id):
    membership, response = _membership_or_redirect(request)
    if response is not None:
        return response

    task = Task.objects.filter(pk=task_id, family=membership.family).first()
    if task is None:
        raise Http404

    form, saved = _task_form(request, membership.family, task)
    if saved:
        messages.success(request, 'Aufgabe wurde gespeichert.')
        return redirect('planning:tasks')
    return render(
        request, 'planning/task_form.html', {'form': form, 'task': task}
    )


@login_required
def toggle_task(request, task_id):
    membership, response = _membership_or_redirect(request)
    if response is not None:
        return response
    if request.method != 'POST':
        return redirect('planning:tasks')

    task = Task.objects.filter(pk=task_id, family=membership.family).first()
    if task is None:
        raise Http404
    task.is_done = not task.is_done
    task.completed_at = timezone.now() if task.is_done else None
    task.save(update_fields=['is_done', 'completed_at', 'updated_at'])
    return redirect('planning:tasks')


@login_required
def delete_task(request, task_id):
    membership, response = _membership_or_redirect(request)
    if response is not None:
        return response
    if request.method != 'POST':
        return redirect('planning:tasks')

    task = Task.objects.filter(pk=task_id, family=membership.family).first()
    if task is None:
        raise Http404
    task.delete()
    messages.success(request, 'Aufgabe wurde gelöscht.')
    return redirect('planning:tasks')
