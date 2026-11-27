import random
import uuid
from io import BytesIO

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.files.base import ContentFile
from django.db import models
from django.db.models.functions import Lower
from PIL import Image, ImageDraw, ImageFont

from .validators import transform_phone, validate_github_url, validate_phone

AVATAR_SIZE = 256
AVATAR_FONT_PATH = (
    settings.BASE_DIR / "static" / "fonts" / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
)

AVATAR_BACKGROUND_COLORS = [
    "#F87171",
    "#FB923C",
    "#FBBF24",
    "#4ADE80",
    "#34D399",
    "#22D3EE",
    "#60A5FA",
    "#818CF8",
    "#C084FC",
    "#F472B6",
]


def user_avatar_upload_path(instance, filename):
    return f"avatars/{uuid.uuid4()}.png"


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user_main(self, email, password, **other):
        if not email:
            raise ValueError("Email обязателен")
        email = self.normalize_email(email).strip().lower()
        user = self.model(email=email, **other)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **other):
        other.setdefault("is_staff", False)
        other.setdefault("is_superuser", False)
        return self.create_user_main(email, password, **other)

    def create_superuser(self, email, password=None, **other):
        other.setdefault("is_staff", True)
        other.setdefault("is_superuser", True)

        if other.get("is_staff") is not True:
            raise ValueError("У суперпользователя должен быть is_staff=True")
        if other.get("is_superuser") is not True:
            raise ValueError("У суперпользователя должен быть is_superuser=True")

        return self.create_user_main(email, password, **other)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("Email", unique=True)
    name = models.CharField("Имя", max_length=124)
    surname = models.CharField("Фамилия", max_length=124)
    avatar = models.ImageField("Аватар", upload_to=user_avatar_upload_path, blank=True)
    phone = models.CharField(
        "Телефон",
        max_length=12,
        unique=True,
        null=True,
        blank=True,
        validators=[validate_phone],
    )
    github_url = models.URLField("GitHub", blank=True, validators=[validate_github_url])
    about = models.CharField("О себе", max_length=256, blank=True)
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Администратор", default=False)
    favorites = models.ManyToManyField(
        "projects.Project",
        related_name="interested_users",
        blank=True,
        verbose_name="Избранные проекты",
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["id"]
        constraints = [models.UniqueConstraint(Lower("email"), name="users_email_ci_unique")]

    def __str__(self):
        return f"{self.name} {self.surname} {self.email}"

    def clean(self):
        super().clean()
        self.email = self.email.strip().lower()
        self.phone = transform_phone(self.phone) if self.phone else None

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        self.phone = transform_phone(self.phone) if self.phone else None
        if not self.avatar:
            self.avatar = self._generate_avatar()
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"avatar"}
        super().save(*args, **kwargs)

    def _generate_avatar(self):
        letter = (self.name or self.email or "?")[0].upper()
        color = random.choice(AVATAR_BACKGROUND_COLORS)

        image = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), color)
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype(str(AVATAR_FONT_PATH), AVATAR_SIZE // 2)

        left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
        text_width, text_height = right - left, bottom - top
        position = (
            (AVATAR_SIZE - text_width) / 2 - left,
            (AVATAR_SIZE - text_height) / 2 - top,
        )
        draw.text(position, letter, fill="#FFFFFF", font=font)

        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return ContentFile(buffer.getvalue(), name=f"{uuid.uuid4()}.png")
