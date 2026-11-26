from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, model_validator


def text(limit: int):
    return StringConstraints(strip_whitespace=True, min_length=1, max_length=limit)


def normalize_phone(value):
    if isinstance(value, str):
        value = value.strip().translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789'))
        if value.startswith('+98'):
            value = '0' + value[3:]
    return value


Name = Annotated[str, text(150)]
CityId = Annotated[int, Field(ge=1)]
Address = Annotated[str, text(2000)]
Description = Annotated[str | None, Field(default=None, max_length=2000)]
Phone = Annotated[str, StringConstraints(pattern=r'^0[0-9]{10}$'), BeforeValidator(normalize_phone)]
Latitude = Annotated[Decimal, Field(ge=-90, le=90, allow_inf_nan=False), AfterValidator(lambda v: round(v, 6))]
Longitude = Annotated[Decimal, Field(ge=-180, le=180, allow_inf_nan=False), AfterValidator(lambda v: round(v, 6))]
DeadlineHours = Annotated[int, Field(ge=0, le=32767)]
SpecialtyIds = Annotated[list[Annotated[int, Field(ge=1)]], Field(max_length=50)]


class WorkshopCreate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Name
    phone: Phone
    city_id: CityId
    address: Address
    latitude: Latitude | None = None
    longitude: Longitude | None = None
    description: Description = None
    change_deadline_hours: DeadlineHours = 12
    specialty_ids: SpecialtyIds = Field(default_factory=list)

    @model_validator(mode='after')
    def validate_coordinates_pair(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError('Send both latitude and longitude, or omit both to geocode from address')
        return self


class WorkshopPatch(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Name | None = None
    phone: Phone | None = None
    city_id: CityId | None = None
    address: Address | None = None
    latitude: Latitude | None = None
    longitude: Longitude | None = None
    description: Description = None
    change_deadline_hours: DeadlineHours | None = None
    specialty_ids: SpecialtyIds | None = None

    @model_validator(mode='after')
    def validate_patch(self):
        fields = self.model_fields_set
        if not fields:
            raise ValueError('Provide at least one field')
        for key in fields:
            if key == 'description':
                continue
            if getattr(self, key) is None:
                raise ValueError(f'{key} cannot be null')
        if ('latitude' in fields) != ('longitude' in fields):
            raise ValueError('Send both coordinates to move the map pin')
        return self


class ManagerName(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    first_name: str
    last_name: str


class ImageInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    url: str
    is_cover: bool
    sort_order: int


class CityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class SpecialtyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class WorkshopOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner: ManagerName
    name: str
    phone: str
    city_id: int
    address: str
    latitude: float
    longitude: float
    description: str | None
    change_deadline_hours: int
    is_active: bool
    specialty_ids: list[int]
    images: list[ImageInfo]
