from app.modules.auth.dependencies import require_role
from app.modules.auth.models import UserRole

require_admin = require_role(UserRole.ADMIN)