from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
import bcrypt
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models import User
from app.utils.response import success_response
import hashlib

router = APIRouter(prefix="/auth", tags=["认证"])

security = HTTPBearer()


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


class RegisterRequest(BaseModel):
    username: str
    email: str | None = None
    password: str
    nickname: str | None = None
    company: str | None = None


class UpdateProfileRequest(BaseModel):
    username: str | None = None
    nickname: str | None = None
    company: str | None = None
    avatar_url: str | None = None


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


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


# ========== 注册接口 ==========

@router.post("/register")
async def register(data: RegisterRequest, db: Session = Depends(get_db)):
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
    
    if len(data.new_password) < 6:
        raise HTTPException(status_code=400, detail="新密码长度至少6位")
    
    current_user.password_hash = get_password_hash(data.new_password)
    db.commit()
    
    return success_response(None, message="密码修改成功")
