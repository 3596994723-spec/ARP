from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from jose import JWTError, jwt
import bcrypt
import re
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models import User
from app.utils.response import success_response
from app.services.captcha_service import get_captcha_service
import hashlib
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["认证"])

security = HTTPBearer()


def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    校验密码强度
    
    Args:
        password: 密码
        
    Returns:
        (是否通过, 错误信息)
    """
    if len(password) < 8:
        return False, "密码长度不能少于8位"
    
    if not re.search(r'[A-Za-z]', password):
        return False, "密码必须包含字母"
    
    if not re.search(r'[0-9]', password):
        return False, "密码必须包含数字"
    
    if not re.search(r'[!@#$%^&*()_+\-=\[\]{}|;:\'",./<>?]', password):
        return False, "密码必须包含至少一个特殊字符（如!@#$%^&*等）"
    
    if len(password) > 128:
        return False, "密码长度不能超过128位"
    
    return True, ""


def verify_password(plain_password: str, hashed_password: str) -> tuple[bool, bool]:
    """
    验证密码
    返回: (是否验证通过, 是否需要升级哈希)
    """
    if hashed_password.startswith("$2b$") or hashed_password.startswith("$2a$"):
        try:
            is_valid = bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
            return is_valid, False
        except Exception:
            return False, False
    else:
        old_hash = hashlib.sha256(plain_password.encode()).hexdigest()
        is_valid = old_hash == hashed_password
        return is_valid, is_valid


def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": datetime.utcnow()})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt


# ========== 请求模型 ==========

class LoginRequest(BaseModel):
    email: str | None = None
    username: str | None = None
    password: str
    captcha_id: str | None = None
    captcha_code: str | None = None


class RegisterRequest(BaseModel):
    username: str
    email: str | None = None
    password: str
    nickname: str | None = None
    company: str | None = None
    captcha_id: str
    captcha_code: str
    agreed_terms: bool = False


class UpdateProfileRequest(BaseModel):
    username: str | None = None
    nickname: str | None = None
    company: str | None = None
    avatar_url: str | None = None


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str
    captcha_id: str | None = None
    captcha_code: str | None = None


# ========== 辅助函数 ==========

def user_to_dict(user: User) -> dict:
    """将 User 模型序列化为字典（统一返回格式）"""
    return {
        "id": user.id,
        "username": user.username,
        "nickname": user.nickname or user.username,
        "email": user.email or "",
        "company": user.company or "",
        "role": user.role or "user",
        "avatar_url": user.avatar_url,
        "is_active": user.is_active,
        "onboarding_completed": user.onboarding_completed if hasattr(user, 'onboarding_completed') else False,
        "onboarding_step": user.onboarding_step if hasattr(user, 'onboarding_step') else 0,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "created_at": user.created_at.isoformat() if user.created_at else "",
    }


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """鉴权依赖：从 Authorization header 解析JWT token并返回当前用户"""
    token = credentials.credentials
    credentials_exception = HTTPException(
        status_code=401,
        detail="无效的认证令牌",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        user_id_str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        raise credentials_exception
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if user is None:
        raise credentials_exception
    return user


# ========== 验证码接口 ==========

@router.get("/captcha")
async def get_captcha(request: Request):
    """
    获取图形验证码
    
    返回验证码图片和验证码ID，注册和登录失败时需要验证码。
    """
    # 获取客户端IP
    client_ip = request.client.host if request.client else "unknown"
    
    try:
        captcha_service = get_captcha_service()
        captcha_id, image_bytes, _ = captcha_service.create_captcha(client_ip)
        
        # 判断是否是SVG
        if image_bytes.startswith(b'<?xml') or image_bytes.startswith(b'<svg'):
            media_type = "image/svg+xml"
        else:
            media_type = "image/png"
        
        # 返回图片和验证码ID（通过自定义header返回ID）
        headers = {
            "X-Captcha-Id": captcha_id,
            "Access-Control-Expose-Headers": "X-Captcha-Id"
        }
        
        return StreamingResponse(
            iter([image_bytes]),
            media_type=media_type,
            headers=headers
        )
    except RuntimeError as e:
        raise HTTPException(status_code=429, detail=str(e))
    except Exception as e:
        logger.error(f"[Auth] 生成验证码失败: {e}")
        raise HTTPException(status_code=500, detail="验证码生成失败")


# ========== 注册接口 ==========

@router.post("/register")
async def register(data: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    # 校验用户协议
    if not data.agreed_terms:
        raise HTTPException(status_code=400, detail="请阅读并同意用户协议和隐私政策")
    
    # 校验验证码
    client_ip = request.client.host if request.client else "unknown"
    captcha_service = get_captcha_service()
    valid, msg = captcha_service.verify_captcha(data.captcha_id, data.captcha_code, client_ip)
    if not valid:
        raise HTTPException(status_code=400, detail=msg)
    
    # 校验密码强度
    valid_pwd, pwd_msg = validate_password_strength(data.password)
    if not valid_pwd:
        raise HTTPException(status_code=400, detail=pwd_msg)
    
    # 校验用户名
    if len(data.username) < 3 or len(data.username) > 50:
        raise HTTPException(status_code=400, detail="用户名长度应在3-50个字符之间")
    if not re.match(r'^[a-zA-Z0-9_]+$', data.username):
        raise HTTPException(status_code=400, detail="用户名只能包含字母、数字和下划线")
    
    existing = db.query(User).filter(User.username == data.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="用户名已存在")
    
    if data.email:
        existing_email = db.query(User).filter(User.email == data.email).first()
        if existing_email:
            raise HTTPException(status_code=400, detail="邮箱已被注册")
    
    password_hash = get_password_hash(data.password)
    
    user = User(
        username=data.username,
        password_hash=password_hash,
        nickname=data.nickname or data.username,
        email=data.email,
        company=data.company,
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    access_token = create_access_token(data={"sub": str(user.id)})
    
    return success_response({
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_to_dict(user)
    }, message="注册成功")


# ========== 登录接口 ==========

@router.post("/login")
async def login(data: LoginRequest, db: Session = Depends(get_db)):
    username = data.username or data.email
    
    user = None
    if username:
        user = db.query(User).filter(User.username == username).first()
        if not user and data.email:
            user = db.query(User).filter(User.email == username).first()
    
    if not user:
        if data.email and not data.username:
            base_username = data.email.split("@")[0]
            username = base_username
            counter = 1
            while db.query(User).filter(User.username == username).first():
                username = f"{base_username}{counter}"
                counter += 1
            password_hash = get_password_hash(data.password)
            user = User(
                username=username,
                password_hash=password_hash,
                nickname=data.email.split("@")[0],
                email=data.email,
                role="user",
                is_active=True
            )
        elif data.username:
            if db.query(User).filter(User.username == data.username).first():
                raise HTTPException(status_code=400, detail="用户名或密码错误")
            password_hash = get_password_hash(data.password)
            user = User(
                username=data.username,
                password_hash=password_hash,
                nickname=data.username,
                role="user",
                is_active=True
            )
        else:
            raise HTTPException(status_code=400, detail="请输入用户名或邮箱")
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        is_valid, needs_upgrade = verify_password(data.password, user.password_hash)
        if not is_valid:
            raise HTTPException(status_code=400, detail="用户名或密码错误")
        if needs_upgrade:
            user.password_hash = get_password_hash(data.password)
            db.commit()
    
    user.last_login_at = datetime.now()
    db.commit()
    db.refresh(user)
    
    access_token = create_access_token(data={"sub": str(user.id)})
    
    return success_response({
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_to_dict(user)
    }, message="登录成功")


# ========== 获取当前用户信息 ==========

@router.get("/me")
async def get_profile(current_user: User = Depends(get_current_user)):
    return success_response(user_to_dict(current_user), message="获取成功")


# ========== 更新用户资料 ==========

@router.put("/profile")
async def update_profile(
    data: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if data.username and data.username != current_user.username:
        existing = db.query(User).filter(User.username == data.username, User.id != current_user.id).first()
        if existing:
            raise HTTPException(status_code=400, detail="用户名已被使用")
        current_user.username = data.username
    
    if data.nickname is not None:
        current_user.nickname = data.nickname
    
    if data.company is not None:
        current_user.company = data.company
    
    if data.avatar_url is not None:
        current_user.avatar_url = data.avatar_url
    
    db.commit()
    db.refresh(current_user)
    
    return success_response(user_to_dict(current_user), message="资料更新成功")


# ========== 修改密码 ==========

@router.put("/password")
async def change_password(
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    is_valid, needs_upgrade = verify_password(data.old_password, current_user.password_hash)
    if not is_valid:
        raise HTTPException(status_code=400, detail="原密码错误")
    
    # 校验新密码强度
    valid_pwd, pwd_msg = validate_password_strength(data.new_password)
    if not valid_pwd:
        raise HTTPException(status_code=400, detail=pwd_msg)
    
    current_user.password_hash = get_password_hash(data.new_password)
    db.commit()
    
    return success_response(None, message="密码修改成功")


# ========== 忘记密码 ==========

@router.post("/forgot-password")
async def forgot_password(
    data: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    忘记密码 - 发送重置邮件
    
    为了安全，无论邮箱是否存在，都返回成功提示。
    开发环境下直接返回重置token（便于测试）。
    """
    client_ip = request.client.host if request.client else "unknown"
    
    # 查找用户
    user = db.query(User).filter(User.email == data.email).first()
    
    if user:
        # 生成重置token（JWT，有效期1小时）
        reset_token = create_access_token(
            data={"sub": str(user.id), "type": "password_reset"},
            expires_delta=timedelta(hours=1)
        )
        
        # 开发环境：直接返回token（生产环境应该发送邮件）
        logger.info(f"[Auth] 密码重置请求: email={data.email}, ip={client_ip}")
        
        if settings.ENV == "development":
            # 开发环境直接返回token
            return success_response({
                "reset_token": reset_token,
                "message": "开发环境：重置token已生成（生产环境将发送到邮箱）"
            }, message="重置链接已发送到您的邮箱")
    
    # 无论是否找到用户，都返回相同提示（防止邮箱枚举）
    return success_response(None, message="重置链接已发送到您的邮箱，请注意查收")


