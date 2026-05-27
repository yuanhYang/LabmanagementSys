import type { AxiosRequestConfig, AxiosResponse } from 'axios'

type MockHandlerResult = AxiosResponse | null

type UserType = 'admin' | 'teacher' | 'student'

type UserStatus = 'normal' | 'frozen' | 'banned'

type Role = {
    role_id: number
    name: string
    description: string
}

type Permission = {
    perm_id: number
    resource: string
    action: string
    description: string
}

type User = {
    id: number
    user_id: string
    username: string
    name: string
    email: string
    domain_id: number
    is_active: boolean
    is_staff: boolean
    is_superuser: boolean
    status: UserStatus
    user_type: UserType
    roles: Role[]
    permissions: Permission[]
    created_at: string
    updated_at: string
}

type Device = {
    device_id: number
    name: string
    model: string
    purchase_date: string
    status: 'available' | 'borrowed' | 'maintenance' | 'damaged' | 'retired'
    status_display: string
    lab: number
    lab_name: string
    lab_location: string
    description: string
    borrow_count: number
    maintenance_count: number
    created_at: string
    updated_at: string
    current_borrower_info?: {
        student_name: string
        student_id: string
        student_class: string
        borrow_date: string
        expected_return_date: string
    }
}

type Lab = {
    lab_id: number
    name: string
    location: string
    principal: string
    description: string
    college: number
    college_name: string
    device_count: number
    available_devices: number
    borrowed_devices: number
    maintenance_devices: number
    created_at: string
    updated_at: string
}

type Student = {
    id: number
    student_id: string
    name: string
    gender: 'M' | 'F'
    gender_display: string
    birth_date: string
    class_no: string
    telephone: string
    in_date: string
    address: string
    college: number | null
    college_name: string
    status: UserStatus
    borrow_count: number
    total_borrows: number
    current_borrows: any[]
    overdue_count: number
    user_id: string
    username: string
    email: string | null
    is_active: boolean
    last_login: string | null
    user_status: UserStatus
    created_at: string
    updated_at: string
}

type Teacher = {
    id: number
    teacher_id: string
    user_id: string
    username: string
    name: string
    email: string
    is_active: boolean
    last_login: string | null
    created_at: string
    updated_at: string
    roles: Role[]
    college?: number
    college_name?: string
    lab?: number | null
    lab_name?: string
    approved_borrows?: number
    pending_borrows?: number
    active_days?: number
    processing_efficiency?: number
}

type College = {
    id: number
    college_id: string
    name: string
    description?: string
    dean?: string
    contact_phone?: string
    contact_email?: string
    address?: string
    created_at: string
    updated_at: string
}

type Message = {
    message_id: number
    sender: number
    sender_name: string
    recipient?: number
    recipient_name: string
    subject: string
    content: string
    message_type: 'borrow_request' | 'system_notice' | 'personal' | 'reminder' | 'announcement' | 'maintenance'
    message_type_display: string
    scope: 'all' | 'students' | 'teachers' | 'admins' | 'individual'
    scope_display: string
    status: 'unread' | 'read' | 'archived' | 'draft' | 'published'
    status_display: string
    borrow_request?: number
    published_at?: string
    expires_at?: string
    email_sent: boolean
    email_sent_at?: string
    is_read: boolean
    created_at: string
    updated_at: string
}

type BorrowRequest = {
    request_id: number
    student: number
    student_name: string
    student_id: string
    student_class?: string
    device: number
    device_name: string
    device_model: string
    request_date: string
    expected_borrow_date: string
    expected_return_date: string
    purpose: string
    status: 'pending' | 'approved' | 'rejected' | 'cancelled'
    status_display: string
    created_at: string
    updated_at: string
    borrow_time_tag?: string
    teacher?: number
    teacher_name?: string
}

type Notification = {
    notification_id: number
    sender: number
    sender_name: string
    title: string
    content: string
    notification_type: 'system' | 'reminder' | 'announcement' | 'maintenance'
    notification_type_display: string
    scope: 'all' | 'students' | 'teachers' | 'admins'
    scope_display: string
    status: 'draft' | 'published' | 'archived'
    status_display: string
    published_at?: string
    expires_at?: string
    email_sent: boolean
    email_sent_at?: string
    is_read: boolean
    created_at: string
    updated_at: string
}

type BorrowRecord = {
    record_id: number
    device: number
    student: number
    registered_by: number
    device_name: string
    device_model: string
    device_status: string
    student_name: string
    student_id: string
    student_class: string
    registered_by_name: string
    registered_by_id: string
    borrow_date: string
    expected_return_date: string
    return_date: string | null
    status: 'borrowed' | 'returned' | 'overdue' | 'lost'
    status_display: string
    notes: string
    is_overdue: boolean
    days_borrowed: number
    created_at: string
    updated_at: string
}

