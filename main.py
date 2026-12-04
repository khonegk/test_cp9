from typing import Optional
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
app = FastAPI()

users = {}
tokens = {}

class Registration(BaseModel):
    username: str
    password: str
    email: str
    name: str
class Login(BaseModel):
    username: str
    password: str
class ProfileUpdate(BaseModel):
    email: str
    name: str

@app.post("/api/register", status_code=201)
async def register(data: Registration):  # возвращает токен доступа
    # не разрешает создать несколько аккаунтов с одним именем
    if data.username in users:
        raise HTTPException(status_code=409, detail="Пользователь уже существует")
    # сохраняет данные пользователя
    users[data.username] = data.dict()
    # создаёт учебный токен и связываем его с именем пользователя
    token = "token-{}".format(data.username)
    tokens[token] = data.username
    # возвращаем токен с кодом ответа 201
    return {"access_token": token, "token_type": "bearer"}

@app.post("/api/login")
async def login(data: Login):  # проверяет учётные данные и выполняет вход
    # находит пользователя и сравниваем переданный пароль с сохранённым
    user = users.get(data.username)
    if not user or user["password"] != data.password:
        raise HTTPException(status_code=401, detail="Неверное имя пользователя или пароль")
    # при успешном входе возвращаем токен доступа
    token = "token-{}".format(data.username)
    tokens[token] = data.username
    return {"access_token": token, "token_type": "bearer"}

def get_username(authorization: Optional[str]):  # проверяет токен в заголовке Authorization
    # проверяет что заголовок передан в формате Bearer
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Требуется авторизация")
    # убирает префикс Bearer и ищем пользователя которому принадлежит токен
    token = authorization[len("Bearer "):]
    username = tokens.get(token)
    # неизвестный токен не даёт доступ к данным
    if not username:
        raise HTTPException(status_code=401, detail="Недействительный токен")
    return username

@app.get("/api/profile")
async def get_profile(authorization: Optional[str] = Header(default=None)):  # возвращает профиль авторизованного пользователя
    # получает пользователя после проверки токена и не включает пароль в ответ
    username = get_username(authorization)
    user = users[username]
    return {"username": username, "email": user["email"], "name": user["name"]}

@app.put("/api/profile")
async def update_profile(
    data: ProfileUpdate,
    authorization: Optional[str] = Header(default=None),
    ):
    # обновляет имя и email и роверяет токен прежде чем менять данные профиля
    username = get_username(authorization)
    # сохраняет новые имя и email, затем возвращаем обновлённый профиль.
    users[username].update(data.dict())
    return {"username": username, "email": data.email, "name": data.name}