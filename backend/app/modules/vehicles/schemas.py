from datetime import date, datetime, time
from typing import Annotated

from pydantic import (
    AliasPath,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.modules.bookings.models import AppointmentStatus
from app.modules.vehicles.models import VehicleType
from app.modules.vehicles.validators import (
    IRANIAN_PLATE_LETTERS,
    validate_iranian_plate,
)


PlateLeft = Annotated[str, StringConstraints(pattern=r"^[0-9]{2}$")]
PlateSerial = Annotated[str, StringConstraints(pattern=r"^[0-9]{3}$")]
PlateRegion = Annotated[str, StringConstraints(pattern=r"^[0-9]{2}$")]
PlateLetter = Annotated[str, StringConstraints(min_length=1, max_length=3)]


class VehicleCreate(BaseModel):
    model_id: int = Field(gt=0)
    plate_left: PlateLeft
    plate_letter: PlateLetter
    plate_serial: PlateSerial
    plate_region: PlateRegion

    @field_validator("plate_letter")
    @classmethod
    def validate_plate_letter(cls, value: str) -> str:
        if value not in IRANIAN_PLATE_LETTERS:
            raise ValueError("Invalid Iranian plate letter")
        return value

    @model_validator(mode="after")
    def validate_plate(self):
        validate_iranian_plate(
            self.plate_left,
            self.plate_letter,
            self.plate_serial,
            self.plate_region,
        )
        return self


class VehicleUpdate(BaseModel):
    model_id: int = Field(default=None, gt=0)
    plate_left: PlateLeft = None
    plate_letter: PlateLetter = None
    plate_serial: PlateSerial = None
    plate_region: PlateRegion = None

    @field_validator("plate_letter")
    @classmethod
    def validate_plate_letter(cls, value: str | None) -> str | None:
        if value is not None and value not in IRANIAN_PLATE_LETTERS:
            raise ValueError("Invalid Iranian plate letter")
        return value

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        plate_fields = {
            "plate_left",
            "plate_letter",
            "plate_serial",
            "plate_region",
        }

        supplied_plate_fields = self.model_fields_set & plate_fields

        if supplied_plate_fields == plate_fields:
            validate_iranian_plate(
                self.plate_left,
                self.plate_letter,
                self.plate_serial,
                self.plate_region,
            )

        return self


class VehicleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    model_id: int
    model_name: str = Field(validation_alias=AliasPath("model", "name"))
    brand_name: str = Field(
        validation_alias=AliasPath("model", "brand", "name")
    )
    vehicle_type: VehicleType = Field(
        validation_alias=AliasPath("model", "vehicle_type")
    )
    plate_left: str
    plate_letter: str
    plate_serial: str
    plate_region: str
    plate_number: str
    created_at: datetime
    updated_at: datetime


class VehicleBrandResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class VehicleModelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    brand_id: int
    name: str
    vehicle_type: VehicleType


class VehicleAppointmentHistoryResponse(BaseModel):
    vehicle_id: int
    appointment_id: int
    status: AppointmentStatus
    shop_id: int
    shop_name: str
    slot_date: date
    start_time: time
    end_time: time
    shop_note: str | None