const nowIso = () => new Date().toISOString()

const asBool = (v: unknown): boolean => v === true || v === 'true' || v === 1 || v === '1'

const ok = (config: AxiosRequestConfig, data: any, status: number = 200): AxiosResponse => {
    return {
        data,
        status,
        statusText: status === 200 ? 'OK' : 'ERROR',
        headers: {},
        config,
    } as AxiosResponse
}

const parseUrlPath = (url?: string): string => {
    if (!url) return '/'
    const qIndex = url.indexOf('?')
    const raw = (qIndex >= 0 ? url.slice(0, qIndex) : url).trim()
    try {
        const parsed = new URL(raw)
        return parsed.pathname.startsWith('/api/') ? parsed.pathname.slice(4) : parsed.pathname
    } catch {
        return raw.startsWith('/api/') ? raw.slice(4) : raw
    }
}

const getParam = (config: AxiosRequestConfig, key: string): string | undefined => {
    const params = (config.params ?? {}) as Record<string, any>
    const v = params[key]
    if (v === undefined || v === null) return undefined
    return String(v)
}

const paginate = <T>(items: T[], page: number, pageSize: number) => {
    const start = (page - 1) * pageSize
    const end = start + pageSize
    return {
        count: items.length,
        next: end < items.length ? 'mock://next' : null,
        previous: start > 0 ? 'mock://prev' : null,
        results: items.slice(start, end),
    }
}

const roles: Record<UserType, Role[]> = {
    admin: [{ role_id: 1, name: '管理员', description: '系统管理员' }],
    teacher: [{ role_id: 2, name: '教师', description: '教师用户' }],
    student: [{ role_id: 3, name: '学生', description: '学生用户' }],
}

const permissions: Permission[] = [
    { perm_id: 1, resource: 'devices', action: 'read', description: '查看设备' },
    { perm_id: 2, resource: 'students', action: 'read', description: '查看学生' },
]

const usersByUsername: Record<string, { password: string; user: User }> = {
    admin: {
        password: 'admin123',
        user: {
            id: 1,
            user_id: 'U0001',
            username: 'admin',
            name: '管理员',
            email: 'admin@example.com',
            domain_id: 1,
            is_active: true,
            is_staff: true,
            is_superuser: true,
            status: 'normal',
            user_type: 'admin',
            roles: roles.admin,
            permissions,
            created_at: nowIso(),
            updated_at: nowIso(),
        },
    },
    t001: {
        password: '123456',
        user: {
            id: 2,
            user_id: 'U0002',
            username: 't001',
            name: '张老师',
            email: 't001@example.com',
            domain_id: 1,
            is_active: true,
            is_staff: true,
            is_superuser: false,
            status: 'normal',
            user_type: 'teacher',
            roles: roles.teacher,
            permissions,
            created_at: nowIso(),
            updated_at: nowIso(),
        },
    },
    '20240001': {
        password: '123456',
        user: {
            id: 3,
            user_id: 'U0003',
            username: '20240001',
            name: '李同学',
            email: 'student@example.com',
            domain_id: 1,
            is_active: true,
            is_staff: false,
            is_superuser: false,
            status: 'normal',
            user_type: 'student',
            roles: roles.student,
            permissions,
            created_at: nowIso(),
            updated_at: nowIso(),
        },
    },
}

const labs: Lab[] = [
    {
        lab_id: 1,
        name: '计算机基础实验室',
        location: 'A栋 301',
        principal: '张老师',
        description: '基础课程实验',
        college: 1,
        college_name: '计算机学院',
        device_count: 12,
        available_devices: 9,
        borrowed_devices: 2,
        maintenance_devices: 1,
        created_at: nowIso(),
        updated_at: nowIso(),
    },
    {
        lab_id: 2,
        name: '嵌入式实验室',
        location: 'B栋 210',
        principal: '王老师',
        description: '嵌入式与物联网',
        college: 1,
        college_name: '计算机学院',
        device_count: 8,
        available_devices: 6,
        borrowed_devices: 1,
        maintenance_devices: 1,
        created_at: nowIso(),
        updated_at: nowIso(),
    },
]

