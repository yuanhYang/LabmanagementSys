import os
import sys
from datetime import datetime, timedelta, timezone as dt_timezone

import requests


def _base_url() -> str:
    raw = os.environ.get('BASE_URL', 'http://127.0.0.1:8000/api')
    return raw.rstrip('/')


def _server_root_from_api_base(api_base: str) -> str:
    # If BASE_URL ends with /api, health endpoint is on /health/ (not /api/health/)
    if api_base.endswith('/api'):
        return api_base[:-4]
    return api_base


def _login(base: str, username: str, password: str) -> str:
    r = requests.post(
        f"{base}/users/login/",
        json={'username': username, 'password': password},
        timeout=15,
    )
    r.raise_for_status()
    data = r.json()
    token = data.get('token')
    if not token:
        raise RuntimeError(f"login failed: {data}")
    return token


def _auth_headers(token: str) -> dict:
    return {'Authorization': f'Token {token}'}


def _get_me(base: str, token: str) -> dict:
    r = requests.get(f"{base}/users/me/", headers=_auth_headers(token), timeout=15)
    r.raise_for_status()
    return r.json()


def main() -> int:
    base = _base_url()
    server_root = _server_root_from_api_base(base)

    admin_username = os.environ.get('ADMIN_USERNAME', 'admin')
    admin_password = os.environ.get('ADMIN_PASSWORD', 'admin123')
    teacher_username = os.environ.get('TEACHER_USERNAME', 't001')
    teacher_password = os.environ.get('TEACHER_PASSWORD', '123456')
    student_username = os.environ.get('STUDENT_USERNAME', '20240001')
    student_password = os.environ.get('STUDENT_PASSWORD', '123456')

    print(f"BASE_URL={base}")

    admin_token = _login(base, admin_username, admin_password)
    teacher_token = _login(base, teacher_username, teacher_password)
    student_token = _login(base, student_username, student_password)

    teacher_me = _get_me(base, teacher_token)
    teacher_user_id = str(teacher_me.get('user_id') or '')
    teacher_username_me = str(teacher_me.get('username') or '')

    r = requests.get(f"{base}/devices/", headers=_auth_headers(student_token), timeout=15)
    r.raise_for_status()
    devices = r.json()
    results = devices.get('results', devices)
    if not results:
        raise RuntimeError('no devices found; run seed_data first')
    device_id = results[0].get('device_id') or results[0].get('id')
    if not device_id:
        raise RuntimeError(f"cannot find device_id in response: {results[0]}")
    print(f"device_id={device_id}")

    # teachers endpoint may be admin-only; use admin token
    r = requests.get(f"{base}/teachers/", headers=_auth_headers(admin_token), timeout=15)
    r.raise_for_status()
    teachers = r.json()
    t_results = teachers.get('results', teachers)
    if not t_results:
        raise RuntimeError('no teachers found; run seed_data first')

    # Try to pick the teacher record that matches the logged-in teacher user
    teacher_pk = None
    for t in t_results:
        if str(t.get('teacher_id') or '') == teacher_user_id:
            teacher_pk = t.get('id')
            break
        if str(t.get('user_id') or '') == teacher_user_id:
            teacher_pk = t.get('id')
            break
        if teacher_username_me and str(t.get('username') or '') == teacher_username_me:
            teacher_pk = t.get('id')
            break

    if not teacher_pk:
        teacher_pk = t_results[0].get('id')
    if not teacher_pk:
        raise RuntimeError(f"cannot find teacher id in response: {t_results[0]}")
    print(f"teacher_pk={teacher_pk}")

    now = datetime.now(dt_timezone.utc)
    expected_borrow_date = (now + timedelta(minutes=10)).strftime('%Y-%m-%d %H:%M:%S')
    expected_return_date = (now + timedelta(days=1)).strftime('%Y-%m-%d %H:%M:%S')

    payload = {
        'device': device_id,
        'teacher': teacher_pk,
        'expected_borrow_date': expected_borrow_date,
        'expected_return_date': expected_return_date,
        'purpose': '自动化测试借用申请',
        'send_email_notification': False,
    }

    r = requests.post(
        f"{base}/borrow-requests/",
        json=payload,
        headers=_auth_headers(student_token),
        timeout=15,
    )
    r.raise_for_status()
    created = r.json()
    request_id = created.get('request_id') or created.get('requestId')
    if not request_id:
        raise RuntimeError(f"cannot find request_id in response: {created}")
    print(f"borrow_request.request_id={request_id}")

    r = requests.post(
        f"{base}/borrow-requests/{request_id}/approve/",
        json={'response': '同意', 'send_email_notification': False},
        headers=_auth_headers(teacher_token),
        timeout=15,
    )
    r.raise_for_status()
    print('borrow_request approved')

    r = requests.get(f"{base}/borrow-records/?device={device_id}", headers=_auth_headers(teacher_token), timeout=15)
    r.raise_for_status()
    records = r.json()
    rec_results = records.get('results', records)
    borrowed = None
    for it in rec_results:
        if it.get('status') == 'borrowed':
            borrowed = it
            break
    if not borrowed and rec_results:
        borrowed = rec_results[0]

    if borrowed:
        record_id = borrowed.get('record_id') or borrowed.get('id')
        if record_id:
            r = requests.post(
                f"{base}/borrow-records/{record_id}/return_device/",
                json={'notes': '自动化测试归还'},
                headers=_auth_headers(teacher_token),
                timeout=15,
            )
            r.raise_for_status()
            print('borrow_record returned')

    r = requests.get(f"{base}/notifications/", headers=_auth_headers(student_token), timeout=15)
    r.raise_for_status()
    print('notifications list ok')

    r = requests.get(f"{base}/messages/unread_count/", headers=_auth_headers(student_token), timeout=15)
    r.raise_for_status()
    print('messages unread_count ok')

    r = requests.get(f"{server_root}/health/", timeout=15)
    r.raise_for_status()
    print('health ok')

    print('SMOKE TEST OK')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
