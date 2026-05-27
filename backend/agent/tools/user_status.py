from typing import Any, Dict

from user_management.serializers import UserSerializer


_WHITELIST_FIELDS = {
    'id',
    'user_id',
    'username',
    'name',
    'email',
    'domain_id',
    'is_active',
    'is_staff',
    'is_superuser',
    'status',
    'roles',
    'permissions',
}


def _mask_email(email: str) -> str:
    if not email or '@' not in email:
        return ''
    local, domain = email.split('@', 1)
    if len(local) <= 1:
        masked_local = '*'
    elif len(local) == 2:
        masked_local = local[0] + '*'
    else:
        masked_local = local[0] + ('*' * (len(local) - 2)) + local[-1]
    return f'{masked_local}@{domain}'


def get_user_status(user) -> Dict[str, Any]:
    """
    复用现有 UserSerializer 输出，然后执行
    白名单字段投影与脱敏处理。
    """
    serialized = UserSerializer(user).data
    data = {key: serialized.get(key) for key in _WHITELIST_FIELDS if key in serialized}
    data['email'] = _mask_email(data.get('email') or '')
    return data