const devices: Device[] = Array.from({ length: 18 }).map((_, i) => {
    const id = i + 1
    const lab = labs[i % labs.length]!
    const statusList: Device['status'][] = ['available', 'borrowed', 'maintenance', 'damaged', 'retired']
    const status = statusList[i % statusList.length] as Device['status']
    const statusDisplayMap: Record<Device['status'], string> = {
        available: '可用',
        borrowed: '已借出',
        maintenance: '维护中',
        damaged: '损坏',
        retired: '已报废',
    }
    const base: Device = {
        device_id: id,
        name: `设备 ${id}`,
        model: `MODEL-${1000 + id}`,
        purchase_date: '2024-01-01',
        status,
        status_display: statusDisplayMap[status],
        lab: lab.lab_id,
        lab_name: lab.name,
        lab_location: lab.location,
        description: '示例设备，用于前端展示',
        borrow_count: Math.floor(Math.random() * 20),
        maintenance_count: Math.floor(Math.random() * 5),
        created_at: nowIso(),
        updated_at: nowIso(),
    }
    if (status === 'borrowed') {
        base.current_borrower_info = {
            student_name: '李同学',
            student_id: '20240001',
            student_class: '计算机2024-1',
            borrow_date: '2025-01-01',
            expected_return_date: '2025-01-10',
        }
    }
    return base
})

const students: Student[] = Array.from({ length: 12 }).map((_, i) => {
    const id = i + 1
    return {
        id,
        student_id: `2024${String(1 + i).padStart(4, '0')}`,
        name: `学生${id}`,
        gender: i % 2 === 0 ? 'M' : 'F',
        gender_display: i % 2 === 0 ? '男' : '女',
        birth_date: '2005-01-01',
        class_no: '计算机2024-1',
        telephone: '13800000000',
        in_date: '2024-09-01',
        address: '示例地址',
        college: 1,
        college_name: '计算机学院',
        status: 'normal',
        borrow_count: Math.floor(Math.random() * 8),
        total_borrows: Math.floor(Math.random() * 20),
        current_borrows: [],
        overdue_count: Math.floor(Math.random() * 3),
        user_id: `U_S_${id}`,
        username: `2024${String(1 + i).padStart(4, '0')}`,
        email: `s${id}@example.com`,
        is_active: true,
        last_login: null,
        user_status: 'normal',
        created_at: nowIso(),
        updated_at: nowIso(),
    }
})

const teachers: Teacher[] = [
    {
        id: 1,
        teacher_id: 'T001',
        user_id: 'U_T_1',
        username: 't001',
        name: '张老师',
        email: 't001@example.com',
        is_active: true,
        last_login: nowIso(),
        created_at: nowIso(),
        updated_at: nowIso(),
        roles: roles.teacher,
        college: 1,
        college_name: '计算机学院',
        lab: 1,
        lab_name: labs[0]?.name ?? '',
        approved_borrows: 12,
        pending_borrows: 2,
        active_days: 6,
        processing_efficiency: 4,
    },
]

const colleges: College[] = [
    {
        id: 1,
        college_id: 'C001',
        name: '计算机学院',
        description: '示例学院',
        dean: '王院长',
        contact_phone: '020-000000',
        contact_email: 'college@example.com',
        address: '示例地址',
        created_at: nowIso(),
        updated_at: nowIso(),
    },
]

const messages: Message[] = [
    {
        message_id: 1,
        sender: 1,
        sender_name: '系统',
        recipient: 3,
        recipient_name: '李同学',
        subject: '欢迎使用系统',
        content: '这是前端 Mock 数据。',
        message_type: 'system_notice',
        message_type_display: '系统通知',
        scope: 'individual',
        scope_display: '个人',
        status: 'unread',
        status_display: '未读',
        email_sent: false,
        is_read: false,
        created_at: nowIso(),
        updated_at: nowIso(),
    },
]

const borrowRequests: BorrowRequest[] = [
    {
        request_id: 1,
        student: 3,
        student_name: '李同学',
        student_id: '20240001',
        student_class: '计算机2024-1',
        device: 2,
        device_name: '设备 2',
        device_model: 'MODEL-1002',
        request_date: nowIso(),
        expected_borrow_date: '2025-01-05',
        expected_return_date: '2025-01-12',
        purpose: '课程实验',
        status: 'pending',
        status_display: '待审批',
        created_at: nowIso(),
        updated_at: nowIso(),
        borrow_time_tag: '本周',
        teacher: 1,
        teacher_name: '张老师',
    },
]

const notifications: Notification[] = [
    {
        notification_id: 1,
        sender: 1,
        sender_name: '系统',
        title: '系统维护通知',
        content: '今晚 22:00-23:00 进行例行维护（Mock 数据）',
        notification_type: 'maintenance',
        notification_type_display: '维护通知',
        scope: 'all',
        scope_display: '全站通知',
        status: 'published',
        status_display: '已发布',
        published_at: nowIso(),
        expires_at: undefined,
        email_sent: false,
        is_read: false,
        created_at: nowIso(),
        updated_at: nowIso(),
    },
]

