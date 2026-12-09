"""nox.roles — роли субагентов: ACT-ROLE-01..15 (план) и ROLE-001..030 (паспорт). Автор != проверяющий (ACT-SAFE-05)."""
from .base import Role, RoleSpec, RoleResult, Services, assert_independent, REGISTRY, get  # noqa: F401
from . import act_roles, passport_roles  # noqa: F401  (регистрируют роли)