# ========== 重置密码 ==========

@router.post("/reset-password")
async def reset_password(
    data: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    重置密码
    
    使用忘记密码返回的token来设置新密码。
    """
    client_ip = request.client.host if request.client else "unknown"
    
    # 验证token
    try:
        payload = jwt.decode(data.token, settings.SECRET_KEY, algorithms=["HS256"])
        token_type = payload.get("type")
        user_id_str = payload.get("sub")
        
        if token_type != "password_reset" or not user_id_str:
            raise HTTPException(status_code=400, detail="无效的重置链接")
        
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        raise HTTPException(status_code=400, detail="重置链接无效或已过期")
    
    # 查找用户
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=400, detail="用户不存在")
    
    # 校验新密码强度
    valid_pwd, pwd_msg = validate_password_strength(data.new_password)
    if not valid_pwd:
        raise HTTPException(status_code=400, detail=pwd_msg)
    
    # 更新密码
    user.password_hash = get_password_hash(data.new_password)
    db.commit()
    
    logger.info(f"[Auth] 密码重置成功: user_id={user_id}, ip={client_ip}")
    
    return success_response(None, message="密码重置成功，请使用新密码登录")


# ========== 新用户引导 ==========

@router.post("/onboarding/complete")
async def complete_onboarding(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """标记新用户引导已完成"""
    current_user.onboarding_completed = True
    db.commit()
    db.refresh(current_user)
    return success_response(user_to_dict(current_user), message="引导已完成")


@router.put("/onboarding/step")
async def update_onboarding_step(step: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """更新当前用户的引导步骤"""
    current_user.onboarding_step = step
    db.commit()
    db.refresh(current_user)
    return success_response(user_to_dict(current_user))