const borrowRecords: BorrowRecord[] = [
    {
        record_id: 1,
        device: 2,
        student: 3,
        registered_by: 2,
        device_name: '设备 2',
        device_model: 'MODEL-1002',
        device_status: 'borrowed',
        student_name: '李同学',
        student_id: '20240001',
        student_class: '计算机2024-1',
        registered_by_name: '张老师',
        registered_by_id: 'T001',
        borrow_date: '2025-01-01',
        expected_return_date: '2025-01-10',
        return_date: null,
        status: 'borrowed',
        status_display: '已借出',
        notes: '课程实验',
        is_overdue: false,
        days_borrowed: 5,
        created_at: nowIso(),
        updated_at: nowIso(),
    },
]

const requireAuth = (config: AxiosRequestConfig): { ok: boolean; user?: User } => {
    const headers = (config.headers ?? {}) as any
    const auth = headers.Authorization || headers.authorization
    if (!auth || typeof auth !== 'string') return { ok: false }
    const m = auth.match(/^Token\s+(.+)$/)
    if (!m) return { ok: false }
    const token = m[1]!
    if (!token.startsWith('mock-token-')) return { ok: false }
    const username = token.slice('mock-token-'.length)
    const record = usersByUsername[username]
    if (!record) return { ok: false }
    return { ok: true, user: record.user }
}

const handleAuth = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'post' && path === '/users/login/') {
        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})
        const username = String(body.username ?? '')
        const password = String(body.password ?? '')
        const record = usersByUsername[username]
        if (!record || record.password !== password) {
            return ok(config, { error: 'invalid_credentials' }, 400)
        }
        return ok(config, { token: `mock-token-${username}`, user: record.user })
    }

    if (method === 'post' && path === '/users/logout/') {
        return ok(config, {})
    }

    if (method === 'get' && path === '/users/me/') {
        const auth = requireAuth(config)
        if (!auth.ok || !auth.user) return ok(config, { detail: 'Unauthorized' }, 401)
        return ok(config, auth.user)
    }

    if (method === 'get' && path === '/users/') {
        const auth = requireAuth(config)
        if (!auth.ok || !auth.user) return ok(config, { detail: 'Unauthorized' }, 401)

        const search = (getParam(config, 'search') ?? '').toLowerCase()

        const list = Object.values(usersByUsername)
            .map(r => r.user)
            .filter(u => {
                if (!search) return true
                return (
                    u.username.toLowerCase().includes(search) ||
                    u.name.toLowerCase().includes(search) ||
                    u.user_id.toLowerCase().includes(search)
                )
            })

        return ok(config, { results: list, count: list.length })
    }

    if (method === 'post' && path === '/students/me_borrows/') {
        const auth = requireAuth(config)
        if (!auth.ok || !auth.user) return ok(config, { detail: 'Unauthorized' }, 401)
        return ok(config, borrowRecords)
    }

    return null
}

const handleBorrowRecords = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'get' && path === '/borrow-records/') {
        const auth = requireAuth(config)
        if (!auth.ok || !auth.user) return ok(config, { detail: 'Unauthorized' }, 401)

        const search = (getParam(config, 'search') ?? '').toLowerCase()
        const status = getParam(config, 'status')
        const device = getParam(config, 'device')

        let list = borrowRecords.slice()
        if (search) {
            list = list.filter(r =>
                r.student_name.toLowerCase().includes(search) ||
                r.student_id.toLowerCase().includes(search) ||
                r.device_name.toLowerCase().includes(search)
            )
        }
        if (status) list = list.filter(r => r.status === status)
        if (device) {
            const deviceId = Number(device)
            if (!Number.isNaN(deviceId)) list = list.filter(r => r.device === deviceId)
        }

        const page = Number(getParam(config, 'page') ?? '1')
        const pageSize = Number(getParam(config, 'page_size') ?? '20')
        return ok(config, paginate(list, page, pageSize))
    }

    if (method === 'get' && path === '/borrow-records/overdue/') {
        const auth = requireAuth(config)
        if (!auth.ok || !auth.user) return ok(config, { detail: 'Unauthorized' }, 401)
        return ok(config, borrowRecords.filter(r => r.is_overdue || r.status === 'overdue'))
    }

    return null
}

