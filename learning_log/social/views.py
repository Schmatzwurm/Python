from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render

from families.models import get_membership

from .forms import CommentForm, PostForm
from .models import Post


def _accessible_post(request, post_id):
    membership = get_membership(request.user)
    if membership is None:
        return None, None
    post = Post.objects.visible_to(membership.family, request.user).filter(
        pk=post_id
    ).first()
    return membership, post


@login_required
def feed(request):
    membership = get_membership(request.user)
    if membership is None:
        return render(request, 'families/no_family.html')

    posts = Post.objects.visible_to(membership.family, request.user).select_related(
        'author'
    ).prefetch_related('comments__author')
    return render(request, 'social/feed.html', {'posts': posts})


@login_required
def new_post(request):
    membership = get_membership(request.user)
    if membership is None:
        messages.error(request, 'Du bist noch keiner Familie zugeordnet.')
        return redirect('families:dashboard')

    if request.method != 'POST':
        form = PostForm()
    else:
        form = PostForm(data=request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.family = membership.family
            post.author = request.user
            post.save()
            return redirect('social:feed')

    return render(request, 'social/new_post.html', {'form': form})


@login_required
def post_detail(request, post_id):
    membership, post = _accessible_post(request, post_id)
    if membership is None:
        return render(request, 'families/no_family.html')
    if post is None:
        raise Http404

    context = {
        'post': post,
        'comments': post.comments.select_related('author'),
        'comment_form': CommentForm(),
    }
    return render(request, 'social/post_detail.html', context)


@login_required
def add_comment(request, post_id):
    membership, post = _accessible_post(request, post_id)
    if membership is None:
        return render(request, 'families/no_family.html')
    if post is None:
        raise Http404
    if request.method != 'POST':
        return redirect('social:post_detail', post_id=post.id)

    form = CommentForm(data=request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        return redirect('social:post_detail', post_id=post.id)

    context = {
        'post': post,
        'comments': post.comments.select_related('author'),
        'comment_form': form,
    }
    return render(request, 'social/post_detail.html', context)
