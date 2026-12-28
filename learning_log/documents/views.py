from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render

from families.models import Membership, get_membership

from .forms import DocumentForm
from .models import Document


def _membership_or_none(request):
    return get_membership(request.user)


def _family_document(membership, document_id):
    return Document.objects.filter(
        pk=document_id, family=membership.family
    ).select_related('uploaded_by').first()


def _can_manage(document, membership):
    return (
        document.uploaded_by_id == membership.user_id
        or membership.role == Membership.Role.ADMIN
    )


@login_required
def index(request):
    membership = _membership_or_none(request)
    if membership is None:
        return render(request, 'families/no_family.html')

    documents = list(
        Document.objects.filter(family=membership.family).select_related(
            'uploaded_by'
        )
    )
    context = {
        'documents': documents,
        'photo_count': sum(document.is_image for document in documents),
        'membership': membership,
        'is_admin': membership.role == Membership.Role.ADMIN,
    }
    return render(request, 'documents/index.html', context)


@login_required
def new_document(request):
    membership = _membership_or_none(request)
    if membership is None:
        return render(request, 'families/no_family.html')

    if request.method != 'POST':
        form = DocumentForm()
    else:
        form = DocumentForm(data=request.POST, files=request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.family = membership.family
            document.uploaded_by = request.user
            document.save()
            messages.success(request, 'Datei wurde hochgeladen.')
            return redirect('documents:index')

    return render(request, 'documents/document_form.html', {'form': form})


@login_required
def download(request, document_id):
    membership = _membership_or_none(request)
    if membership is None:
        return render(request, 'families/no_family.html')

    document = _family_document(membership, document_id)
    if document is None:
        raise Http404

    try:
        file_handle = document.file.open('rb')
    except (FileNotFoundError, ValueError):
        raise Http404

    content_type = document.content_type if document.is_image else 'application/octet-stream'
    response = FileResponse(
        file_handle,
        content_type=content_type,
        as_attachment=not document.is_image,
        filename=Path(document.file.name).name,
    )
    response['X-Content-Type-Options'] = 'nosniff'
    return response


@login_required
def delete_document(request, document_id):
    membership = _membership_or_none(request)
    if membership is None:
        return render(request, 'families/no_family.html')
    if request.method != 'POST':
        return redirect('documents:index')

    document = _family_document(membership, document_id)
    if document is None:
        raise Http404
    if not _can_manage(document, membership):
        raise PermissionDenied

    file = document.file
    document.delete()
    file.delete(save=False)
    messages.success(request, 'Datei wurde gelöscht.')
    return redirect('documents:index')