const handleNotifications = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'get' && path === '/notifications/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        return ok(config, { results: notifications, count: notifications.length })
    }

    if (method === 'get' && path === '/notifications/unread_count/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const unread = notifications.filter(n => !n.is_read).length
        return ok(config, { unread_count: unread })
    }

    const markReadMatch = path.match(/^\/notifications\/(\d+)\/mark_read\/$/)
    if (method === 'post' && markReadMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(markReadMatch[1])
        const found = notifications.find(n => n.notification_id === id)
        if (found) found.is_read = true
        return ok(config, { message: '已读' })
    }

    if (method === 'post' && path === '/notifications/mark_all_read/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        for (const n of notifications) n.is_read = true
        return ok(config, { message: '全部已读' })
    }

    if (method === 'post' && path === '/notifications/') {
        const auth = requireAuth(config)
        if (!auth.ok || !auth.user) return ok(config, { detail: 'Unauthorized' }, 401)

        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})

        const id = (notifications.reduce((m, x) => Math.max(m, x.notification_id), 0) || 0) + 1
        const item: Notification = {
            notification_id: id,
            sender: auth.user.id,
            sender_name: auth.user.name,
            title: String(body.title ?? ''),
            content: String(body.content ?? ''),
            notification_type: (body.notification_type ?? 'system') as Notification['notification_type'],
            notification_type_display: '通知',
            scope: (body.scope ?? 'all') as Notification['scope'],
            scope_display: '范围',
            status: 'draft',
            status_display: '草稿',
            published_at: undefined,
            expires_at: body.expires_at ? String(body.expires_at) : undefined,
            email_sent: false,
            is_read: false,
            created_at: nowIso(),
            updated_at: nowIso(),
        }
        notifications.unshift(item)
        return ok(config, item)
    }

    const notifMatch = path.match(/^\/notifications\/(\d+)\/$/)
    if (method === 'get' && notifMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(notifMatch[1])
        const found = notifications.find(n => n.notification_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        return ok(config, found)
    }

    if (method === 'put' && notifMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(notifMatch[1])
        const found = notifications.find(n => n.notification_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})
        if (body.title !== undefined) found.title = String(body.title)
        if (body.content !== undefined) found.content = String(body.content)
        if (body.notification_type !== undefined) {
            found.notification_type = body.notification_type
            found.notification_type_display = '通知'
        }
        if (body.scope !== undefined) {
            found.scope = body.scope
            found.scope_display = '范围'
        }
        if (body.status !== undefined) {
            found.status = body.status
            found.status_display = String(body.status)
        }
        if (body.expires_at !== undefined) found.expires_at = body.expires_at ? String(body.expires_at) : undefined
        found.updated_at = nowIso()
        return ok(config, found)
    }

    if (method === 'delete' && notifMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(notifMatch[1])
        const idx = notifications.findIndex(n => n.notification_id === id)
        if (idx >= 0) notifications.splice(idx, 1)
        return ok(config, {})
    }

    const notifPublishMatch = path.match(/^\/notifications\/(\d+)\/publish\/$/)
    if (method === 'post' && notifPublishMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(notifPublishMatch[1])
        const found = notifications.find(n => n.notification_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        found.status = 'published'
        found.status_display = '已发布'
        found.published_at = nowIso()
        found.updated_at = nowIso()
        return ok(config, found)
    }

    const notifArchiveMatch = path.match(/^\/notifications\/(\d+)\/archive\/$/)
    if (method === 'post' && notifArchiveMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(notifArchiveMatch[1])
        const found = notifications.find(n => n.notification_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        found.status = 'archived'
        found.status_display = '已归档'
        found.updated_at = nowIso()
        return ok(config, found)
    }

    return null
}

const handleDevices = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'get' && path === '/devices/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)

        const search = (getParam(config, 'search') ?? '').toLowerCase()
        const status = getParam(config, 'status')
        const lab = getParam(config, 'lab')

        let list = devices.slice()
        if (search) {
            list = list.filter(d => d.name.toLowerCase().includes(search) || d.model.toLowerCase().includes(search))
        }
        if (status) {
            list = list.filter(d => d.status === status)
        }
        if (lab) {
            const labId = Number(lab)
            if (!Number.isNaN(labId)) list = list.filter(d => d.lab === labId)
        }

        const page = Number(getParam(config, 'page') ?? '1')
        const pageSize = Number(getParam(config, 'page_size') ?? '10')

        return ok(config, paginate(list, page, pageSize))
    }

    const deviceDetailMatch = path.match(/^\/devices\/(\d+)\/$/)
    if (method === 'get' && deviceDetailMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)

        const id = Number(deviceDetailMatch[1])
        const found = devices.find(d => d.device_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        return ok(config, found)
    }

    const deviceDetailInfoMatch = path.match(/^\/devices\/(\d+)\/detail_info\/$/)
    if (method === 'get' && deviceDetailInfoMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(deviceDetailInfoMatch[1])
        const found = devices.find(d => d.device_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        return ok(config, {
            device: found,
            current_borrow: null,
            borrow_history: [],
            maintenance_history: [],
            statistics: {
                total_borrows: found.borrow_count,
                current_borrows: found.status === 'borrowed' ? 1 : 0,
                returned_borrows: Math.max(0, found.borrow_count - 1),
                overdue_borrows: 0,
                maintenance_count: found.maintenance_count,
            },
        })
    }

    return null
}

