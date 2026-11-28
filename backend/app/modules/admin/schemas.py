from pydantic import BaseModel, ConfigDict

from app.modules.auth.models import UserRole


class AdminProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    phone: str
    role: UserRole