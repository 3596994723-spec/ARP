from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.utils.response import success_response

router = APIRouter(prefix="/auth", tags=["认证"])

security = HTTPBearer()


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
    """鉴权依赖：从 Authorization header 解析 token 并返回当前用户"""
    token = credentials.credentials
    # 解析 demo token（格式：demo_token_{user_id}）
    if not token.startswith("demo_token_"):
        raise HTTPException(status_code=401, detail="无效的认证令牌")
    try:
        user_id = int(token.replace("demo_token_", ""))
    except (ValueError, IndexError):
        raise HTTPException(status_code=401, detail="无效的认证令牌")
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在或已禁用")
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
    
    import hashlib
    password_hash = hashlib.sha256(data.password.encode()).hexdigest()
    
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
    
    return success_response({
        "user": user_to_dict(user),
        "token": f"demo_token_{user.id}"
    }, message="注册成功")


# ========== 登录接口 ==========

@router.post("/login")
async def login(data: LoginRequest, db: Session = Depends(get_db)):
    import hashlib
    password_hash = hashlib.sha256(data.password.encode()).hexdigest()
    
    username = data.username or data.email
    
    user = db.query(User).filter(User.username == username, User.password_hash == password_hash).first()
    if not user:
        user = db.query(User).filter(User.email == username, User.password_hash == password_hash).first()
    
    if not user:
        if data.email and not data.username:
            base_username = data.email.split("@")[0]
            username = base_username
            counter = 1
            while db.query(User).filter(User.username == username).first():
                username = f"{base_username}{counter}"
                counter += 1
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
    
    # 更新最后登录时间
    user.last_login_at = datetime.now()
    db.commit()
    db.refresh(user)
    
    return success_response({
        "user": user_to_dict(user),
        "token": f"demo_token_{user.id}"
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
    # 校验用户名唯一性（排除当前用户）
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
    import hashlib
    
    # 校验旧密码
    old_password_hash = hashlib.sha256(data.old_password.encode()).hexdigest()
    if old_password_hash != current_user.password_hash:
        raise HTTPException(status_code=400, detail="原密码错误")
    
    # 校验新密码长度
    if len(data.new_password) < 6:
        raise HTTPException(status_code=400, detail="新密码长度至少6位")
    
    # 更新密码
    new_password_hash = hashlib.sha256(data.new_password.encode()).hexdigest()
    current_user.password_hash = new_password_hash
    db.commit()
    
    return success_response(None, message="密码修改成功")
