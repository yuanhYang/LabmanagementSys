from django.utils import timezone
from .models import Student, User
from .email_service import send_borrow_status_update_async
import logging

logger = logging.getLogger(__name__)


def send_borrow_request_notification(borrow_request, status, teacher_response=None):
    """发送借用申请状态变更邮件通知给学生"""
    try:
        # 获取学生信息
        student = borrow_request.student
        logger.info(f"开始发送借用申请状态变更邮件: 学生={student.student_id}, 状态={status}")
        
        # 获取学生对应的用户账户邮箱
        try:
            user = User.objects.get(user_id=student.student_id)
            student_email = user.email
            logger.info(f"获取学生邮箱: {student_email}")
        except User.DoesNotExist:
            logger.warning(f"找不到学生 {student.student_id} 对应的用户账户")
            return False
        
        if not student_email:
            logger.warning(f"学生 {student.student_id} 没有邮箱地址")
            return False
        
        # 格式化时间
        request_time = borrow_request.request_date.strftime('%Y-%m-%d %H:%M:%S')
        expected_borrow_time = borrow_request.expected_borrow_date.strftime('%Y-%m-%d %H:%M:%S')
        expected_return_time = borrow_request.expected_return_date.strftime('%Y-%m-%d %H:%M:%S')
        
        logger.info(f"准备调用celery异步任务发送邮件: {student_email}")
        
        # 异步发送邮件
        task_result = send_borrow_status_update_async.delay(
            student_email=student_email,
            student_name=student.name,
            device_name=borrow_request.device.name,
            status=status,
            request_time=request_time,
            expected_borrow_time=expected_borrow_time,
            expected_return_time=expected_return_time,
            teacher_response=teacher_response,
            borrow_time_tag=borrow_request.borrow_time_tag  # 添加时间标签
        )
        
        logger.info(f"Celery任务已提交: 任务ID={task_result.id}, 学生={student.student_id}, 状态={status}")
        return True
        
    except Exception as e:
        logger.error(f"发送借用申请状态变更邮件失败: {e}")
        return False


def send_borrow_request_notification_to_teacher(borrow_request, teacher_user):
    """发送借用申请通知邮件给教师"""
    try:
        logger.info(f"开始发送借用申请通知邮件给教师: 教师={teacher_user.user_id}, 申请ID={borrow_request.request_id}")
        
        # 获取教师邮箱
        teacher_email = teacher_user.email
        if not teacher_email:
            # 尝试从Teacher表获取邮箱
            from .models import Teacher
            try:
                teacher_obj = Teacher.objects.get(teacher_id=teacher_user.user_id)
                teacher_email = teacher_obj.email
                logger.info(f"从Teacher表获取教师邮箱: {teacher_email}")
            except Teacher.DoesNotExist:
                logger.warning(f"找不到教师 {teacher_user.user_id} 对应的教师记录")
                return False
        
        if not teacher_email:
            logger.warning(f"教师 {teacher_user.user_id} 没有邮箱地址")
            return False
        
        logger.info(f"获取教师邮箱: {teacher_email}")
        
        # 格式化时间
        request_time = borrow_request.request_date.strftime('%Y-%m-%d %H:%M:%S')
        expected_borrow_time = borrow_request.expected_borrow_date.strftime('%Y-%m-%d %H:%M:%S')
        expected_return_time = borrow_request.expected_return_date.strftime('%Y-%m-%d %H:%M:%S')
        
        logger.info(f"准备调用celery异步任务发送邮件给教师: {teacher_email}")
        
        # 异步发送邮件给教师
        from .email_service import send_borrow_request_to_teacher_async
        task_result = send_borrow_request_to_teacher_async.delay(
            teacher_email=teacher_email,
            teacher_name=teacher_user.name,
            student_name=borrow_request.student.name,
            student_id=borrow_request.student.student_id,
            device_name=borrow_request.device.name,
            request_time=request_time,
            expected_borrow_time=expected_borrow_time,
            expected_return_time=expected_return_time,
            purpose=borrow_request.purpose,
            request_id=borrow_request.request_id
        )
        
        logger.info(f"Celery任务已提交: 任务ID={task_result.id}, 教师={teacher_user.user_id}, 申请ID={borrow_request.request_id}")
        return True
        
    except Exception as e:
        logger.error(f"发送借用申请通知邮件给教师失败: {e}")
        return False


