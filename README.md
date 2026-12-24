# Mutual Match ML API

FastAPI-сервис для ретроспективного предсказания взаимного мэтча в данных speed dating. Модель принимает 60 числовых признаков встречи и возвращает предсказанный класс и вероятность `match = 1`.

Финальная модель — стандартизированная логистическая регрессия, обученная на волнах 1–16 очищенного датасета.

## Команда

| Роль | Имя | Контакт |
|------|-----|---------|
| Участник | Фролов Вадим | @vadimf_s |
| Куратор | Абакумов Юрий | @fluloeo |

## Запуск через Docker

1. Создайте локальный файл настроек:

   ```bash
   cp .env.example .env
   ```

2. В `.env` задайте случайный `JWT_SECRET` и свои `API_PASSWORD` и `POSTGRES_PASSWORD`. Не отправляйте `.env` в Git.

3. Соберите и запустите приложение и PostgreSQL:

   ```bash
   docker compose up --build -d
   ```

   При старте API автоматически применяет миграции Alembic.

4. Откройте документацию API: <http://127.0.0.1:8000/docs>

Проверить контейнеры и логи:

```bash
docker compose ps
docker compose logs -f api
```

Остановить контейнеры:

```bash
docker compose down
```

Данные PostgreSQL сохраняются в Docker-томе. Чтобы удалить базу и историю, используйте `docker compose down -v`.

## Маршруты

- `GET /info` — описание сервиса и модели.
- `POST /auth/token` — выдача JWT по имени пользователя и паролю из `.env`.
- `POST /forward` — защищённый инференс; результат сохраняется в истории.
- `GET /history` — защищённая история с `limit`, `offset` и фильтром `model_version`.
- `DELETE /history` — защищённое удаление истории текущего пользователя.

`POST /forward` и маршруты истории требуют заголовок `Authorization: Bearer <token>`. JSON-схемы доступны в `/docs`.

### Пример запроса

Получите токен через `POST /auth/token` в Swagger. В терминале вставьте его в скрытый ввод:

```bash
printf "Вставьте access_token и нажмите Enter: "
read -s TOKEN
printf "\n"
```

Отправьте пример запроса:

```bash
curl -X POST "http://127.0.0.1:8000/forward" -H "Authorization: Bearer ${TOKEN}" -H "Content-Type: application/json" --data-binary @examples/sample_request.json
```

После запроса удалите токен из переменной:

```bash
unset TOKEN
```

Пример ответа:

```json
{
  "id": 1,
  "prediction": 0,
  "probability_match": 0.2442,
  "model_version": "logreg-scaled-v1",
  "created_at": "2026-12-24T12:59:37.945460"
}
```

`id`, вероятность и время зависят от текущего состояния базы и входных признаков.

## Модель и данные

Веса модели находятся в `artifacts/match_logreg.joblib`. Чтобы пересоздать артефакт из `speed_dating_clean.csv`, установите зависимости и выполните:

```bash
python scripts/train_model.py
```

Скрипт использует числовые признаки, исключая `match`, `decision`, `decision_o` и `wave`, обучает логистическую регрессию на волнах 1–16 и сохраняет модель вместе с порядком входных признаков.

## Миграции

В Docker миграция применяется при запуске API. Для локальной SQLite-базы:

```bash
alembic upgrade head
```

Новая миграция после изменения ORM-моделей:

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

## Тесты

Тесты используют отдельную временную SQLite-базу:

```bash
python -m pytest -q
```

Проверяются `/info`, успешный `/forward`, ошибка валидации `422`, отсутствие JWT `401`, фильтрация и пагинация истории, а также защищённое удаление.

## Архитектура

Маршруты находятся в `app/api`, Pydantic-схемы — в `app/schemas`, ORM-модель и сессия SQLAlchemy — в `app/models` и `app/db`, инференс — в `app/services`. Маршруты получают пользователя из проверенного JWT и сессию базы через `Depends`.

Например, `POST /forward` валидирует JSON схемой Pydantic, получает пользователя и сессию через зависимости, вызывает сервис модели, записывает результат через SQLAlchemy и возвращает Pydantic-ответ.

## Безопасность

`.env` содержит секрет JWT и локальные пароли. Он исключён из Git и Docker-контекста. Контейнер API работает от непривилегированного пользователя `appuser`.
