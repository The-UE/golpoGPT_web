import hmac

from fastapi import FastAPI
from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request

from app.core.config import settings
from app.database.database import database_engine
from app.database.models import Conversation, Message, User


class AdminAuth(AuthenticationBackend):  # session-based login gate protecting /admin
    async def login(self, request: Request) -> bool:
        form = await request.form()
        username = str(form.get("username", ""))
        password = str(form.get("password", ""))
        valid_user = hmac.compare_digest(username, settings.ADMIN_USERNAME)
        valid_pass = hmac.compare_digest(password, settings.ADMIN_PASSWORD)
        if valid_user and valid_pass:
            request.session.update({"admin_authenticated": True})
            return True
        return False

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        return bool(request.session.get("admin_authenticated"))


class UserAdmin(ModelView, model=User):  # browse/manage users (hides password hashes)
    name = "User"
    name_plural = "Users"
    column_list = [User.id, User.username, User.email, User.is_active, User.created_at]
    column_searchable_list = [User.username, User.email]
    column_details_exclude_list = [User.hashed_password]
    form_excluded_columns = [User.hashed_password, User.conversations]
    can_create = False  # create users via /auth/register so passwords stay Argon2-hashed


class ConversationAdmin(ModelView, model=Conversation):  # browse/manage conversations
    name = "Conversation"
    name_plural = "Conversations"
    column_list = [Conversation.id, Conversation.user_id, Conversation.title, Conversation.created_at, Conversation.updated_at]
    column_searchable_list = [Conversation.title]


class MessageAdmin(ModelView, model=Message):  # browse/manage messages
    name = "Message"
    name_plural = "Messages"
    column_list = [Message.id, Message.conversation_id, Message.role, Message.created_at]


def setup_admin(app: FastAPI) -> Admin:  # mount SQLAdmin dashboard at /admin
    auth_backend = AdminAuth(secret_key=settings.SECRET_KEY)
    admin = Admin(app=app, engine=database_engine, title="GolpoGPT Admin", authentication_backend=auth_backend)
    admin.add_view(UserAdmin)
    admin.add_view(ConversationAdmin)
    admin.add_view(MessageAdmin)
    return admin
