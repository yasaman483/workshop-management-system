from pydantic import BaseModel, ConfigDict

from app.modules.auth.models import UserRole
from app.modules.auth.schemas import UserBase


class AdminCreate(UserBase):
    pass

class AdminProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    phone: str
    role: UserRole