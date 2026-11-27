from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods, require_POST

from users.models import User

from .forms import ProjectForm
from .models import Project


@ensure_csrf_cookie
def project_list(request):
    projects = Project.objects.select_related("owner").prefetch_related(
        "participants",
        "interested_users",
    )
    page = Paginator(projects, settings.PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "projects/project_list.html", {"projects": page, "page_obj": page})


@ensure_csrf_cookie
def detail(request, pk):
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related(
            "participants", "interested_users"
        ),
        pk=pk,
    )
    return render(request, "projects/project-details.html", {"project": project})


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def edit_project(request, pk=None):
    project = None
    if pk is not None:
        project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
        if project.owner_id != request.user.pk:
            return HttpResponseForbidden("Редактировать проект может только автор.")
    form = ProjectForm(request.POST if request.method == "POST" else None, instance=project)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        project.participants.add(request.user)
        return redirect("projects:detail", pk=project.pk)
    return render(
        request, "projects/create-project.html", {"form": form, "is_edit": pk is not None}
    )


@login_required
@ensure_csrf_cookie
def favorites(request):
    projects = request.user.favorites.select_related("owner").prefetch_related(
        "participants",
        "interested_users",
    )
    page = Paginator(projects, settings.PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "projects/favorite_projects.html", {"projects": page, "page_obj": page})


@login_required
@require_POST
@transaction.atomic
def toggle_favorite(request, pk):
    user = User.objects.select_for_update().get(pk=request.user.pk)
    project = get_object_or_404(Project, pk=pk)
    favorited = not user.favorites.filter(pk=pk).exists()
    if favorited:
        user.favorites.add(project)
    else:
        user.favorites.remove(project)
    return JsonResponse({"status": "ok", "favorited": favorited})


@login_required
@require_POST
@transaction.atomic
def toggle_participate(request, pk):
    project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
    if project.owner_id == request.user.pk:
        return JsonResponse(
            {"status": "error", "message": "Автор всегда участвует в проекте."}, status=403
        )
    participant = not project.participants.filter(pk=request.user.pk).exists()
    if participant and project.status == Project.Status.CLOSED:
        return JsonResponse({"status": "error", "message": "Проект уже закрыт."}, status=409)
    if participant:
        project.participants.add(request.user)
    else:
        project.participants.remove(request.user)
    return JsonResponse({"status": "ok", "participant": participant})


@login_required
@require_POST
@transaction.atomic
def complete(request, pk):
    project = get_object_or_404(Project.objects.select_for_update(), pk=pk)
    if project.owner_id != request.user.pk:
        return JsonResponse(
            {"status": "error", "message": "Завершить проект может только автор."}, status=403
        )
    if project.status != Project.Status.OPEN:
        return JsonResponse({"status": "error", "message": "Проект уже закрыт."}, status=409)
    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok", "project_status": "closed"})
