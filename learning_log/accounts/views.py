from django.contrib.auth import login
from django.db import transaction
from django.shortcuts import redirect, render

from families.models import Family, Membership

from .forms import FamilyRegistrationForm


def register(request):
    """Register a new user with an existing family invite code."""
    if request.method != 'POST':
        form = FamilyRegistrationForm()
    else:
        form = FamilyRegistrationForm(data=request.POST)
        if form.is_valid():
            family = Family.objects.filter(
                invite_code=form.cleaned_data['invite_code']
            ).first()
            if family is None:
                form.add_error(
                    'invite_code', 'Dieser Familien-Code ist ungültig.'
                )
            else:
                with transaction.atomic():
                    new_user = form.save(commit=False)
                    new_user.save()
                    Membership.objects.create(
                        family=family,
                        user=new_user,
                        role=Membership.Role.MEMBER,
                    )
                login(request, new_user)
                return redirect('families:dashboard')

    return render(request, 'registration/register.html', {'form': form})
