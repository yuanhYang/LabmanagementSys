"""
自定义邮件后端，提供更稳定的SMTP连接管理
"""
import smtplib
import ssl
import logging
from django.core.mail.backends.smtp import EmailBackend as SMTPEmailBackend
from django.conf import settings

logger = logging.getLogger(__name__)


class RobustSMTPEmailBackend(SMTPEmailBackend):
    """增强的SMTP邮件后端，提供更好的连接管理"""
    
    def __init__(self, host=None, port=None, username=None, password=None,
                 use_tls=None, fail_silently=False, use_ssl=None, timeout=None,
                 ssl_keyfile=None, ssl_certfile=None, **kwargs):
        super().__init__(
            host=host, port=port, username=username, password=password,
            use_tls=use_tls, fail_silently=fail_silently, use_ssl=use_ssl,
            timeout=timeout, ssl_keyfile=ssl_keyfile, ssl_certfile=ssl_certfile,
            **kwargs
        )
        # 设置更长的超时时间
        self.timeout = timeout or getattr(settings, 'EMAIL_TIMEOUT', 30)
    
    def open(self):
        """打开SMTP连接"""
        if self.connection:
            return False
        
        try:
            # 创建SSL上下文
            context = ssl.create_default_context()
            if self.use_ssl:
                self.connection = smtplib.SMTP_SSL(
                    self.host, self.port, 
                    timeout=self.timeout,
                    context=context
                )
            else:
                self.connection = smtplib.SMTP(
                    self.host, self.port, 
                    timeout=self.timeout
                )
            
            # 启用调试（仅在开发环境）
            if settings.DEBUG:
                self.connection.set_debuglevel(1)
            
            # 启用TLS
            if self.use_tls:
                self.connection.starttls(context=context)
            
            # 登录
            if self.username and self.password:
                self.connection.login(self.username, self.password)
            
            logger.info(f"SMTP连接建立成功: {self.host}:{self.port}")
            return True
            
        except Exception as e:
            logger.error(f"SMTP连接失败: {e}")
            if not self.fail_silently:
                raise
            return False
    
    def close(self):
        """关闭SMTP连接"""
        if self.connection:
            try:
                self.connection.quit()
                logger.info("SMTP连接已关闭")
            except smtplib.SMTPException as e:
                logger.warning(f"关闭SMTP连接时出现警告: {e}")
                try:
                    self.connection.close()
                except smtplib.SMTPException:
                    pass
            finally:
                self.connection = None
    
    def send_messages(self, email_messages):
        """发送邮件消息"""
        if not email_messages:
            return 0
        
        if not self.open():
            if not self.fail_silently:
                raise Exception("无法建立SMTP连接")
            return 0
        
        sent = 0
        try:
            for message in email_messages:
                sent += self._send(message)
        except Exception as e:
            logger.error(f"发送邮件时出错: {e}")
            # 关闭连接以便下次重新建立
            self.close()
            if not self.fail_silently:
                raise
        finally:
            # 发送完成后关闭连接
            self.close()
        
        return sent
    
    def _send(self, message):
        """发送单个邮件消息"""
        try:
            # 发送邮件
            sent_count = self.connection.send_message(message)
            logger.info(f"邮件发送成功，收件人数量: {sent_count}")
            return sent_count
        except smtplib.SMTPRecipientsRefused as e:
            logger.error(f"收件人被拒绝: {e}")
            raise
        except smtplib.SMTPDataError as e:
            logger.error(f"邮件数据错误: {e}")
            raise
        except smtplib.SMTPException as e:
            logger.error(f"SMTP错误: {e}")
            raise
