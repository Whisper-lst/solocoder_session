from app.api.auth import router as auth_router, get_current_user, get_current_active_user
from app.api.users import router as users_router
from app.api.rooms import router as rooms_router
from app.api.messages import router as messages_router
from app.api.keys import router as keys_router
from app.api.sync import router as sync_router

router = auth_router

__all__ = [
    "auth_router",
    "users_router",
    "rooms_router",
    "messages_router",
    "keys_router",
    "sync_router",
    "get_current_user",
    "get_current_active_user",
]