def send_borrow_request_confirmation_to_student(borrow_request, student_user):
    """发送借用申请确认邮件给学生"""
    try:
        logger.info(f"开始发送借用申请确认邮件给学生: 学生={student_user.user_id}, 申请ID={borrow_request.request_id}")
        
        # 获取学生邮箱
        student_email = student_user.email
        if not student_email:
            logger.warning(f"学生 {student_user.user_id} 没有邮箱地址")
            return False
        
        logger.info(f"获取学生邮箱: {student_email}")
        
        # 格式化时间
        request_time = borrow_request.request_date.strftime('%Y-%m-%d %H:%M:%S')
        expected_borrow_time = borrow_request.expected_borrow_date.strftime('%Y-%m-%d %H:%M:%S')
        expected_return_time = borrow_request.expected_return_date.strftime('%Y-%m-%d %H:%M:%S')
        
        logger.info(f"准备调用celery异步任务发送确认邮件给学生: {student_email}")
        
        # 异步发送确认邮件给学生
        from .email_service import send_borrow_request_confirmation_async
        task_result = send_borrow_request_confirmation_async.delay(
            student_email=student_email,
            student_name=student_user.name,
            device_name=borrow_request.device.name,
            request_time=request_time,
            expected_borrow_time=expected_borrow_time,
            expected_return_time=expected_return_time,
            purpose=borrow_request.purpose,
            request_id=borrow_request.request_id
        )
        
        logger.info(f"Celery任务已提交: 任务ID={task_result.id}, 学生={student_user.user_id}, 申请ID={borrow_request.request_id}")
        return True
        
    except Exception as e:
        logger.error(f"发送借用申请确认邮件给学生失败: {e}")
        return False


def send_borrow_record_status_notification(borrow_record, old_status, new_status):
    """发送借用记录状态变更邮件通知"""
    try:
        # 获取学生信息
        student = borrow_record.student
        
        # 获取学生对应的用户账户邮箱
        try:
            user = User.objects.get(user_id=student.student_id)
            student_email = user.email
        except User.DoesNotExist:
            logger.warning(f"找不到学生 {student.student_id} 对应的用户账户")
            return False
        
        # 状态显示映射
        status_display = {
            'borrowed': '已借出',
            'returned': '已归还',
            'overdue': '逾期',
            'lost': '丢失'
        }
        
        # 格式化时间
        borrow_time = borrow_record.borrow_date.strftime('%Y-%m-%d %H:%M:%S')
        expected_return_time = borrow_record.expected_return_date.strftime('%Y-%m-%d %H:%M:%S')
        return_time = borrow_record.return_date.strftime('%Y-%m-%d %H:%M:%S') if borrow_record.return_date else None
        
        # 异步发送邮件
        send_borrow_status_update_async.delay(
            student_email=student_email,
            student_name=student.name,
            device_name=borrow_record.device.name,
            status=f"{status_display.get(old_status, old_status)} -> {status_display.get(new_status, new_status)}",
            request_time=borrow_time,
            expected_borrow_time=borrow_time,
            expected_return_time=expected_return_time,
            teacher_response=f"设备状态已更新为：{status_display.get(new_status, new_status)}" + (f"，归还时间：{return_time}" if return_time else ""),
            borrow_time_tag=None  # 借用记录没有时间标签
        )
        
        logger.info(f"借用记录状态变更邮件发送成功: {student.student_id} - {old_status} -> {new_status}")
        return True
        
    except Exception as e:
        logger.error(f"发送借用记录状态变更邮件失败: {e}")
        return False


def send_message_email_notification(message, recipient_email=None):
    """发送站内信邮件通知"""
    try:
        # 如果没有提供收件人邮箱，尝试从收件人用户获取
        if not recipient_email and message.recipient:
            recipient_email = message.recipient.email
        
        if not recipient_email:
            logger.warning(f"消息 {message.message_id} 没有收件人邮箱")
            return False
        
        # 异步发送邮件
        from .email_service import send_message_notification_async
        send_message_notification_async.delay(
            recipient_email=recipient_email,
            recipient_name=message.recipient.name if message.recipient else '用户',
            sender_name=message.sender.name,
            subject=message.subject,
            content=message.content,
            message_type=message.message_type
        )
        
        # 更新消息的邮件发送状态
        message.email_sent = True
        message.email_sent_at = timezone.now()
        message.save(update_fields=['email_sent', 'email_sent_at'])
        
        logger.info(f"站内信邮件通知发送成功: {message.message_id}")
        return True
        
    except Exception as e:
        logger.error(f"发送站内信邮件通知失败: {e}")
        return False


