# TeamFinder

Используются Python 3.13, Django 5.2, PostgreSQL 16, Gunicorn и Nginx. Проект содержит регистрацию по email, профили с аватарами, создание и редактирование проектов, участие, завершение проектов, избранное.

## Запуск целиком в Docker

Нужны Docker Desktop и Docker Compose. Выполните из корня репозитория.

```bash
cp .env_example .env
```

Укажите в `.env` собственные `DJANGO_SECRET_KEY` и `POSTGRES_PASSWORD`. Ключ можно получить командой `python3 -c 'import secrets; print(secrets.token_urlsafe(50))'`. Оставьте `TASK_VERSION=1`. По умолчанию PostgreSQL доступен локально на порту 5436.

```bash
docker compose up -d --build
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py createsuperuser
```

При старте контейнера `web` автоматически выполняются миграции, затем запускается Gunicorn. Nginx обслуживает сайт. Контейнер приложения работает с `DEBUG=False`.

Сайт доступен по адресу <http://localhost:8000/>, админка по адресу <http://localhost:8000/admin/>. Готовность приложения можно проверить командой `docker compose logs web`. При первом запуске дождитесь сообщения о запуске Gunicorn.

База, аватары и собранная статика сохраняются в Docker volumes. `docker compose down` останавливает приложение с сохранением данных. Повторный запуск выполняется командой `docker compose up -d`. Ключ `-v` у `down` удаляет volumes вместе с данными.

При использовании другого домена добавьте его в `DJANGO_ALLOWED_HOSTS`, а полный адрес со схемой — в `DJANGO_CSRF_TRUSTED_ORIGINS`. HTTPS на внешнем сервере настраивается на обратном прокси. В репозитории подготовлен запуск для локальной проверки по HTTP.

## Локальная разработка

Создайте `.env` по инструкции выше. `POSTGRES_HOST=localhost`, `POSTGRES_PORT=5436`, `DJANGO_DEBUG=True`.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
docker compose up -d db
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

## Демонстрационные данные

Команда `seed_demo` создаёт три аккаунта, по проекту от каждого, пример избранного и участия. Её можно запускать повторно. Пароли существующих пользователей сохраняются.

| Email | Пароль нового аккаунта |
| --- | --- |
| maria@yandex.ru | password |
| ivan@example.com | password |
| anna@example.com | password |

Суперпользователь создаётся отдельно через `createsuperuser`. 

## Проверка

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --noinput
pip install ruff==0.14.5
ruff check .
```

Для тестов нужна запущенная PostgreSQL и пользователь БД с правом создания тестовой базы. Тесты используют отдельную БД и временную папку для аватаров.

В полном Docker-запуске тесты выполняются командой `docker compose exec web python manage.py test --noinput`.

GitHub Actions запускает проверку стиля, конфигурации, миграций и тесты на PostgreSQL при push и pull request.

## Дополнительно

Пользователи отображаются от новых к старым согласно чек-листу. Фильтр сохраняется при переключении страниц. В рекомендациях предложена сортировка по возрастанию id.
Форма профиля дополнена редактированием email согласно основному функциональному описанию. В рекомендациях это поле не перечислено. Email проверяется на уникальность без учёта регистра.
Номер телефона отсутствует при регистрации. В БД это `NULL`, чтобы несколько новых аккаунтов могли зарегистрироваться без телефона. При редактировании профиля номер обязателен, нормализуется к `+7` и проверяется на уникальность. Миграция нормализует существующие номера и email.
Автор автоматически становится участником проекта. Удалить собственное участие через пользовательский интерфейс нельзя. Присоединиться к закрытому проекту нельзя, выйти из него можно.
На главной отображаются все проекты, включая закрытые, согласно рекомендациям для варианта 1.
Миграции хранятся в Git. `.env`, локальные аватары, виртуальное окружение и собранная статика исключены из репозитория.
