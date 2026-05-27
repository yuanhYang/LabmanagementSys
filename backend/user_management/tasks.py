from celery import shared_task
from django.utils import timezone
from datetime import datetime, timedelta
from .models import BorrowRecord, Student, User, Message
from .email_service import EmailService
import logging

logger = logging.getLogger(__name__)


@shared_task
def send_overdue_reminders():
    """发送逾期提醒邮件"""
    try:
        now = timezone.now()
        
        # 查找所有逾期的借用记录
        overdue_records = BorrowRecord.objects.filter(
            status='borrowed',
            expected_return_date__lt=now
        ).select_related('student', 'device')
        
        if not overdue_records.exists():
            logger.info("没有逾期的借用记录")
            return
        
        sent_count = 0
        failed_count = 0
        
        # 系统发送者：优先使用超级管理员，否则回退第一个用户
        system_sender = User.objects.filter(is_superuser=True).first() or User.objects.first()

        for record in overdue_records:
            try:
                # 24小时节流：避免重复提醒刷屏
                if record.last_overdue_reminder_at and (now - record.last_overdue_reminder_at) < timedelta(hours=24):
                    continue

                # 获取学生对应的用户邮箱
                try:
                    user = User.objects.get(user_id=record.student.student_id)
                    student_email = user.email
                except User.DoesNotExist:
                    logger.warning(f"找不到学生 {record.student.student_id} 对应的用户账户")
                    failed_count += 1
                    continue
                
                # 计算逾期天数
                overdue_days = (now - record.expected_return_date).days

                sent_any = False

                # 创建站内提醒消息（保证可追踪与已读逻辑）
                try:
                    if system_sender:
                        Message.objects.create(
                            sender=system_sender,
                            recipient=user,
                            subject=f"逾期提醒 - {record.device.name}",
                            content=(
                                f"您借用的设备 {record.device.name} 已逾期 {overdue_days} 天。"
                                f"借用时间：{record.borrow_date.strftime('%Y-%m-%d %H:%M:%S')}，"
                                f"预期归还：{record.expected_return_date.strftime('%Y-%m-%d %H:%M:%S')}。"
                                "请尽快联系教师归还设备。"
                            ),
                            message_type='reminder',
                            scope='individual',
                            status='published',
                            published_at=now,
                        )
                        sent_any = True
                except Exception as e:
                    logger.error(f"创建逾期站内提醒失败: {record.student.student_id} - {record.device.name}, 错误: {e}")

                # 发送逾期提醒邮件（如用户有邮箱）
                if student_email:
                    success = EmailService.send_overdue_reminder(
                        student_email=student_email,
                        student_name=record.student.name,
                        device_name=record.device.name,
                        device_model=record.device.model,
                        borrow_date=record.borrow_date.strftime('%Y-%m-%d %H:%M:%S'),
                        expected_return_date=record.expected_return_date.strftime('%Y-%m-%d %H:%M:%S'),
                        overdue_days=overdue_days
                    )
                    if success:
                        sent_any = True
                    else:
                        logger.error(f"逾期提醒邮件发送失败: {record.student.student_id} - {record.device.name}")
                else:
                    logger.warning(f"学生 {record.student.student_id} 没有设置邮箱，将仅发送站内提醒")

                if sent_any:
                    sent_count += 1
                    record.last_overdue_reminder_at = now
                    record.overdue_reminder_count = (record.overdue_reminder_count or 0) + 1
                    record.save(update_fields=['last_overdue_reminder_at', 'overdue_reminder_count', 'updated_at'])
                    logger.info(f"逾期提醒发送成功(节流后): {record.student.student_id} - {record.device.name}")
                else:
                    failed_count += 1
                    logger.error(f"逾期提醒发送失败(站内+邮件均失败): {record.student.student_id} - {record.device.name}")
                    
            except Exception as e:
                failed_count += 1
                logger.error(f"处理逾期记录失败: {record.student.student_id} - {record.device.name}, 错误: {e}")
        
        logger.info(f"逾期提醒任务完成: 成功发送 {sent_count} 封，失败 {failed_count} 封")
        return {
            'success': True,
            'sent_count': sent_count,
            'failed_count': failed_count,
            'total_overdue': overdue_records.count()
        }
        
    except Exception as e:
        logger.error(f"逾期提醒任务执行失败: {e}")
        return {
            'success': False,
            'error': str(e)
        }


@shared_task
def update_overdue_status():
    """更新逾期状态"""
    try:
        now = timezone.now()
        
        # 查找所有应该标记为逾期的借用记录
        overdue_records = BorrowRecord.objects.filter(
            status='borrowed',
            expected_return_date__lt=now,
            was_overdue=False  # 只处理还没有标记为逾期的记录
        )
        
        updated_count = 0
        
        for record in overdue_records:
            # 计算逾期天数
            overdue_days = (now - record.expected_return_date).days
            
            # 更新记录状态
            record.was_overdue = True
            record.overdue_days = overdue_days
            record.save()
            
            updated_count += 1
            logger.info(f"更新逾期状态: {record.student.student_id} - {record.device.name}, 逾期 {overdue_days} 天")
        
        logger.info(f"逾期状态更新完成: 更新了 {updated_count} 条记录")
        return {
            'success': True,
            'updated_count': updated_count
        }
        
    except Exception as e:
        logger.error(f"逾期状态更新任务执行失败: {e}")
        return {
            'success': False,
            'error': str(e)
        }