def send_bulk_message_email(message, email_recipients):
    """批量发送站内信邮件通知"""
    try:
        import json
        from .models import User, Student, Teacher
        
        # 解析收件人列表
        if isinstance(email_recipients, str):
            recipients = json.loads(email_recipients)
        else:
            recipients = email_recipients
        
        success_count = 0
        
        for recipient_info in recipients:
            try:
                # 获取收件人邮箱
                recipient_email = None
                recipient_name = "用户"
                
                if 'email' in recipient_info:
                    recipient_email = recipient_info['email']
                    recipient_name = recipient_info.get('name', '用户')
                elif 'user_id' in recipient_info:
                    # 通过user_id查找用户
                    try:
                        user = User.objects.get(user_id=recipient_info['user_id'])
                        recipient_email = user.email
                        recipient_name = user.name
                    except User.DoesNotExist:
                        continue
                elif 'student_id' in recipient_info:
                    # 通过student_id查找学生
                    try:
                        student = Student.objects.get(student_id=recipient_info['student_id'])
                        user = User.objects.get(user_id=student.student_id)
                        recipient_email = user.email
                        recipient_name = student.name
                    except (Student.DoesNotExist, User.DoesNotExist):
                        continue
                elif 'teacher_id' in recipient_info:
                    # 通过teacher_id查找教师
                    try:
                        teacher = Teacher.objects.get(teacher_id=recipient_info['teacher_id'])
                        recipient_email = teacher.email
                        recipient_name = teacher.name
                    except Teacher.DoesNotExist:
                        continue
                
                if recipient_email:
                    # 异步发送邮件
                    from .email_service import send_message_notification_async
                    send_message_notification_async.delay(
                        recipient_email=recipient_email,
                        recipient_name=recipient_name,
                        sender_name=message.sender.name,
                        subject=message.subject,
                        content=message.content,
                        message_type=message.message_type
                    )
                    success_count += 1
                    
            except Exception as e:
                logger.error(f"发送邮件给 {recipient_info} 失败: {e}")
                continue
        
        # 更新消息的邮件发送状态
        if success_count > 0:
            message.email_sent = True
            message.email_sent_at = timezone.now()
            message.save(update_fields=['email_sent', 'email_sent_at'])
        
        logger.info(f"批量站内信邮件通知发送成功: {message.message_id}, 成功发送 {success_count} 封")
        return success_count > 0
        
    except Exception as e:
        logger.error(f"批量发送站内信邮件通知失败: {e}")
        return False


def send_message_email_notification_async(message_id):
    """异步发送站内信邮件通知（通过Celery任务）"""
    try:
        from .models import Message
        message = Message.objects.get(message_id=message_id)
        return send_message_email_notification(message)
    except Exception as e:
        logger.error(f"异步发送站内信邮件通知失败: {e}")
        return False


def send_bulk_message_email_async(message_id, email_recipients):
    """异步批量发送站内信邮件通知（通过Celery任务）"""
    try:
        from .models import Message
        message = Message.objects.get(message_id=message_id)
        return send_bulk_message_email(message, email_recipients)
    except Exception as e:
        logger.error(f"异步批量发送站内信邮件通知失败: {e}")
        return False


# Celery异步任务装饰器
from celery import shared_task

@shared_task(autoretry_for=(Exception,), retry_kwargs={'max_retries': 3, 'countdown': 60})
def send_message_email_notification_async_task(message_id):
    """异步发送消息通知邮件任务"""
    try:
        result = send_message_email_notification_async(message_id)
        if not result:
            raise Exception("消息通知邮件发送失败")
        return result
    except Exception as exc:
        logger.error(f"消息通知邮件发送失败: {exc}")
        raise


@shared_task(autoretry_for=(Exception,), retry_kwargs={'max_retries': 3, 'countdown': 60})
def send_bulk_message_email_async_task(message_id, email_recipients):
    """异步批量发送消息通知邮件任务"""
    try:
        result = send_bulk_message_email_async(message_id, email_recipients)
        if not result:
            raise Exception("批量消息通知邮件发送失败")
        return result
    except Exception as exc:
        logger.error(f"批量消息通知邮件发送失败: {exc}")
        raise