const handleLabs = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'get' && path === '/labs/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)

        const search = (getParam(config, 'search') ?? '').toLowerCase()
        let list = labs.slice()
        if (search) {
            list = list.filter(l => l.name.toLowerCase().includes(search) || l.location.toLowerCase().includes(search))
        }

        const page = Number(getParam(config, 'page') ?? '1')
        const pageSize = Number(getParam(config, 'page_size') ?? '10')

        return ok(config, paginate(list, page, pageSize))
    }

    return null
}

const handleStudents = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'get' && path === '/students/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)

        const search = (getParam(config, 'search') ?? '').toLowerCase()
        const classNo = getParam(config, 'class_no')

        let list = students.slice()
        if (search) {
            list = list.filter(s => s.name.toLowerCase().includes(search) || s.student_id.toLowerCase().includes(search))
        }
        if (classNo) {
            list = list.filter(s => s.class_no === classNo)
        }

        const page = Number(getParam(config, 'page') ?? '1')
        const pageSize = Number(getParam(config, 'page_size') ?? '10')

        return ok(config, paginate(list, page, pageSize))
    }

    return null
}

const handleTeachers = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'get' && path === '/teachers/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)

        const search = (getParam(config, 'search') ?? '').toLowerCase()
        let list = teachers.slice()
        if (search) {
            list = list.filter(t => t.name.toLowerCase().includes(search) || t.teacher_id.toLowerCase().includes(search))
        }

        const page = Number(getParam(config, 'page') ?? '1')
        const pageSize = Number(getParam(config, 'page_size') ?? '10')

        return ok(config, paginate(list, page, pageSize))
    }

    return null
}

const handleColleges = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'get' && (path === '/colleges/' || path === '/auth/colleges/')) {
        const auth = requireAuth(config)
        if (!auth.ok && path === '/colleges/') return ok(config, { detail: 'Unauthorized' }, 401)

        return ok(config, colleges)
    }

    if (method === 'post' && path === '/auth/check-email/') {
        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})
        const email = String(body.email ?? '')
        return ok(config, { email, available: true, message: '可用' })
    }

    if (method === 'post' && path === '/auth/check-student-id/') {
        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})
        const student_id = String(body.student_id ?? '')
        const exists = students.some(s => s.student_id === student_id)
        return ok(config, { student_id, available: !exists, message: exists ? '学号已存在' : '可用' })
    }

    if (method === 'post' && path === '/auth/send-verification-code/') {
        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})
        const email = String(body.email ?? '')
        return ok(config, { message: '验证码已发送', email })
    }

    if (method === 'post' && path === '/auth/verify-code/') {
        return ok(config, { message: '验证成功', verified: true })
    }

    if (method === 'post' && path === '/auth/register/') {
        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})
        const student_id = String(body.student_id ?? '')
        const name = String(body.name ?? '')
        return ok(config, { message: '注册成功', student_id, name })
    }

    return null
}

