"""
验证码服务类
专门处理验证码的生成、存储、验证和发送
"""
import random
import string
import time
import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from .cache_utils import cache

logger = logging.getLogger(__name__)


class VerificationCodeService:
    """验证码服务类"""
    
    def __init__(self):
        self.prefixes = getattr(settings, 'REDIS_KEY_PREFIXES', {
            'verification_code': 'verification_code',
            'rate_limit': 'rate_limit',
            'email_send_record': 'email_send_record',
        })
    
    def generate_code(self, length: Optional[int] = None) -> str:
        """
        生成验证码
        
        Args:
            length: 验证码长度，默认使用settings中的配置
            
        Returns:
            str: 生成的验证码
        """
        if length is None:
            length = getattr(settings, 'VERIFICATION_CODE_LENGTH', 6)
        
        # 生成纯数字验证码
        return ''.join(random.choices(string.digits, k=length))
    
    def _get_verification_code_key(self, email: str) -> str:
        """获取验证码存储键"""
        return f"{self.prefixes['verification_code']}_{email}"
    
    def _get_rate_limit_key(self, email: str) -> str:
        """获取频率限制键"""
        return f"{self.prefixes['rate_limit']}_{email}"
    
    def _get_send_record_key(self, email: str) -> str:
        """获取发送记录键"""
        return f"{self.prefixes['email_send_record']}_{email}"
    
    def check_rate_limit(self, email: str) -> Tuple[bool, str]:
        """
        检查发送频率限制
        
        Args:
            email: 邮箱地址
            
        Returns:
            Tuple[bool, str]: (是否允许发送, 提示信息)
        """
        rate_limit_key = self._get_rate_limit_key(email)
        send_record_key = self._get_send_record_key(email)
        
        try:
            # 检查当前是否在限制期内
            if cache.exists(rate_limit_key):
                return False, "发送过于频繁，请稍后再试"
            
            # 检查发送记录
            rate_limit_window = getattr(settings, 'VERIFICATION_CODE_RATE_LIMIT_WINDOW', 300)  # 5分钟
            send_limit = getattr(settings, 'VERIFICATION_CODE_SEND_LIMIT', 5)
            
            # 获取发送记录
            send_records = cache.get(send_record_key)
            if send_records is None:
                send_records = []
            
            current_time = time.time()
            
            # 清理过期的发送记录
            send_records = [record for record in send_records if current_time - record < rate_limit_window]
            
            # 检查是否超过发送限制
            if len(send_records) >= send_limit:
                return False, f"发送次数过多，请{rate_limit_window // 60}分钟后再试"
            
            return True, "可以发送"
            
        except Exception as e:
            logger.error(f"检查频率限制失败: {e}")
            # 如果Redis出错，允许发送（降级处理）
            return True, "可以发送"
    
    def store_verification_code(self, email: str, code: str) -> bool:
        """
        存储验证码
        
        Args:
            email: 邮箱地址
            code: 验证码
            
        Returns:
            bool: 存储是否成功
        """
        cache_key = self._get_verification_code_key(email)
        expire_minutes = getattr(settings, 'VERIFICATION_CODE_EXPIRE_MINUTES', 10)
        
        try:
            return cache.set(cache_key, code, timeout=expire_minutes * 60)
        except Exception as e:
            logger.error(f"存储验证码失败: {e}")
            return False
    
    def verify_code(self, email: str, code: str) -> Tuple[bool, str]:
        """
        验证验证码
        
        Args:
            email: 邮箱地址
            code: 验证码
            
        Returns:
            Tuple[bool, str]: (验证是否成功, 提示信息)
        """
        cache_key = self._get_verification_code_key(email)
        
        try:
            stored_code = cache.get(cache_key)
            
            if stored_code is None:
                return False, "验证码已过期或不存在"
            
            if str(stored_code) == str(code):
                # 验证成功，删除验证码
                cache.delete(cache_key)
                return True, "验证码验证成功"
            else:
                return False, "验证码错误"
                
        except Exception as e:
            logger.error(f"验证验证码失败: {e}")
            return False, "验证码验证失败"
    
    def send_verification_email(self, email: str, purpose: str = "注册") -> Tuple[bool, str]:
        """
        发送验证码邮件
        
        Args:
            email: 邮箱地址
            purpose: 验证码用途（注册、找回密码等）
            
        Returns:
            Tuple[bool, str]: (发送是否成功, 提示信息)
        """
        try:
            # 检查频率限制
            can_send, limit_message = self.check_rate_limit(email)
            if not can_send:
                return False, limit_message
            
            # 生成验证码
            code = self.generate_code()
            
            # 存储验证码
            if not self.store_verification_code(email, code):
                return False, "验证码存储失败，请稍后重试"
            
            # 发送邮件 - 使用模板
            from django.template.loader import render_to_string
            from django.core.mail import EmailMultiAlternatives
            
            subject = f'{getattr(settings, "SYSTEM_NAME", "TEST_LAB")} - {purpose}验证码'
            
            # 渲染HTML模板
            context = {
                'subject': subject,
                'code': code,
                'purpose_text': purpose,
                'year': timezone.now().year,
                'contact_email': getattr(settings, 'SYSTEM_CONTACT_EMAIL', settings.DEFAULT_FROM_EMAIL),
                'expire_minutes': getattr(settings, 'VERIFICATION_CODE_EXPIRE_MINUTES', 10),
                'system_name': getattr(settings, 'SYSTEM_NAME', 'TEST_LAB'),
            }
            
            html_content = render_to_string('emails/verification.html', context)
            
            # 创建纯文本版本（从HTML模板提取）
            text_content = render_to_string('emails/verification.html', context)
            
            # 创建邮件对象
            msg = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@testlab.com'),
                to=[email]
            )
            
            # 添加HTML版本
            msg.attach_alternative(html_content, "text/html")
            
            # 发送邮件
            msg.send()
            
            # 更新发送记录
            self._update_send_record(email)
            
            # 设置频率限制
            send_interval = getattr(settings, 'VERIFICATION_CODE_SEND_INTERVAL', 60)
            rate_limit_key = self._get_rate_limit_key(email)
            cache.set(rate_limit_key, True, timeout=send_interval)
            
            logger.info(f"验证码邮件发送成功: {email}")
            return True, "验证码已发送到您的邮箱"
            
        except Exception as e:
            logger.error(f"发送验证码邮件失败: {e}")
            return False, f"发送失败: {str(e)}"
    
    def _update_send_record(self, email: str):
        """更新发送记录"""
        try:
            send_record_key = self._get_send_record_key(email)
            send_records = cache.get(send_record_key)
            if send_records is None:
                send_records = []
            send_records.append(time.time())
            
            # 存储发送记录，设置较长的过期时间
            rate_limit_window = getattr(settings, 'VERIFICATION_CODE_RATE_LIMIT_WINDOW', 300)
            cache.set(send_record_key, send_records, timeout=rate_limit_window + 60)
            
        except Exception as e:
            logger.error(f"更新发送记录失败: {e}")
    
    def is_code_valid(self, email: str) -> bool:
        """
        检查验证码是否有效（未过期）
        
        Args:
            email: 邮箱地址
            
        Returns:
            bool: 验证码是否有效
        """
        cache_key = self._get_verification_code_key(email)
        try:
            return cache.exists(cache_key)
        except Exception as e:
            logger.error(f"检查验证码有效性失败: {e}")
            return False
    
    def clear_verification_code(self, email: str) -> bool:
        """
        清除验证码
        
        Args:
            email: 邮箱地址
            
        Returns:
            bool: 清除是否成功
        """
        cache_key = self._get_verification_code_key(email)
        try:
            return cache.delete(cache_key)
        except Exception as e:
            logger.error(f"清除验证码失败: {e}")
            return False


# 创建全局验证码服务实例
verification_service = VerificationCodeService()


def get_verification_service() -> VerificationCodeService:
    """获取验证码服务实例"""
    return verification_service
