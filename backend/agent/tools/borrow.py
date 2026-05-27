from typing import Any, Dict

from user_management.agent_access import is_admin, is_teacher_or_admin, resolve_student, resolve_teacher
from user_management.models import BorrowRecord, BorrowRequest

_REQUEST_STATUS_TEXT = {
    'pending': '待处理',
    'approved': '已批准',
    'rejected': '已拒绝',
    'cancelled': '已取消',
    'returned': '已归还',
}

_RECORD_STATUS_TEXT = {
    'borrowed': '已借出',
    'returned': '已归还',
    'overdue': '逾期',
    'lost': '丢失',
}

def _to_iso(dt):
    if not dt:
        return None
    try:
        return dt.isoformat()
    except Exception:
        return str(dt)


def _request_item(req: BorrowRequest) -> Dict[str, Any]:
    return {
        'request_id': req.request_id,
        'status': req.status,
        'status_text': _REQUEST_STATUS_TEXT.get(req.status, req.status),
        'student_id': req.student.student_id,
        'student_name': req.student.name,
        'device_id': req.device_id,
        'device_name': req.device.name,
        'teacher_id': req.teacher.teacher_id if req.teacher else None,
        'teacher_name': req.teacher.name if req.teacher else None,
        'request_date': _to_iso(req.request_date),
        'expected_borrow_date': _to_iso(req.expected_borrow_date),
        'expected_return_date': _to_iso(req.expected_return_date),
    }


def _record_item(record: BorrowRecord) -> Dict[str, Any]:
    return {
        'record_id': record.record_id,
        'status': record.status,
        'status_text': _RECORD_STATUS_TEXT.get(record.status, record.status),
        'student_id': record.student.student_id,
        'student_name': record.student.name,
        'device_id': record.device_id,
        'device_name': record.device.name,
        'borrow_date': _to_iso(record.borrow_date),
        'expected_return_date': _to_iso(record.expected_return_date),
        'return_date': _to_iso(record.return_date),
    }


def get_my_borrow_requests(user, limit: int = 20) -> Dict[str, Any]:
    """
    查询当前用户自己的借用申请（白名单字段输出）。
    """
    student = resolve_student(user)
    if not student:
        return {'items': [], 'count': 0, 'note': '当前用户未绑定学生档案'}

    qs = (
        BorrowRequest.objects.filter(student=student)
        .select_related('student', 'device', 'teacher')
        .order_by('-request_date')[: max(1, min(limit, 100))]
    )
    items = [_request_item(req) for req in qs]
    return {'items': items, 'count': len(items)}


def get_my_borrow_records(user, limit: int = 20) -> Dict[str, Any]:
    """
    查询当前用户自己的借用记录（白名单字段输出）。
    """
    student = resolve_student(user)
    if not student:
        return {'items': [], 'count': 0, 'note': '当前用户未绑定学生档案'}

    qs = (
        BorrowRecord.objects.filter(student=student)
        .select_related('student', 'device')
        .order_by('-borrow_date')[: max(1, min(limit, 100))]
    )
    items = [_record_item(record) for record in qs]
    return {'items': items, 'count': len(items)}


def get_pending_borrow_requests(user, limit: int = 20) -> Dict[str, Any]:
    """
    查询待审批借用申请（教师/管理员）。
    """
    if not is_teacher_or_admin(user):
        raise PermissionError('权限不足：仅教师/管理员可查看待审批借用申请')

    teacher = resolve_teacher(user)
    qs = BorrowRequest.objects.filter(status='pending').select_related('student', 'device', 'teacher')
    if teacher and not is_admin(user):
        qs = qs.filter(teacher=teacher)
    qs = qs.order_by('-request_date')[: max(1, min(limit, 100))]

    items = [_request_item(req) for req in qs]
    return {'items': items, 'count': len(items)}