const handleMessages = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'get' && path === '/messages/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        return ok(config, { results: messages, count: messages.length })
    }

    if (method === 'get' && path === '/messages/unread_count/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const unread = messages.filter(m => !m.is_read).length
        return ok(config, { unread_count: unread })
    }

    if (method === 'post' && path === '/messages/') {
        const auth = requireAuth(config)
        if (!auth.ok || !auth.user) return ok(config, { detail: 'Unauthorized' }, 401)

        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})
        const id = (messages.reduce((m, x) => Math.max(m, x.message_id), 0) || 0) + 1
        const item: Message = {
            message_id: id,
            sender: auth.user.id,
            sender_name: auth.user.name,
            recipient: body.recipient ? Number(body.recipient) : undefined,
            recipient_name: body.recipient_name ?? '收件人',
            subject: String(body.subject ?? ''),
            content: String(body.content ?? ''),
            message_type: (body.message_type ?? 'personal') as Message['message_type'],
            message_type_display: '消息',
            scope: (body.scope ?? 'individual') as Message['scope'],
            scope_display: '范围',
            status: 'unread',
            status_display: '未读',
            borrow_request: body.borrow_request ? Number(body.borrow_request) : undefined,
            published_at: undefined,
            expires_at: body.expires_at ? String(body.expires_at) : undefined,
            email_sent: false,
            email_sent_at: undefined,
            is_read: false,
            created_at: nowIso(),
            updated_at: nowIso(),
        }
        messages.unshift(item)
        return ok(config, item)
    }

    const msgMatch = path.match(/^\/messages\/(\d+)\/$/)
    if (method === 'get' && msgMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(msgMatch[1])
        const found = messages.find(m => m.message_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        return ok(config, found)
    }

    if (method === 'put' && msgMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(msgMatch[1])
        const found = messages.find(m => m.message_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})
        if (body.subject !== undefined) found.subject = String(body.subject)
        if (body.content !== undefined) found.content = String(body.content)
        if (body.status !== undefined) {
            found.status = body.status
            found.status_display = String(body.status)
        }
        found.updated_at = nowIso()
        return ok(config, found)
    }

    if (method === 'delete' && msgMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(msgMatch[1])
        const idx = messages.findIndex(m => m.message_id === id)
        if (idx >= 0) messages.splice(idx, 1)
        return ok(config, {})
    }

    const msgReadMatch = path.match(/^\/messages\/(\d+)\/mark_read\/$/)
    if (method === 'post' && msgReadMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(msgReadMatch[1])
        const found = messages.find(m => m.message_id === id)
        if (found) {
            found.is_read = true
            found.status = 'read'
            found.status_display = '已读'
            found.updated_at = nowIso()
        }
        return ok(config, { message: '已读' })
    }

    if (method === 'post' && path === '/messages/mark_all_read/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        for (const m of messages) {
            m.is_read = true
            m.status = 'read'
            m.status_display = '已读'
            m.updated_at = nowIso()
        }
        return ok(config, { message: '全部已读' })
    }

    const msgArchiveMatch = path.match(/^\/messages\/(\d+)\/archive\/$/)
    if (method === 'post' && msgArchiveMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(msgArchiveMatch[1])
        const found = messages.find(m => m.message_id === id)
        if (found) {
            found.status = 'archived'
            found.status_display = '已归档'
            found.updated_at = nowIso()
        }
        return ok(config, { message: '已归档' })
    }

    return null
}

