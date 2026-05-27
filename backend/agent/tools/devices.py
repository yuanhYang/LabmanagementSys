from typing import Any, Dict, List

from user_management.models import Device

def _to_iso(dt):
    if not dt:
        return None
    try:
        return dt.isoformat()
    except Exception:
        return str(dt)


def list_accessible_devices(user, limit: int = 20, status: str = '') -> Dict[str, Any]:
    """
    与现有 DeviceViewSet 读权限保持一致：
    已认证且状态正常的用户可读取设备列表。
    """
    qs = Device.objects.select_related('lab').all()

    if status:
        qs = qs.filter(status=status)

    qs = qs.order_by('device_id')[: max(1, min(limit, 100))]
    items: List[Dict[str, Any]] = [
        {
            'device_id': device.device_id,
            'name': device.name,
            'model': device.model,
            'status': device.status,
            'lab_id': device.lab_id,
            'lab_name': device.lab.name if device.lab else None,
            'updated_at': _to_iso(device.updated_at),
        }
        for device in qs
    ]
    return {'items': items, 'count': len(items)}
