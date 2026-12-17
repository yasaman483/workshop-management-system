from decimal import Decimal
from typing import Annotated, Literal
from datetime import date, datetime, time, timedelta

from pydantic import computed_field, AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, model_validator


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
    """Payload for registering a new workshop."""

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
    """Payload for partially updating an existing workshop."""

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
    """Public display name of a workshop's manager."""

    model_config = ConfigDict(from_attributes=True)
    first_name: str
    last_name: str


class ImageInfo(BaseModel):
    """Metadata and content URL for a workshop image."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    url: str
    is_cover: bool
    sort_order: int


class CityOut(BaseModel):
    """Reference city entry returned to clients."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class SpecialtyOut(BaseModel):
    """Active specialty entry returned to clients."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class WorkshopOut(BaseModel):
    """Full public and manager representation of a workshop."""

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


class SlotTemplateInput(BaseModel):
    """Validate one recurring four-hour appointment slot."""

    model_config = ConfigDict(extra='forbid')

    start_time: time
    end_time: time
    capacity: int = Field(gt=0, le=32767)

    @model_validator(mode='after')
    
    def validate_duration(self):
        """Only the closing slot can be shorter, checked by WorkingDayInput."""
        start = datetime.combine(date.min, self.start_time)
        end = datetime.combine(date.min, self.end_time)
        if not start < end <= start + timedelta(hours=4):
            raise ValueError('Each slot must be positive and at most four hours')
        return self


class WorkingDayInput(BaseModel):
    """Validate one workshop weekday and its appointment slots."""

    model_config = ConfigDict(extra='forbid')

    weekday: int = Field(ge=0, le=6)
    open_time: time
    close_time: time
    slots: list[SlotTemplateInput] = Field(default_factory=list)

    @model_validator(mode='after')
    def validate_working_day(self):
        """Ensure working hours are valid and slots fit without overlapping."""
        if self.close_time <= self.open_time:
            raise ValueError('Closing time must be after opening time')

        ordered_slots = sorted(self.slots, key=lambda slot: slot.start_time)

        for slot in ordered_slots:
            duration = datetime.combine(date.min, slot.end_time) - datetime.combine(date.min, slot.start_time)
            if duration < timedelta(hours=4) and slot.end_time != self.close_time:
                raise ValueError('Only the closing slot may be shorter than four hours')
            if slot.start_time < self.open_time or slot.end_time > self.close_time:
                raise ValueError('Each slot must be within working hours')

        for previous, current in zip(ordered_slots, ordered_slots[1:]):
            if current.start_time < previous.end_time:
                raise ValueError('Slots must not overlap')

        return self


class WeeklyScheduleUpdate(BaseModel):
    """Validate a full weekly schedule submitted by a workshop manager."""

    model_config = ConfigDict(extra='forbid')

    days: list[WorkingDayInput] = Field(max_length=7)

    @model_validator(mode='after')
    def validate_unique_weekdays(self):
        """Reject schedules that include the same weekday more than once."""
        weekdays = [day.weekday for day in self.days]
        if len(weekdays) != len(set(weekdays)):
            raise ValueError('A weekday can appear only once')
        return self


class SlotTemplateOut(BaseModel):
    """Represent a saved recurring appointment slot in an API response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    start_time: time
    end_time: time
    capacity: int
    is_active: bool


class WorkingDayOut(BaseModel):
    """Represent a saved working day and its recurring appointment slots."""

    model_config = ConfigDict(from_attributes=True)

    weekday: int
    open_time: time
    close_time: time
    slots: list[SlotTemplateOut] = Field(validation_alias='slot_templates')


    @computed_field
    @property
    def closing_remainder(self) -> dict[str, time] | None:
        """Show unassigned time without opening capacity the manager did not request."""
        start = max((s.end_time for s in self.slots if s.is_active), default=self.open_time)
        gap = datetime.combine(date.min, self.close_time) - datetime.combine(date.min, start)
        if timedelta(0) < gap < timedelta(hours=4):
            return {"start_time": start, "end_time": self.close_time}
        return None


class WeeklyScheduleOut(BaseModel):
    """Represent the workshop's complete weekly schedule in an API response."""

    model_config = ConfigDict(from_attributes=True)

    days: list[WorkingDayOut]

class WorkshopHolidayCreate(BaseModel):
    """Validate a workshop holiday submitted by its manager."""

    model_config = ConfigDict(extra='forbid')

    holiday_date: date
    reason: str | None = Field(default=None, max_length=200)


class WorkshopHolidayOut(BaseModel):
    """Represent a saved workshop holiday in an API response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    holiday_date: date
    reason: str | None


class TimeSlotGenerationRequest(BaseModel):
    """Validate the inclusive date range for generating calendar slots."""

    model_config = ConfigDict(extra='forbid')

    from_date: date
    to_date: date

    @model_validator(mode='after')
    def validate_date_range(self):
        """Reject a date range that ends before it starts."""
        if self.to_date < self.from_date:
            raise ValueError('to_date must be on or after from_date')
        return self


class TimeSlotGenerationResult(BaseModel):
    """Report the number of calendar slots created for a date range."""

    from_date: date
    to_date: date
    created_count: int

class PublicSlotAvailability(BaseModel):
    """Represent a public appointment slot without exposing booking counts."""

    slot_id: int
    slot_date: date
    start_time: time
    end_time: time
    availability: Literal['OPEN', 'FULL']


AppointmentState = Literal['BOOKED', 'ATTENDED', 'CANCELLED', 'NO_SHOW']


class AppointmentCustomerOut(BaseModel):
    """Customer contact details a workshop manager needs to serve an appointment."""

    first_name: str
    last_name: str
    phone: str


class AppointmentVehicleOut(BaseModel):
    """Vehicle that was brought to the workshop."""

    brand: str
    model: str
    plate_number: str


class ManagerAppointmentOut(BaseModel):
    """An appointment booked at one of the manager's workshops."""

    id: int
    status: AppointmentState
    slot_id: int
    slot_date: date
    start_time: time
    end_time: time
    customer: AppointmentCustomerOut
    vehicle: AppointmentVehicleOut
    customer_note: str | None
    shop_note: str | None
    created_at: datetime
    cancelled_at: datetime | None
    cancel_reason: str | None


class SuggestedSlot(BaseModel):
    """A bookable slot offered in a workshop suggestion."""

    slot_id: int
    slot_date: date
    start_time: time
    end_time: time
    remaining_capacity: int


class Origin(BaseModel):
    """The coordinates used to measure distances."""

    latitude: float
    longitude: float


class WorkshopSuggestion(BaseModel):
    """An eligible workshop with its distance and bookable slots."""

    workshop: WorkshopOut
    distance_km: float | None
    available_slot_count: int
    available_slots: list[SuggestedSlot]


class WorkshopSuggestionResponse(BaseModel):
    """Read-only list of suggested workshops."""

    origin: Origin | None
    from_date: date
    to_date: date
    sorted_by: Literal['distance', 'earliest_availability']
    results: list[WorkshopSuggestion]
