import httpx
import pytest
import pytest_asyncio
from main import app, tokens, users

@pytest_asyncio.fixture
async def client(event_loop):
    # создаёт клиент и очищает данные перед каждым тестом
    users.clear()
    tokens.clear()
    # ASGITransport направляет запросы прямо в FastAPI
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client

async def create_user(client):
    # регистрирует тестового пользователя
    return await client.post("/api/register", json={
        "username": "testuser",
        "password": "testpass",
        "email": "testuser@example.com",
        "name": "Тестовый пользователь",
    })

@pytest.mark.asyncio
async def test_register_success(client, event_loop):  # проверяет успешную регистрацию и получение токена
    # Проверяем код 201 и наличие токена в ответе.
    response = await create_user(client)
    assert response.status_code == 201
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"

@pytest.mark.asyncio
async def test_register_duplicate_user(client, event_loop):  # проверяет отказ при повторной регистрации пользователя
    # повторная регистрация с тем же именем должна вернуть 409
    await create_user(client)
    response = await create_user(client)
    assert response.status_code == 409
    assert response.json()["detail"] == "Пользователь уже существует"

@pytest.mark.asyncio
async def test_login_success(client, event_loop):  # проверяет вход с правильными данными и выдачу токена
    # сначала создаём аккаунт затем проверяем успешный вход.
    await create_user(client)
    response = await client.post("/api/login", json={
        "username": "testuser", "password": "testpass"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

@pytest.mark.asyncio
@pytest.mark.parametrize("password", ["wrong", ""])
async def test_login_wrong_password(client, event_loop, password):  # проверяет отказ для неверного и пустого пароля
    # запускает один тест с разными неверными паролями
    await create_user(client)
    response = await client.post("/api/login", json={
        "username": "testuser", "password": password
    })
    assert response.status_code == 401
    assert response.json()["detail"] == "Неверное имя пользователя или пароль"

@pytest.mark.asyncio
async def test_view_profile(client, event_loop):  # проверяет получение профиля с действительным токеном
    # передаёт токен в заголовке Authorization в формате Bearer
    registered = await create_user(client)
    token = registered.json()["access_token"]
    response = await client.get(
        "/api/profile", headers={"Authorization": "Bearer " + token}
    )
    assert response.status_code == 200
    assert response.json() == {
        "username": "testuser",
        "email": "testuser@example.com",
        "name": "Тестовый пользователь",
    }

@pytest.mark.asyncio
async def test_view_profile_without_authorization(client, event_loop):  # проверяет запрет доступа к профилю без авторизации
    # без токена апи не должен раскрывать данные профиля
    response = await client.get("/api/profile")
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_update_profile(client, event_loop):  # проверяет изменение профиля и сохранение новых данных
    # после пут проверяет гет запросом что изменения действительно сохранились
    registered = await create_user(client)
    headers = {"Authorization": "Bearer " + registered.json()["access_token"]}
    updated = await client.put("/api/profile", headers=headers, json={
        "email": "new@example.com", "name": "Новое имя"
    })
    profile = await client.get("/api/profile", headers=headers)
    assert updated.status_code == 200
    assert profile.json()["email"] == "new@example.com"
    assert profile.json()["name"] == "Новое имя"

@pytest.mark.asyncio
async def test_update_profile_with_invalid_token(client, event_loop):  # проверяет отказ при попытке изменить профиль с неверным токеном
    # проверяет что поддельный токен не даёт изменить профиль
    response = await client.put(
        "/api/profile",
        headers={"Authorization": "Bearer invalid-token"},
        json={"email": "new@example.com", "name": "Новое имя"},
    )
    assert response.status_code == 401