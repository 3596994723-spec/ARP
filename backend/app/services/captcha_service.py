"""
验证码服务

提供图形验证码生成和校验功能，防止机器人恶意注册和登录。
"""
import random
import string
import io
import time
import logging
from typing import Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class CaptchaCode:
    """验证码数据"""
    code: str
    created_at: float
    expires_at: float
    used: bool = False


class CaptchaService:
    """
    验证码服务
    
    功能：
    1. 生成图形验证码（使用Pillow）
    2. 验证码存储和过期管理
    3. 验证码校验
    4. IP频率限制
    """
    
    def __init__(self):
        # 内存存储：captcha_id -> CaptchaCode
        self._captchas: dict[str, CaptchaCode] = {}
        # IP请求计数：ip -> [(timestamp列表
        self._ip_requests: dict[str, list[float]] = {}
        # 验证码有效期（秒）
        self.expire_seconds = 300  # 5分钟
        # 同一IP每分钟最大请求数
        self.max_per_minute = 10
        # 验证码长度
        self.code_length = 4
        # 字符集（去掉容易混淆的字符）
        self.characters = string.ascii_uppercase + string.digits
        self.characters = self.characters.replace('O', '').replace('0', '')
        self.characters = self.characters.replace('I', '').replace('1', '')
        self.characters = self.characters.replace('L', '')
    
    def generate_id(self) -> str:
        """生成验证码ID"""
        import uuid
        return uuid.uuid4().hex
    
    def generate_code(self) -> str:
        """生成随机验证码字符串"""
        return ''.join(random.choices(self.characters, k=self.code_length))
    
    def _clean_expired(self):
        """清理过期验证码"""
        now = time.time()
        expired_ids = [
            cid for cid, c in self._captchas.items()
            if c.expires_at < now or c.used
        ]
        for cid in expired_ids:
            del self._captchas[cid]
        
        # 清理IP计数
        for ip in list(self._ip_requests.keys()):
            self._ip_requests[ip] = [
                t for t in self._ip_requests[ip]
                if now - t < 60
            ]
            if not self._ip_requests[ip]:
                del self._ip_requests[ip]
    
    def _check_rate_limit(self, ip: str) -> bool:
        """检查IP频率限制"""
        now = time.time()
        # 清理旧记录
        self._ip_requests[ip] = [
            t for t in self._ip_requests.get(ip, [])
            if now - t < 60
        ]
        
        if len(self._ip_requests[ip]) >= self.max_per_minute:
            return False
        
        self._ip_requests[ip].append(now)
        return True
    
    def create_captcha(self, ip: str = "unknown") -> Tuple[str, bytes, str]:
        """
        创建验证码
        
        Args:
            ip: 请求IP，用于频率限制
            
        Returns:
            (captcha_id, image_bytes, code)
            captcha_id: 验证码ID
            image_bytes: 图片二进制数据
            code: 验证码文本（仅用于测试，生产环境不应返回）
            
        Raises:
            RuntimeError: 频率超限
        """
        # 清理过期数据
        self._clean_expired()
        
        # 频率限制检查
        if not self._check_rate_limit(ip):
            raise RuntimeError("请求过于频繁，请稍后再试")
        
        # 生成验证码
        captcha_id = self.generate_id()
        code = self.generate_code()
        now = time.time()
        
        # 存储验证码
        self._captchas[captcha_id] = CaptchaCode(
            code=code,
            created_at=now,
            expires_at=now + self.expire_seconds
        )
        
        # 生成图片
        try:
            image_bytes = self._generate_image(code)
        except Exception as e:
            logger.warning(f"[Captcha] 图片生成失败，使用备用方案: {e}")
            # 备用：生成简单的SVG
            image_bytes = self._generate_svg(code)
        
        logger.debug(f"[Captcha] 生成验证码: {captcha_id}, code={code}")
        return captcha_id, image_bytes, code
    
    def _generate_image(self, code: str) -> bytes:
        """
        使用Pillow生成验证码图片
        
        Args:
            code: 验证码文本
            
        Returns:
            图片二进制数据（PNG格式）
        """
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            raise ImportError("Pillow not installed")
        
        # 图片尺寸
        width, height = 120, 40
        
        # 创建图片
        img = Image.new('RGB', (width, height), color=(255, 255, 255))
        draw = ImageDraw.Draw(img)
        
        # 背景干扰点
        for _ in range(50):
            x = random.randint(0, width)
            y = random.randint(0, height)
            color = (random.randint(200, 255), random.randint(200, 255), random.randint(200, 255))
            draw.point((x, y), fill=color)
        
        # 干扰线
        for _ in range(3):
            x1 = random.randint(0, width)
            y1 = random.randint(0, height)
            x2 = random.randint(0, width)
            y2 = random.randint(0, height)
            color = (random.randint(100, 200), random.randint(100, 200), random.randint(100, 200))
            draw.line([(x1, y1), (x2, y2)], fill=color, width=1)
        
        # 绘制文字
        try:
            font = ImageFont.truetype("arial.ttf", 24)
        except (OSError, IOError):
            font = ImageFont.load_default()
        
        x_offset = 10
        for i, char in enumerate(code):
            y = random.randint(5, 10)
            color = (random.randint(0, 100), random.randint(0, 100), random.randint(0, 100))
            draw.text((x_offset + i * 25, y), char, font=font, fill=color)
        
        # 保存到内存
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        return buf.getvalue()
    
    def _generate_svg(self, code: str) -> bytes:
        """
        备用方案：生成SVG格式的验证码
        
        当Pillow不可用时使用。
        """
        width, height = 120, 40
        colors = ['#667eea', '#764ba2', '#f093fb', '#4facfe', '#43e97b', '#fa709a']
        
        svg_chars = []
        for i, char in enumerate(code):
            x = 15 + i * 25
            y = random.randint(25, 32)
            rotate = random.randint(-15, 15)
            color = random.choice(colors)
            svg_chars.append(
                f'<text x="{x}" y="{y}" fill="{color}" font-size="22" '
                f'font-weight="bold" transform="rotate({rotate} {x} {y})" '
                f'font-family="Arial, sans-serif">{char}</text>'
            )
        
        # 干扰线
        lines = []
        for _ in range(3):
            x1 = random.randint(0, width)
            y1 = random.randint(0, height)
            x2 = random.randint(0, width)
            y2 = random.randint(0, height)
            color = random.choice(colors)
            lines.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1" opacity="0.5"/>')
        
        svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" fill="#f8fafc"/>
  {''.join(lines)}
  {''.join(svg_chars)}
