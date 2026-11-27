from django.conf import settings
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods

from .forms import EditProfileForm, LoginForm, RegisterForm
from .models import User


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("projects:list")
    form = RegisterForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error("email", "Этот email уже зарегистрирован.")
        else:
            return redirect("users:login")
    return render(request, "users/register.html", {"form": form})


@require_http_methods(["GET", "POST"])
def sign_in(request):
    if request.user.is_authenticated:
        return redirect("projects:list")
    form = LoginForm(request.POST if request.method == "POST" else None, request=request)
    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        destination = request.GET.get("next", "")
        if url_has_allowed_host_and_scheme(
            destination,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(destination)
        return redirect("projects:list")
    return render(request, "users/login.html", {"form": form})


@require_http_methods(["GET", "POST"])
def sign_out(request):
    logout(request)
    return redirect("projects:list")


def user_list(request):
    users = User.objects.all().order_by("-pk")
    active_filter = ""
    if request.user.is_authenticated:
        filters = {
            "owners-of-favorite-projects": {"owned_projects__interested_users": request.user},
            "owners-of-participating-projects": {"owned_projects__participants": request.user},
            "interested-in-my-projects": {"favorites__owner": request.user},
            "participants-of-my-projects": {"participated_projects__owner": request.user},
        }
        selected = request.GET.get("filter", "")
        if selected in filters:
            active_filter = selected
            users = users.filter(**filters[selected]).distinct()
    page = Paginator(users, settings.PAGE_SIZE).get_page(request.GET.get("page"))
    return render(
        request,
        "users/participants.html",
        {
            "participants": page,
            "page_obj": page,
            "active_filter": active_filter,
        },
    )


def detail(request, pk):
    user = get_object_or_404(User.objects.prefetch_related("owned_projects__participants"), pk=pk)
    return render(request, "users/user-details.html", {"user": user})


@login_required
@require_http_methods(["GET", "POST"])
def edit_profile(request):
    form = EditProfileForm(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        instance=request.user,
    )
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error(None, "Этот email или номер телефона уже используется")
        else:
            return redirect("users:detail", pk=request.user.pk)
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
@require_http_methods(["GET", "POST"])
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return redirect("users:detail", pk=user.pk)
    return render(request, "users/change_password.html", {"form": form})
