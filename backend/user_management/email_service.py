import random
import string
from datetime import datetime, timedelta
from django.core.mail import send_mail, EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from .cache_utils import cache
from celery import shared_task
import logging
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)


class EmailService:
    """邮件发送服务"""

    @staticmethod
    def _base_template_context():
        return {
            'system_name': getattr(settings, 'SYSTEM_NAME', 'TEST_LAB'),
            'brand_title': getattr(settings, 'EMAIL_BRAND_TITLE', getattr(settings, 'SYSTEM_NAME', 'TEST_LAB')),
            'brand_subtitle': getattr(settings, 'EMAIL_BRAND_SUBTITLE', '实验室设备管理系统'),
            'footer_notice': getattr(
                settings,
                'EMAIL_FOOTER_NOTICE',
                f"此邮件由{getattr(settings, 'SYSTEM_NAME', 'TEST_LAB')}系统自动发送，请勿直接回复",
            ),
            'copyright_text': getattr(
                settings,
                'EMAIL_COPYRIGHT_TEXT',
                f"© {getattr(settings, 'SYSTEM_NAME', 'TEST_LAB')} - 实验室设备管理系统",
            ),
            'site_url': getattr(settings, 'SITE_URL', getattr(settings, 'FRONTEND_URL', '')),
            'contact_email': getattr(settings, 'SYSTEM_CONTACT_EMAIL', getattr(settings, 'DEFAULT_FROM_EMAIL', '')),
            'year': datetime.now().year,
            'borrow_request_action_label': getattr(settings, 'EMAIL_ACTION_BORROW_REQUEST_LABEL', '处理申请'),
        }

    @staticmethod
    def _merge_context(context):
        base = EmailService._base_template_context()
        base.update(context or {})
        return base
    
    @staticmethod
    def _send_email_with_retry(subject, message, from_email, recipient_list, 
                              html_message=None, max_retries=3, retry_delay=5):
        """带重试机制的邮件发送方法"""
        import time
        
        for attempt in range(max_retries):
            try:
                # 使用Django的send_mail方法，简化逻辑
                result = send_mail(
                    subject=subject,
                    message=message,
                    from_email=from_email,
                    recipient_list=recipient_list,
                    html_message=html_message,
                    fail_silently=False
                )
                
                if result:
                    logger.info(f"邮件发送成功 (尝试 {attempt + 1}/{max_retries}): {recipient_list}")
                    return True
                else:
                    logger.warning(f"邮件发送返回False (尝试 {attempt + 1}/{max_retries}): {recipient_list}")
                    
            except Exception as e:
                logger.error(f"邮件发送失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    logger.info(f"等待 {retry_delay} 秒后重试...")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # 指数退避
                else:
                    logger.error(f"邮件发送最终失败，已尝试 {max_retries} 次")
                    return False
        
        return False
    
    @staticmethod
    def send_welcome_email(student_data):
        """发送欢迎邮件"""
        try:
            context = EmailService._merge_context({
                'name': student_data['name'],
                'student_id': student_data['student_id'],
                'college_name': student_data.get('college_name', ''),
                'register_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            })
            
            html_content = render_to_string('emails/welcome.html', context)
            
            # 使用带重试机制的邮件发送
            success = EmailService._send_email_with_retry(
                subject=f'欢迎加入{settings.SYSTEM_NAME}',
                message='',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[student_data['email']],
                html_message=html_content
            )
            
            if not success:
                raise Exception("邮件发送失败，已重试多次")
            
            logger.info(f"欢迎邮件发送成功: {student_data['email']}")
            return True
            
        except Exception as e:
            logger.error(f"发送欢迎邮件失败: {e}")
            return False
    
    @staticmethod
    def send_verification_code(email, purpose='注册验证'):
        """发送验证码邮件"""
        try:
            # 检查发送频率限制
            if not EmailService._check_send_limit(email):
                return False, "发送过于频繁，请稍后再试"
            
            # 生成验证码
            code = EmailService._generate_verification_code()
            
            # 存储验证码到Redis
            cache_key = f"verification_code:{email}"
            cache.set(cache_key, code, timeout=settings.VERIFICATION_CODE_EXPIRE_MINUTES * 60)
            
            # 更新发送记录
            EmailService._update_send_record(email)
            
            context = EmailService._merge_context({
                'subject': f'{settings.SYSTEM_NAME} - {purpose}',
                'code': code,
                'purpose_text': purpose,
                'expire_minutes': getattr(settings, 'VERIFICATION_CODE_EXPIRE_MINUTES', 10),
            })
            
            html_content = render_to_string('emails/verification.html', context)
            
            # 使用带重试机制的邮件发送
            success = EmailService._send_email_with_retry(
                subject=f'{settings.SYSTEM_NAME} - {purpose}',
                message=f'您的验证码是: {code}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                html_message=html_content
            )
            
            if not success:
                raise Exception("邮件发送失败，已重试多次")
            
            logger.info(f"验证码邮件发送成功: {email}")
            return True, "验证码发送成功"
            
        except Exception as e:
            logger.error(f"发送验证码邮件失败: {e}")
            return False, "发送失败，请稍后重试"
    
    @staticmethod
    def verify_code(email, code):
        """验证验证码"""
        try:
            cache_key = f"verification_code:{email}"
            stored_code = cache.get(cache_key)
            
            if not stored_code:
                return False, "验证码已过期或不存在"
            
            if stored_code == code:
                # 验证成功后删除验证码
                cache.delete(cache_key)
                return True, "验证成功"
            else:
                return False, "验证码错误"
                
        except Exception as e:
            logger.error(f"验证码验证失败: {e}")
            return False, "验证失败"
    
    @staticmethod
    def send_borrow_status_update(student_email, student_name, device_name, status, 
                                 request_time, expected_borrow_time, expected_return_time,
                                 teacher_response=None, borrow_time_tag=None):
        """发送借用状态更新邮件"""
        try:
            status_map = {
                'pending': '待处理',
                'approved': '已批准',
                'rejected': '已拒绝',
                'cancelled': '已取消',
            }
            
            context = EmailService._merge_context({
                'student_name': student_name,
                'device_name': device_name,
                'status': status,
                'status_text': status_map.get(status, status),
                'request_time': request_time,
                'expected_borrow_time': expected_borrow_time,
                'expected_return_time': expected_return_time,
                'teacher_response': teacher_response,
                'borrow_time_tag': borrow_time_tag,  # 添加时间标签
            })
            
            html_content = render_to_string('emails/borrow_status_update.html', context)
            
            # 使用带重试机制的邮件发送
            success = EmailService._send_email_with_retry(
                subject=f'{settings.SYSTEM_NAME} - 借用申请状态更新',
                message='',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[student_email],
                html_message=html_content
            )
            
            if not success:
                raise Exception("邮件发送失败，已重试多次")
            
            logger.info(f"借用状态更新邮件发送成功: {student_email}")
            return True
            
        except Exception as e:
            logger.error(f"发送借用状态更新邮件失败: {e}")
            return False
    
    @staticmethod
    def send_message_notification(recipient_email, recipient_name, sender_name, 
                                subject, content, message_type='personal'):
        """发送消息通知邮件"""
        try:
            context = EmailService._merge_context({
                'subject': subject,
                'recipient_name': recipient_name,
                'sender_name': sender_name,
                'content': content,
                'message_type': message_type,
            })
            
            html_content = render_to_string('emails/message_notification.html', context)
            
            # 使用带重试机制的邮件发送
            success = EmailService._send_email_with_retry(
                subject=f'{settings.SYSTEM_NAME} - {subject}',
                message=content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient_email],
                html_message=html_content
            )
            
            if not success:
                raise Exception("邮件发送失败，已重试多次")
            
            logger.info(f"消息通知邮件发送成功: {recipient_email}")
            return True
            
        except Exception as e:
            logger.error(f"发送消息通知邮件失败: {e}")
            return False
    
    @staticmethod
    def send_borrow_request_to_teacher(teacher_email, teacher_name, student_name, student_id,
                                     device_name, request_time, expected_borrow_time, 
                                     expected_return_time, purpose, request_id):
        """发送借用申请通知邮件给教师"""
        try:
            context = EmailService._merge_context({
                'teacher_name': teacher_name,
                'student_name': student_name,
                'student_id': student_id,
                'device_name': device_name,
                'request_time': request_time,
                'expected_borrow_time': expected_borrow_time,
                'expected_return_time': expected_return_time,
                'purpose': purpose,
                'request_id': request_id,
            })
            
            html_content = render_to_string('emails/borrow_request_to_teacher.html', context)
            
            # 使用带重试机制的邮件发送
            success = EmailService._send_email_with_retry(
                subject=f'{settings.SYSTEM_NAME} - 新的设备借用申请',
                message=f'学生 {student_name} ({student_id}) 申请借用设备 {device_name}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[teacher_email],
                html_message=html_content
            )
            
            if not success:
                raise Exception("邮件发送失败，已重试多次")
            
            logger.info(f"借用申请通知邮件发送给教师成功: {teacher_email}")
            return True
            
        except Exception as e:
            logger.error(f"发送借用申请通知邮件给教师失败: {e}")
            return False
    
    @staticmethod
    def send_borrow_request_confirmation(student_email, student_name, device_name, 
                                       request_time, expected_borrow_time, expected_return_time,
                                       purpose, request_id):
        """发送借用申请确认邮件给学生"""
        try:
            context = EmailService._merge_context({
                'student_name': student_name,
                'device_name': device_name,
                'request_time': request_time,
                'expected_borrow_time': expected_borrow_time,
                'expected_return_time': expected_return_time,
                'purpose': purpose,
                'request_id': request_id,
            })
            
            html_content = render_to_string('emails/borrow_request_confirmation.html', context)
            
            # 使用带重试机制的邮件发送
            success = EmailService._send_email_with_retry(
                subject=f'{settings.SYSTEM_NAME} - 借用申请已提交',
                message='',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[student_email],
                html_message=html_content
            )
            
            if not success:
                raise Exception("邮件发送失败，已重试多次")
            
            logger.info(f"借用申请确认邮件发送成功: {student_email}")
            return True
            
        except Exception as e:
            logger.error(f"发送借用申请确认邮件失败: {e}")
            return False
    
    @staticmethod
    def _generate_verification_code():
        """生成验证码"""
        return ''.join(random.choices(string.digits, k=settings.VERIFICATION_CODE_LENGTH))
    
    @staticmethod
    def _check_send_limit(email):
        """检查发送频率限制"""
        send_record_key = f"email_send_record:{email}"
        send_records = cache.get(send_record_key)
        if send_records is None:
            send_records = []
        
        # 清理过期的发送记录
        now = datetime.now()
        valid_records = [
            record for record in send_records 
            if now - record < timedelta(minutes=settings.VERIFICATION_CODE_SEND_INTERVAL)
        ]
        
        # 检查是否超过限制
        if len(valid_records) >= settings.VERIFICATION_CODE_SEND_LIMIT:
            return False
        
        return True
    
    @staticmethod
    def _update_send_record(email):
        """更新发送记录"""
        send_record_key = f"email_send_record:{email}"
        send_records = cache.get(send_record_key)
        if send_records is None:
            send_records = []
        send_records.append(datetime.now())
        
        # 保存记录，过期时间为发送间隔时间
        cache.set(send_record_key, send_records, 
                 timeout=settings.VERIFICATION_CODE_SEND_INTERVAL * 60)
    
    @staticmethod
    def send_overdue_reminder(student_email, student_name, device_name, device_model,
                             borrow_date, expected_return_date, overdue_days):
        """发送逾期提醒邮件"""
        try:
            context = EmailService._merge_context({
                'student_name': student_name,
                'device_name': device_name,
                'device_model': device_model,
                'borrow_date': borrow_date,
                'expected_return_date': expected_return_date,
                'overdue_days': overdue_days,
            })
            
            html_content = render_to_string('emails/overdue_reminder.html', context)
            
            # 根据逾期天数设置不同的主题
            if overdue_days <= 3:
                subject = f'设备借用逾期提醒 - {device_name}'
            elif overdue_days <= 7:
                subject = f'设备借用严重逾期提醒 - {device_name}'
            else:
                subject = f'设备借用严重逾期警告 - {device_name}'
            
            text_content = f'''
            亲爱的 {student_name}：
            
            您借用的设备 "{device_name} ({device_model})" 已逾期 {overdue_days} 天。
            
            借用信息：
            - 设备名称：{device_name} ({device_model})
            - 借用日期：{borrow_date}
            - 预期归还日期：{expected_return_date}
            - 逾期天数：{overdue_days} 天
            
            请尽快归还设备，如有疑问请联系管理员。
            
            此邮件由{getattr(settings, 'SYSTEM_NAME', 'TEST_LAB')}系统自动发送。
            '''
            
            # 使用带重试机制的邮件发送
            success = EmailService._send_email_with_retry(
                subject=subject,
                message=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[student_email],
                html_message=html_content
            )
            
            if not success:
                raise Exception("邮件发送失败，已重试多次")
            
            logger.info(f"逾期提醒邮件发送成功: {student_email}")
            return True
            
        except Exception as e:
            logger.error(f"发送逾期提醒邮件失败: {e}")
            return False


# Celery异步任务
@shared_task(autoretry_for=(Exception,), retry_kwargs={'max_retries': 3, 'countdown': 60})
def send_welcome_email_async(student_data):
    """异步发送欢迎邮件"""
    try:
        result = EmailService.send_welcome_email(student_data)
        if not result:
            raise Exception("邮件发送失败")
        return result
    except Exception as exc:
        logger.error(f"欢迎邮件发送失败: {exc}")
        raise


@shared_task(autoretry_for=(Exception,), retry_kwargs={'max_retries': 3, 'countdown': 60})
def send_verification_code_async(email, purpose='注册验证'):
    """异步发送验证码邮件"""
    try:
        result = EmailService.send_verification_code(email, purpose)
        if not result[0]:  # 返回的是 (success, message) 元组
            raise Exception(f"验证码邮件发送失败: {result[1]}")
        return result
    except Exception as exc:
        logger.error(f"验证码邮件发送失败: {exc}")
        raise


@shared_task(autoretry_for=(Exception,), retry_kwargs={'max_retries': 3, 'countdown': 60})
def send_borrow_status_update_async(student_email, student_name, device_name, status,
                                   request_time, expected_borrow_time, expected_return_time,
                                   teacher_response=None, borrow_time_tag=None):
    """异步发送借用状态更新邮件"""
    try:
        result = EmailService.send_borrow_status_update(
            student_email, student_name, device_name, status,
            request_time, expected_borrow_time, expected_return_time, teacher_response, borrow_time_tag
        )
        if not result:
            raise Exception("借用状态更新邮件发送失败")
        return result
    except Exception as exc:
        logger.error(f"借用状态更新邮件发送失败: {exc}")
        raise


@shared_task(autoretry_for=(Exception,), retry_kwargs={'max_retries': 3, 'countdown': 60})
def send_message_notification_async(recipient_email, recipient_name, sender_name,
                                   subject, content, message_type='personal'):
    """异步发送消息通知邮件"""
    try:
        result = EmailService.send_message_notification(
            recipient_email, recipient_name, sender_name, subject, content, message_type
        )
        if not result:
            raise Exception("消息通知邮件发送失败")
        return result
    except Exception as exc:
        logger.error(f"消息通知邮件发送失败: {exc}")
        raise


@shared_task(autoretry_for=(Exception,), retry_kwargs={'max_retries': 3, 'countdown': 60})
def send_borrow_request_to_teacher_async(teacher_email, teacher_name, student_name, student_id,
                                        device_name, request_time, expected_borrow_time, 
                                        expected_return_time, purpose, request_id):
    """异步发送借用申请通知邮件给教师"""
    try:
        result = EmailService.send_borrow_request_to_teacher(
            teacher_email, teacher_name, student_name, student_id,
            device_name, request_time, expected_borrow_time, 
            expected_return_time, purpose, request_id
        )
        if not result:
            raise Exception("借用申请通知邮件发送失败")
        return result
    except Exception as exc:
        logger.error(f"借用申请通知邮件发送失败: {exc}")
        raise


@shared_task(autoretry_for=(Exception,), retry_kwargs={'max_retries': 3, 'countdown': 60})
def send_borrow_request_confirmation_async(student_email, student_name, device_name, 
                                         request_time, expected_borrow_time, expected_return_time,
                                         purpose, request_id):
    """异步发送借用申请确认邮件给学生"""
    try:
        result = EmailService.send_borrow_request_confirmation(
            student_email, student_name, device_name, 
            request_time, expected_borrow_time, expected_return_time,
            purpose, request_id
        )
        if not result:
            raise Exception("借用申请确认邮件发送失败")
        return result
    except Exception as exc:
        logger.error(f"借用申请确认邮件发送失败: {exc}")
        raise