</svg>'''
        
        return svg.encode('utf-8')
    
    def verify_captcha(self, captcha_id: str, code: str, ip: str = "unknown") -> Tuple[bool, str]:
        """
        校验验证码
        
        Args:
            captcha_id: 验证码ID
            code: 用户输入的验证码
            ip: 请求IP
            
        Returns:
            (是否通过, 错误信息)
        """
        # 清理过期数据
        self._clean_expired()
        
        # 查找验证码
        captcha = self._captchas.get(captcha_id)
        if not captcha:
            return False, "验证码不存在或已过期"
        
        if captcha.used:
            return False, "验证码已使用"
        
        if captcha.expires_at < time.time():
            del self._captchas[captcha_id]
            return False, "验证码已过期"
        
        # 不区分大小写比较
        if code.upper() != captcha.code.upper():
            return False, "验证码错误"
        
        # 标记为已使用
        captcha.used = True
        logger.debug(f"[Captcha] 验证码校验通过: {captcha_id}")
        return True, ""
    
    def cleanup(self):
        """清理所有数据"""
        self._captchas.clear()
        self._ip_requests.clear()


# 全局单例
_captcha_service = None


def get_captcha_service() -> CaptchaService:
    """获取验证码服务单例"""
    global _captcha_service
    if _captcha_service is None:
        _captcha_service = CaptchaService()
    return _captcha_service