const handleBorrowRequests = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'get' && path === '/borrow-requests/') {
        const auth = requireAuth(config)
        if (!auth.ok || !auth.user) return ok(config, { detail: 'Unauthorized' }, 401)

        const status = getParam(config, 'status')
        let list = borrowRequests.slice()
        if (status) list = list.filter(r => r.status === status)

        return ok(config, { results: list, count: list.length })
    }

    const brMatch = path.match(/^\/borrow-requests\/(\d+)\/$/)
    if (method === 'get' && brMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(brMatch[1])
        const found = borrowRequests.find(r => r.request_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        return ok(config, found)
    }

    if (method === 'post' && path === '/borrow-requests/') {
        const auth = requireAuth(config)
        if (!auth.ok || !auth.user) return ok(config, { detail: 'Unauthorized' }, 401)
        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})
        const id = (borrowRequests.reduce((m, x) => Math.max(m, x.request_id), 0) || 0) + 1
        const deviceId = Number(body.device ?? 0)
        const device = devices.find(d => d.device_id === deviceId)
        const item: BorrowRequest = {
            request_id: id,
            student: auth.user.id,
            student_name: auth.user.name,
            student_id: auth.user.username,
            student_class: '计算机2024-1',
            device: deviceId,
            device_name: device?.name ?? `设备 ${deviceId}`,
            device_model: device?.model ?? 'MODEL',
            request_date: nowIso(),
            expected_borrow_date: String(body.expected_borrow_date ?? nowIso()),
            expected_return_date: String(body.expected_return_date ?? nowIso()),
            purpose: String(body.purpose ?? ''),
            status: 'pending',
            status_display: '待审批',
            created_at: nowIso(),
            updated_at: nowIso(),
            teacher: body.teacher ? Number(body.teacher) : undefined,
            teacher_name: body.teacher_name,
        }
        borrowRequests.unshift(item)
        return ok(config, item)
    }

    if (method === 'put' && brMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(brMatch[1])
        const found = borrowRequests.find(r => r.request_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        const body = typeof config.data === 'string' ? JSON.parse(config.data) : (config.data ?? {})
        if (body.expected_borrow_date !== undefined) found.expected_borrow_date = String(body.expected_borrow_date)
        if (body.expected_return_date !== undefined) found.expected_return_date = String(body.expected_return_date)
        if (body.purpose !== undefined) found.purpose = String(body.purpose)
        found.updated_at = nowIso()
        return ok(config, found)
    }

    if (method === 'delete' && brMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(brMatch[1])
        const idx = borrowRequests.findIndex(r => r.request_id === id)
        if (idx >= 0) borrowRequests.splice(idx, 1)
        return ok(config, {})
    }

    const approveMatch = path.match(/^\/borrow-requests\/(\d+)\/approve\/$/)
    if (method === 'post' && approveMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(approveMatch[1])
        const found = borrowRequests.find(r => r.request_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        found.status = 'approved'
        found.status_display = '已批准'
        found.updated_at = nowIso()
        return ok(config, found)
    }

    const rejectMatch = path.match(/^\/borrow-requests\/(\d+)\/reject\/$/)
    if (method === 'post' && rejectMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(rejectMatch[1])
        const found = borrowRequests.find(r => r.request_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        found.status = 'rejected'
        found.status_display = '已拒绝'
        found.updated_at = nowIso()
        return ok(config, found)
    }

    const cancelMatch = path.match(/^\/borrow-requests\/(\d+)\/cancel\/$/)
    if (method === 'post' && cancelMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        const id = Number(cancelMatch[1])
        const found = borrowRequests.find(r => r.request_id === id)
        if (!found) return ok(config, { detail: 'Not found' }, 404)
        found.status = 'cancelled'
        found.status_display = '已取消'
        found.updated_at = nowIso()
        return ok(config, found)
    }

    const deviceTeachersMatch = path.match(/^\/devices\/(\d+)\/teachers\/$/)
    if (method === 'get' && deviceTeachersMatch) {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)
        return ok(config, teachers.map(t => ({ id: t.id, name: t.name, teacher_id: t.teacher_id })))
    }

    return null
}

const handleStatistics = async (config: AxiosRequestConfig): Promise<MockHandlerResult> => {
    const path = parseUrlPath(config.url)
    const method = (config.method || 'get').toLowerCase()

    if (method === 'get' && path === '/statistics/dashboard/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)

        const borrowed = devices.filter(d => d.status === 'borrowed').length
        const maintenance = devices.filter(d => d.status === 'maintenance').length
        const available = devices.filter(d => d.status === 'available').length

        return ok(config, {
            total_students: students.length,
            total_devices: devices.length,
            total_labs: labs.length,
            borrowed_devices: borrowed,
            available_devices: available,
            overdue_borrows: 1,
            maintenance_devices: maintenance,
        })
    }

    if (method === 'get' && path === '/statistics/device_status_distribution/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)

        const counts: Record<string, number> = {}
        for (const d of devices) counts[d.status] = (counts[d.status] ?? 0) + 1
        return ok(
            config,
            Object.entries(counts).map(([status, count]) => ({ status, count }))
        )
    }

    if (method === 'get' && path === '/statistics/borrow_trends/') {
        const auth = requireAuth(config)
        if (!auth.ok) return ok(config, { detail: 'Unauthorized' }, 401)

        const today = new Date()
        const list = Array.from({ length: 7 }).map((_, i) => {
            const d = new Date(today)
            d.setDate(today.getDate() - (6 - i))
            const mm = String(d.getMonth() + 1).padStart(2, '0')
            const dd = String(d.getDate()).padStart(2, '0')
            return { date: `${d.getFullYear()}-${mm}-${dd}`, count: Math.floor(Math.random() * 10) }
        })
        return ok(config, list)
    }

    return null
}

export const createMockAdapter = () => {
    return async (config: AxiosRequestConfig): Promise<AxiosResponse> => {
        const method = (config.method || 'get').toLowerCase()
        const path = parseUrlPath(config.url)

        const handlers: Array<(c: AxiosRequestConfig) => Promise<MockHandlerResult>> = [
            handleAuth,
            handleDevices,
            handleLabs,
            handleStudents,
            handleTeachers,
            handleBorrowRecords,
            handleColleges,
            handleMessages,
            handleBorrowRequests,
            handleNotifications,
            handleStatistics,
        ]

        for (const h of handlers) {
            const res = await h(config)
            if (res) return res
        }

        if (method === 'get' && path === '/') {
            return ok(config, {})
        }

        return ok(config, { detail: `Mock not implemented: ${method.toUpperCase()} ${path}` }, 404)
    }
}

export const isMockEnabled = () => {
    const raw = (import.meta as any).env?.VITE_USE_MOCK
    if (raw === undefined) return false
    return asBool(raw)
}
