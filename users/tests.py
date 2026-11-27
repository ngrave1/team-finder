from io import BytesIO
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from projects.models import Project

from .forms import EditProfileForm
from .models import User


class AccountTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.media = TemporaryDirectory()
        cls.settings_override = override_settings(MEDIA_ROOT=cls.media.name)
        cls.settings_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.settings_override.disable()
        cls.media.cleanup()

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "member@example.com",
            "password",
            name="Мария",
            surname="Иванова",
            phone="89991234567",
        )
        cls.other = User.objects.create_user(
            "other@example.com",
            "password",
            name="Иван",
            surname="Петров",
        )


class UserTests(AccountTestCase):
    def test_avatar_and_phone(self):
        self.assertEqual(self.user.phone, "+79991234567")
        with self.user.avatar.open() as avatar:
            image = Image.open(avatar)
            self.assertEqual(image.size, (256, 256))
            self.assertEqual(image.format, "PNG")

    def test_registration_allows_multiple_users_without_phone(self):
        for index in range(2):
            response = self.client.post(
                reverse("users:register"),
                {
                    "name": "Анна",
                    "surname": "Смирнова",
                    "email": f"new{index}@example.com",
                    "password": "User-registration-42!",
                },
            )
            self.assertRedirects(response, reverse("users:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_case_insensitive_email_uniqueness(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "Другой",
                "surname": "Человек",
                "email": "MEMBER@EXAMPLE.COM",
                "password": "password",
            },
        )
        self.assertIn("email", response.context["form"].errors)
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user("MEMBER@EXAMPLE.COM", "password")

    def test_sign_in_and_safe_next(self):
        response = self.client.post(
            reverse("users:login") + "?next=https://evil.example",
            {
                "email": "MEMBER@EXAMPLE.COM",
                "password": "password",
            },
        )
        self.assertRedirects(response, reverse("projects:list"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)
        self.client.get(reverse("users:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_inactive_user_cannot_sign_in(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        response = self.client.post(
            reverse("users:login"),
            {
                "email": self.user.email,
                "password": "password",
            },
        )
        self.assertContains(response, "Неверный email или пароль")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_profile_validates_phone_and_github(self):
        for phone, github, field in [
            ("89991234567", "https://github.com/user", "phone"),
            ("123", "https://github.com/user", "phone"),
            ("89990000000", "https://github.com.evil.example/user", "github_url"),
        ]:
            form = EditProfileForm(
                {
                    "name": "Иван",
                    "surname": "Петров",
                    "email": self.other.email,
                    "phone": phone,
                    "github_url": github,
                },
                instance=self.other,
            )
            self.assertFalse(form.is_valid())
            self.assertIn(field, form.errors)

        form = EditProfileForm(
            {
                "name": "Иван",
                "surname": "Петров",
                "email": self.user.email.upper(),
                "phone": "+79990000000",
            },
            instance=self.other,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_profile_updates_only_current_user_and_accepts_image(self):
        buffer = BytesIO()
        Image.new("RGB", (40, 40)).save(buffer, "PNG")
        avatar = SimpleUploadedFile("avatar.png", buffer.getvalue(), content_type="image/png")
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:edit_profile"),
            {
                "name": "Новое имя",
                "email": "new-member@example.com",
                "surname": "Иванова",
                "phone": "89991234567",
                "github_url": "https://github.com/example",
                "avatar": avatar,
                "id": self.other.pk,
            },
        )
        self.assertRedirects(response, reverse("users:detail", args=[self.user.pk]))
        self.user.refresh_from_db()
        self.other.refresh_from_db()
        self.assertEqual(self.user.name, "Новое имя")
        self.assertEqual(self.user.email, "new-member@example.com")
        self.assertEqual(self.other.name, "Иван")

    def test_password_change_preserves_session(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:change_password"),
            {
                "old_password": "password",
                "new_password1": "changed-password-42",
                "new_password2": "changed-password-42",
            },
        )
        self.assertRedirects(response, reverse("users:detail", args=[self.user.pk]))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("changed-password-42"))
        self.assertEqual(self.client.get(reverse("users:edit_profile")).status_code, 200)

    def test_public_pages_and_private_forms(self):
        for name, args in [
            ("users:list", []),
            ("users:detail", [self.user.pk]),
            ("users:register", []),
            ("users:login", []),
        ]:
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200)
        for name in ("users:edit_profile", "users:change_password"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_user_order_pagination_and_filters(self):
        mine = Project.objects.create(name="Мой", owner=self.user)
        other = Project.objects.create(name="Чужой", owner=self.other)
        mine.participants.add(self.user, self.other)
        other.participants.add(self.other, self.user)
        self.user.favorites.add(other)
        self.other.favorites.add(mine)
        self.client.force_login(self.user)
        expected = {
            "owners-of-favorite-projects": {self.other.pk},
            "owners-of-participating-projects": {self.user.pk, self.other.pk},
            "interested-in-my-projects": {self.other.pk},
            "participants-of-my-projects": {self.user.pk, self.other.pk},
        }
        for name, ids in expected.items():
            response = self.client.get(reverse("users:list"), {"filter": name})
            self.assertEqual({u.pk for u in response.context["participants"]}, ids)
        self.client.logout()
        response = self.client.get(reverse("users:list"), {"filter": "owners-of-favorite-projects"})
        self.assertEqual(response.context["active_filter"], "")
        self.assertEqual(list(response.context["participants"]), [self.other, self.user])

    def test_admin_user_forms(self):
        admin = User.objects.create_superuser(
            "admin@example.com",
            "test-admin-password",
            name="Админ",
            surname="Тест",
        )
        self.client.force_login(admin)
        for path in (
            "/admin/users/user/",
            "/admin/users/user/add/",
            f"/admin/users/user/{self.user.pk}/change/",
        ):
            self.assertEqual(self.client.get(path).status_code, 200)

    def test_user_pagination_preserves_filter(self):
        project = Project.objects.create(name="Избранный проект", owner=self.user)
        for index in range(13):
            user = User.objects.create_user(
                f"reader{index}@example.com",
                "password",
                name="Участник",
                surname="Тест",
            )
            user.favorites.add(project)
        self.client.force_login(self.user)
        selected = "interested-in-my-projects"
        response = self.client.get(reverse("users:list"), {"filter": selected})
        self.assertEqual(len(response.context["participants"]), 12)
        self.assertContains(response, f"page=2&amp;filter={selected}")
        response = self.client.get(reverse("users:list"), {"filter": selected, "page": 2})
        self.assertEqual(len(response.context["participants"]), 1)
