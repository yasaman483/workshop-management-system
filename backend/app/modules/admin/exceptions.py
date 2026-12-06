class UserNotFoundError(Exception):
    pass


class CannotDeactivateSelfError(Exception):
    pass

class WorkshopNotFoundError(Exception):
    pass

class SpecialtyNotFoundError(Exception):
    pass


class SpecialtyNameTakenError(Exception):
    pass


class SpecialtyInUseError(Exception):
    pass