from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from users.models import User
from users.tests import AccountTestCase

from .models import Project


class ProjectTests(AccountTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.project = Project.objects.create(name="Тестовый проект", owner=cls.user)
        cls.project.participants.add(cls.user)

    def test_create_edit_and_ownership(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("projects:create"),
            {
                "name": "Новый проект",
                "description": "Описание",
                "status": "open",
                "github_url": "https://github.com/example/project",
                "owner": self.other.pk,
            },
        )
        project = Project.objects.get(name="Новый проект")
        self.assertRedirects(response, reverse("projects:detail", args=[project.pk]))
        self.assertEqual(project.owner, self.user)
        self.assertTrue(project.participants.filter(pk=self.user.pk).exists())
        response = self.client.post(
            reverse("projects:edit", args=[project.pk]),
            {
                "name": "Изменённый",
                "status": "closed",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.other)
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(reverse("projects:edit", args=[project.pk])).status_code, 403)

    def test_invalid_project_form(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("projects:create"),
            {
                "name": "",
                "status": "bad",
                "github_url": "https://gitlab.com/test",
            },
        )
        for field in ("name", "status", "github_url"):
            self.assertIn(field, response.context["form"].errors)

    def test_project_pages_and_pagination(self):
        Project.objects.bulk_create(
            [Project(name=f"Проект {index}", owner=self.user) for index in range(14)]
        )
        response = self.client.get(reverse("projects:list"))
        self.assertEqual(len(response.context["projects"]), 12)
        self.assertContains(response, "Далее")
        self.assertNotContains(response, 'class="project-fav-icon')
        second = self.client.get(reverse("projects:list"), {"page": 2})
        self.assertEqual(len(second.context["projects"]), 3)
        self.assertEqual(
            self.client.get(reverse("projects:detail", args=[self.project.pk])).status_code, 200
        )
        self.assertEqual(
            self.client.get(reverse("projects:detail", args=[999999])).status_code, 404
        )

    def test_favorites_toggle_and_isolation(self):
        self.client.force_login(self.other)
        url = reverse("projects:toggle_favorite", args=[self.project.pk])
        self.assertTrue(self.client.post(url).json()["favorited"])
        response = self.client.get(reverse("projects:favorites"))
        self.assertContains(response, self.project.name)
        self.assertContains(
            self.client.get(reverse("projects:detail", args=[self.project.pk])),
            'aria-pressed="true"',
        )
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get(reverse("projects:favorites")), self.project.name)
        self.client.force_login(self.other)
        self.assertFalse(self.client.post(url).json()["favorited"])

    def test_participation_and_completion(self):
        url = reverse("projects:toggle_participate", args=[self.project.pk])
        complete = reverse("projects:complete", args=[self.project.pk])
        self.client.force_login(self.other)
        self.assertTrue(self.client.post(url).json()["participant"])
        self.assertEqual(self.client.post(complete).status_code, 403)
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertEqual(self.client.post(complete).json()["project_status"], "closed")
        self.assertEqual(self.client.post(complete).status_code, 409)
        self.client.force_login(self.other)
        self.assertFalse(self.client.post(url).json()["participant"])
        self.assertEqual(self.client.post(url).status_code, 409)

    def test_ajax_requires_auth_post_and_csrf(self):
        for name in ("toggle_favorite", "toggle_participate", "complete"):
            url = reverse("projects:" + name, args=[self.project.pk])
            self.assertEqual(self.client.post(url).status_code, 302)
            self.client.force_login(self.user)
            self.assertEqual(self.client.get(url).status_code, 405)
            self.client.logout()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.other)
        url = reverse("projects:toggle_favorite", args=[self.project.pk])
        self.assertEqual(client.post(url).status_code, 403)
        client.get(reverse("projects:list"))
        token = client.cookies["csrftoken"].value
        self.assertEqual(client.post(url, HTTP_X_CSRFTOKEN=token).status_code, 200)

    def test_demo_command_is_repeatable(self):
        call_command("seed_demo", verbosity=0)
        counts = (User.objects.count(), Project.objects.count())
        call_command("seed_demo", verbosity=0)
        self.assertEqual(counts, (User.objects.count(), Project.objects.count()))
        self.assertTrue(User.objects.get(email="maria@yandex.ru").check_password("password"))
