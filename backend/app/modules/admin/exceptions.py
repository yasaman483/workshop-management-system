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


class BrandNotFoundError(Exception):
    pass


class BrandNameTakenError(Exception):
    pass


class BrandInUseError(Exception):
    pass


class ModelNotFoundError(Exception):
    pass


class ModelNameTakenError(Exception):
    pass


class ModelInUseError(Exception):
    pass


class CannotDeactivateFixedAdminError(Exception):
    pass


class ReportNotFoundError(Exception):
    pass


class ReportAlreadyResolvedError(Exception):
    pass


class AdminEditForbiddenError(Exception):
    pass
