from flask import Blueprint, request, jsonify, make_response
from flask_cors import cross_origin
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, InvitationCode
from config import CORS_ORIGINS
from datetime import datetime, timezone
import logging
import re
import secrets
import string
from utils.crypto_utils import encrypt_password, decrypt_password
from utils.operation_log import log_operation

logger = logging.getLogger(__name__)
auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST', 'OPTIONS'])
@cross_origin(origins=CORS_ORIGINS, supports_credentials=True)
def register():
    if request.method == 'OPTIONS':
        response = make_response()
        origin = request.headers.get('Origin', 'http://localhost:3001')
        response.headers.add('Access-Control-Allow-Origin', origin)
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'POST,OPTIONS')
        return response
    
    logger.info('=== 用户注册请求 ===')
    try:
        data = request.get_json()
        logger.info(f'注册用户名: {data.get("username")}')
        
        # 验证邀请码
        invitation_code = data.get('invitation_code')
        if invitation_code:
            logger.info(f'验证邀请码: {invitation_code}')
            code_obj = InvitationCode.query.filter_by(code=invitation_code).first()
            
            if not code_obj:
                return jsonify({'code': 400, 'message': '邀请码不存在', 'data': None}), 400
            
            if not code_obj.is_active:
                return jsonify({'code': 400, 'message': '邀请码已被禁用', 'data': None}), 400
            
            if code_obj.expires_at < datetime.now(timezone.utc):
                return jsonify({'code': 400, 'message': '邀请码已过期', 'data': None}), 400
            
            if code_obj.max_uses > 0 and code_obj.used_count >= code_obj.max_uses:
                return jsonify({'code': 400, 'message': '邀请码使用次数已达上限', 'data': None}), 400
            
            # 验证用户类型
            user_type = data.get('user_type', 'student')
            if user_type != code_obj.target_user_type:
                return jsonify({'code': 400, 'message': f'邀请码只能用于注册{code_obj.target_user_type}类型的账户', 'data': None}), 400
        
        if User.query.filter_by(username=data['username']).first():
            logger.warning(f'用户名已存在: {data["username"]}')
            return jsonify({'code': 1001, 'message': '用户名已存在', 'data': None}), 400
        
        email = data.get('email')
        if email and User.query.filter_by(email=email).first():
            logger.warning(f'邮箱已被注册: {email}')
            return jsonify({'code': 1002, 'message': '邮箱已被注册', 'data': None}), 400
        
        password = data['password']
        user = User(
            username=data['username'],
            password_hash=generate_password_hash(password),
            password_encrypted=encrypt_password(password),
            real_name=data['real_name'],
            email=data.get('email'),
            phone=data.get('phone'),
            user_type=data.get('user_type', 'student'),
            student_or_staff_id=data.get('student_or_staff_id')
        )
        
        db.session.add(user)
        
        # 更新邀请码使用次数
        if invitation_code and code_obj:
            code_obj.used_count += 1
            logger.info(f'邀请码使用次数更新: {code_obj.code}, 新次数: {code_obj.used_count}')
        
        db.session.commit()
        logger.info(f'用户注册成功: {user.username} (ID: {user.user_id})')

        log_operation(
            user_id=user.user_id,
            username=user.username,
            action_type='create_user',
            action_description=f'创建用户: {user.username}',
            target_type='user',
            target_id=user.user_id,
            target_name=user.username,
            detail={'user_type': user.user_type, 'real_name': user.real_name}
        )

        return jsonify({
            'code': 200,
            'message': 'success',
            'data': {
                'user_id': user.user_id,
                'username': user.username,
                'real_name': user.real_name,
                'email': user.email,
                'phone': user.phone,
                'user_type': user.user_type,
                'student_or_staff_id': user.student_or_staff_id,
                'account_status': user.account_status
            }
        }), 201
        
    except Exception as e:
        logger.error(f'用户注册异常: {str(e)}', exc_info=True)
        db.session.rollback()
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500

@auth_bp.route('/login', methods=['POST', 'OPTIONS'])
@cross_origin(origins=CORS_ORIGINS, supports_credentials=True)
def login():
    if request.method == 'OPTIONS':
        response = make_response()
        origin = request.headers.get('Origin', 'http://localhost:3001')
        response.headers.add('Access-Control-Allow-Origin', origin)
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'POST,OPTIONS')
        return response
    
    logger.info('=== 用户登录请求 ===')
    try:
        data = request.get_json()
        logger.info(f'登录用户名: {data.get("username")}')
        
        user = User.query.filter_by(username=data['username'], is_deleted=False).first()
        
        if not user or not check_password_hash(user.password_hash, data['password']):
            logger.warning(f'登录失败: 用户名或密码错误')
            return jsonify({'code': 1002, 'message': '用户名或密码错误', 'data': None}), 401
        
        if user.account_status != 'active':
            logger.warning(f'登录失败: 账户已被禁用 - {user.username}')
            return jsonify({'code': 1003, 'message': '账户已被禁用', 'data': None}), 403
        
        user.last_login_time = datetime.utcnow()
        db.session.commit()
        
        access_token = create_access_token(identity=str(user.user_id))
        logger.info(f'用户登录成功: {user.username} (ID: {user.user_id})')

        # 记录登录日志
        log_operation(
            user_id=user.user_id,
            username=user.username,
            action_type='login',
            action_description=f'用户登录系统',
            target_type='user',
            target_id=user.user_id,
            target_name=user.username,
            detail={'ip': request.headers.get('X-Forwarded-For', request.remote_addr)}
        )
        
        return jsonify({
            'code': 200,
            'message': 'success',
            'data': {
                'token': access_token,
                'user': {
                    'user_id': user.user_id,
                    'username': user.username,
                    'real_name': user.real_name,
                    'email': user.email,
                    'phone': user.phone,
                    'user_type': user.user_type,
                    'student_or_staff_id': user.student_or_staff_id,
                    'avatar_url': user.avatar_url
                }
            }
        }), 200
        
    except Exception as e:
        logger.error(f'用户登录异常: {str(e)}', exc_info=True)
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500

@auth_bp.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    logger.info('=== 获取用户列表请求 ===')
    try:
        current_user_id = get_jwt_identity()
        current_user = User.query.get(current_user_id)

        # 角色校验：仅 admin、teacher、student_admin 可查看用户列表（BUG-03 修复）
        if not current_user or current_user.user_type not in ['admin', 'teacher', 'student_admin']:
            return jsonify({'code': 403, 'message': '权限不足', 'data': None}), 403

        search = request.args.get('search', '')
        user_type = request.args.get('user_type')
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        logger.info(f'搜索参数: search={search}, user_type={user_type}, page={page}, page_size={page_size}')

        query = User.query.filter_by(is_deleted=False)
        
        if search:
            query = query.filter(
                db.or_(
                    User.username.ilike(f'%{search}%'),
                    User.real_name.ilike(f'%{search}%'),
                    User.email.ilike(f'%{search}%')
                )
            )
        
        if user_type:
            query = query.filter_by(user_type=user_type)
        
        total = query.count()
        users = query.order_by(User.created_at.desc()).paginate(page=page, per_page=page_size, error_out=False).items
        logger.info(f'查询到 {len(users)} 个用户，总共 {total} 个用户')
        
        users_data = []
        for user in users:
            users_data.append({
                'user_id': user.user_id,
                'username': user.username,
                'real_name': user.real_name,
                'email': user.email,
                'phone': user.phone,
                'user_type': user.user_type,
                'student_or_staff_id': user.student_or_staff_id,
                'account_status': user.account_status,
                'register_time': user.register_time.isoformat() if user.register_time else None,
                'avatar_url': user.avatar_url
            })
        
        logger.info('用户列表返回成功')
        return jsonify({
            'code': 200,
            'message': 'success',
            'data': {
                'total': total,
                'page': page,
                'page_size': page_size,
                'data': users_data
            }
        }), 200
        
    except Exception as e:
        logger.error(f'获取用户列表异常: {str(e)}', exc_info=True)
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500


def _generate_temp_password(length=12):
    """生成包含大写字母、小写字母和数字的随机临时密码。"""
    alphabet = string.ascii_letters + string.digits
    while True:
        password = ''.join(secrets.choice(alphabet) for _ in range(length))
        if (any(c.islower() for c in password)
                and any(c.isupper() for c in password)
                and any(c.isdigit() for c in password)):
            return password


@auth_bp.route('/users/passwords', methods=['GET'])
@jwt_required()
def get_user_passwords():
    """管理员批量查看用户密码。

    密码以可逆加密形式存储在 password_encrypted，仅在管理员主动查看时解密；
    历史账号只有单向哈希，返回 available=False，无法还原。
    """
    logger.info('=== 管理员查看用户密码请求 ===')
    try:
        current_user = User.query.get(int(get_jwt_identity()))
        if not current_user or current_user.user_type != 'admin' or current_user.is_deleted:
            logger.warning('非管理员尝试查看用户密码')
            return jsonify({'code': 403, 'message': '权限不足，仅管理员可查看用户密码', 'data': None}), 403

        users = User.query.filter_by(is_deleted=False).order_by(User.user_id.asc()).all()
        items = []
        unavailable_count = 0
        for user in users:
            password = None
            available = False
            if user.password_encrypted:
                try:
                    password = decrypt_password(user.password_encrypted)
                    available = bool(password)
                except ValueError:
                    logger.warning(f'用户密码密文无法解密: user_id={user.user_id}')
            if not available:
                unavailable_count += 1
            items.append({
                'user_id': user.user_id,
                'username': user.username,
                'real_name': user.real_name,
                'password': password,
                'available': available,
            })

        log_operation(
            user_id=current_user.user_id,
            username=current_user.username,
            action_type='view_user_passwords',
            action_description='查看用户密码',
            target_type='user',
            detail={'count': len(items), 'unavailable_count': unavailable_count}
        )

        response = jsonify({
            'code': 200,
            'message': 'success',
            'data': {
                'items': items,
                'total': len(items),
                'unavailable_count': unavailable_count,
            }
        })
        response.headers['Cache-Control'] = 'no-store'
        return response, 200

    except Exception as e:
        logger.error(f'查看用户密码异常: {str(e)}', exc_info=True)
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500


@auth_bp.route('/users/<int:user_id>/reset-password', methods=['POST'])
@jwt_required()
def reset_user_password(user_id):
    """管理员为普通用户重置密码，返回新密码并同步写入可逆加密列。"""
    logger.info(f'=== 管理员重置用户密码请求: user_id={user_id} ===')
    try:
        current_user = User.query.get(int(get_jwt_identity()))
        if not current_user or current_user.user_type != 'admin' or current_user.is_deleted:
            logger.warning('非管理员尝试重置用户密码')
            return jsonify({'code': 403, 'message': '权限不足，仅管理员可重置用户密码', 'data': None}), 403

        user = User.query.get(user_id)
        if not user or user.is_deleted:
            return jsonify({'code': 1003, 'message': '用户不存在', 'data': None}), 404

        if user.user_type == 'admin':
            return jsonify({
                'code': 403,
                'message': '不能重置管理员密码，请通过 ADMIN_PASSWORD 环境变量恢复',
                'data': None
            }), 403

        new_password = _generate_temp_password()
        user.password_hash = generate_password_hash(new_password)
        user.password_encrypted = encrypt_password(new_password)
        db.session.commit()
        logger.info(f'用户密码已重置: user_id={user_id}')

        log_operation(
            user_id=current_user.user_id,
            username=current_user.username,
            action_type='reset_user_password',
            action_description=f'重置用户密码: {user.username}',
            target_type='user',
            target_id=user.user_id,
            target_name=user.username,
            detail={'user_type': user.user_type}
        )

        response = jsonify({
            'code': 200,
            'message': '密码重置成功',
            'data': {
                'user_id': user.user_id,
                'username': user.username,
                'password': new_password,
            }
        })
        response.headers['Cache-Control'] = 'no-store'
        return response, 200

    except Exception as e:
        logger.error(f'重置用户密码异常: {str(e)}', exc_info=True)
        db.session.rollback()
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500


@auth_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    logger.info(f'=== 获取用户信息请求: user_id={user_id} ===')
    try:
        current_user_id = get_jwt_identity()
        logger.info(f'当前登录用户ID: {current_user_id}')

        if int(current_user_id) != user_id:
            logger.warning(f'权限不足: 用户{current_user_id}尝试访问用户{user_id}的信息')
            return jsonify({'code': 403, 'message': '权限不足', 'data': None}), 403
        
        user = User.query.get(user_id)
        if not user:
            logger.warning(f'用户不存在: user_id={user_id}')
            return jsonify({'code': 1003, 'message': '用户不存在', 'data': None}), 404
        
        logger.info(f'用户信息返回成功: {user.username}')
        return jsonify({
            'code': 200,
            'message': 'success',
            'data': {
                'user_id': user.user_id,
                'username': user.username,
                'real_name': user.real_name,
                'email': user.email,
                'phone': user.phone,
                'user_type': user.user_type,
                'student_or_staff_id': user.student_or_staff_id,
                'avatar_url': user.avatar_url,
                'account_status': user.account_status,
                'register_time': user.register_time.isoformat() if user.register_time else None,
                'last_login_time': user.last_login_time.isoformat() if user.last_login_time else None
            }
        }), 200
        
    except Exception as e:
        logger.error(f'获取用户信息异常: {str(e)}', exc_info=True)
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500

@auth_bp.route('/users/<int:user_id>', methods=['PUT', 'OPTIONS'])
@cross_origin(origins=CORS_ORIGINS, supports_credentials=True)
@jwt_required()
def update_user(user_id):
    if request.method == 'OPTIONS':
        response = make_response()
        origin = request.headers.get('Origin', 'http://localhost:3001')
        response.headers.add('Access-Control-Allow-Origin', origin)
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'PUT,OPTIONS')
        return response
    
    logger.info(f'=== 更新用户信息请求: user_id={user_id} ===')
    try:
        current_user_id = get_jwt_identity()
        current_user = User.query.get(current_user_id)
        
        if not current_user:
            return jsonify({'code': 401, 'message': '用户未登录', 'data': None}), 401
        
        user = User.query.get(user_id)
        if not user:
            return jsonify({'code': 1003, 'message': '用户不存在', 'data': None}), 404
        
        data = request.get_json()
        
        if current_user.user_type == 'admin':
            if 'real_name' in data:
                user.real_name = data['real_name']
            if 'email' in data:
                user.email = data['email']
            if 'phone' in data:
                user.phone = data['phone']
            if 'student_or_staff_id' in data:
                user.student_or_staff_id = data['student_or_staff_id']
            if 'user_type' in data:
                old_type = user.user_type
                user.user_type = data['user_type']
                logger.info(f'[PERM_CHANGE] User {current_user_id} changed user {user_id} role: {old_type} -> {data["user_type"]}')
            if 'account_status' in data:
                user.account_status = data['account_status']
        elif current_user_id == user_id:
            if 'real_name' in data:
                user.real_name = data['real_name']
            if 'email' in data:
                user.email = data['email']
            if 'phone' in data:
                user.phone = data['phone']
            if 'student_or_staff_id' in data:
                user.student_or_staff_id = data['student_or_staff_id']
        else:
            return jsonify({'code': 403, 'message': '权限不足', 'data': None}), 403
        
        db.session.commit()
        logger.info(f'用户信息更新成功: {user.username}')
        
        return jsonify({
            'code': 200,
            'message': 'success',
            'data': {
                'user_id': user.user_id,
                'username': user.username,
                'real_name': user.real_name,
                'email': user.email,
                'phone': user.phone,
                'user_type': user.user_type,
                'student_or_staff_id': user.student_or_staff_id,
                'account_status': user.account_status
            }
        }), 200
        
    except Exception as e:
        logger.error(f'更新用户信息异常: {str(e)}', exc_info=True)
        db.session.rollback()
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500

@auth_bp.route('/users/<int:user_id>/password', methods=['PUT', 'OPTIONS'])
@cross_origin(origins=CORS_ORIGINS, supports_credentials=True)
@jwt_required()
def change_password(user_id):
    if request.method == 'OPTIONS':
        response = make_response()
        origin = request.headers.get('Origin', 'http://localhost:3001')
        response.headers.add('Access-Control-Allow-Origin', origin)
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'PUT,OPTIONS')
        return response

    logger.info(f'=== 修改密码请求: user_id={user_id} ===')
    try:
        current_user_id = int(get_jwt_identity())

        if current_user_id != user_id:
            logger.warning(f'用户{current_user_id}尝试修改用户{user_id}的密码')
            return jsonify({'code': 403, 'message': '只能修改自己的密码', 'data': None}), 403

        user = User.query.get(user_id)
        if not user:
            return jsonify({'code': 1003, 'message': '用户不存在', 'data': None}), 404

        data = request.get_json()
        old_password = data.get('old_password', '')
        new_password = data.get('new_password', '')

        if not old_password or not new_password:
            return jsonify({'code': 400, 'message': '请提供旧密码和新密码', 'data': None}), 400

        if not check_password_hash(user.password_hash, old_password):
            logger.warning(f'用户{user_id}旧密码验证失败')
            return jsonify({'code': 403, 'message': '旧密码错误', 'data': None}), 403

        if old_password == new_password:
            return jsonify({'code': 400, 'message': '新密码不能与旧密码相同', 'data': None}), 400

        if len(new_password) < 8:
            return jsonify({'code': 400, 'message': '新密码长度不能少于8位', 'data': None}), 400

        if not re.search(r'[a-zA-Z]', new_password):
            return jsonify({'code': 400, 'message': '新密码必须包含至少一个字母', 'data': None}), 400

        if not re.search(r'\d', new_password):
            return jsonify({'code': 400, 'message': '新密码必须包含至少一个数字', 'data': None}), 400

        user.password_hash = generate_password_hash(new_password)
        user.password_encrypted = encrypt_password(new_password)
        db.session.commit()
        logger.info(f'用户{user_id}密码修改成功')

        return jsonify({
            'code': 200,
            'message': '密码修改成功',
            'data': None
        }), 200

    except Exception as e:
        logger.error(f'修改密码异常: {str(e)}', exc_info=True)
        db.session.rollback()
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500

ALLOWED_AVATAR_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}
MAX_AVATAR_SIZE = 5 * 1024 * 1024


def _extract_storage_key(avatar_url: str) -> str:
    """从头像 URL 中提取用于删除的存储键。

    对于本地存储路径（如 /uploads/avatars/1/xxx.png），
    返回 avatars/1/xxx.png（即相对于 uploads 目录的路径）。

    对于 COS URL，返回完整 URL（由 COS 删除逻辑处理）。
    """
    if '/uploads/' in (avatar_url or ''):
        return avatar_url.split('/uploads/', 1)[1]
    # COS URL 或其他情况：提取最后一段路径作为兜底
    return avatar_url.split('/')[-1] if '/' in (avatar_url or '') else (avatar_url or '')


@auth_bp.route('/avatar', methods=['GET'])
@jwt_required()
def get_avatar():
    logger.info('=== 获取用户头像请求 ===')
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)

        if not user:
            return jsonify({'code': 404, 'message': '用户不存在', 'data': None}), 404

        return jsonify({
            'code': 200,
            'message': 'success',
            'data': {
                'avatar_url': user.avatar_url
            }
        }), 200

    except Exception as e:
        logger.error(f'获取头像异常: {str(e)}', exc_info=True)
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500


@auth_bp.route('/avatar/upload', methods=['POST', 'OPTIONS'])
@cross_origin(origins=CORS_ORIGINS, supports_credentials=True)
@jwt_required()
def upload_avatar():
    if request.method == 'OPTIONS':
        response = make_response()
        origin = request.headers.get('Origin', 'http://localhost:3001')
        response.headers.add('Access-Control-Allow-Origin', origin)
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'POST,OPTIONS')
        return response

    logger.info('=== 上传头像请求 ===')
    try:
        current_user_id = get_jwt_identity()
        current_user_id_int = int(current_user_id)
        user = User.query.get(current_user_id_int)

        if not user:
            return jsonify({'code': 404, 'message': '用户不存在', 'data': None}), 404

        if 'file' not in request.files:
            return jsonify({'code': 400, 'message': '请选择图片文件', 'data': None}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({'code': 400, 'message': '请选择图片文件', 'data': None}), 400

        if '.' not in file.filename:
            return jsonify({'code': 400, 'message': '文件需要包含扩展名', 'data': None}), 400

        file_ext = file.filename.rsplit('.', 1)[1].lower()
        if file_ext not in ALLOWED_AVATAR_EXTENSIONS:
            return jsonify({'code': 400, 'message': '仅支持 JPG、PNG、WEBP 格式的图片', 'data': None}), 400

        file_bytes = file.read()
        if len(file_bytes) > MAX_AVATAR_SIZE:
            return jsonify({'code': 400, 'message': '图片大小不能超过 5MB', 'data': None}), 400

        content_type_map = {
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'png': 'image/png',
            'webp': 'image/webp'
        }
        content_type = content_type_map.get(file_ext, 'image/jpeg')

        import hashlib
        file_md5 = hashlib.md5(file_bytes).hexdigest()

        from utils.storage import storage_manager

        if storage_manager.is_available():
            if user.avatar_url:
                old_key = _extract_storage_key(user.avatar_url)
                try:
                    storage_manager.delete_file(old_key)
                    logger.info(f'已删除旧头像: {old_key}')
                except Exception as del_err:
                    logger.warning(f'删除旧头像失败（可能不存在）: {str(del_err)}')

            result = storage_manager.upload_avatar(current_user_id_int, file_bytes, content_type)
            user.avatar_url = result['avatar_url']
            db.session.commit()

            logger.info(f'头像上传成功: user_id={current_user_id_int}')

            return jsonify({
                'code': 200,
                'message': '头像上传成功',
                'data': {
                    'avatar_url': result['avatar_url'],
                    'file_md5': file_md5
                }
            }), 200

        else:
            import os
            uploads_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'uploads', 'avatars')
            if not os.path.exists(uploads_dir):
                os.makedirs(uploads_dir)

            import uuid as uuid_lib
            local_filename = f"{current_user_id_int}_{uuid_lib.uuid4().hex[:8]}.{file_ext}"
            local_path = os.path.join(uploads_dir, local_filename)

            with open(local_path, 'wb') as f:
                f.write(file_bytes)

            avatar_url = f'/uploads/avatars/{local_filename}'
            user.avatar_url = avatar_url
            db.session.commit()

            logger.info(f'头像保存到本地成功: {avatar_url}')

            return jsonify({
                'code': 200,
                'message': '头像上传成功',
                'data': {
                    'avatar_url': avatar_url,
                    'file_md5': file_md5
                }
            }), 200

    except Exception as e:
        logger.error(f'头像上传异常: {str(e)}', exc_info=True)
        db.session.rollback()
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500


@auth_bp.route('/avatar', methods=['DELETE', 'OPTIONS'])
@cross_origin(origins=CORS_ORIGINS, supports_credentials=True)
@jwt_required()
def delete_avatar():
    if request.method == 'OPTIONS':
        response = make_response()
        origin = request.headers.get('Origin', 'http://localhost:3001')
        response.headers.add('Access-Control-Allow-Origin', origin)
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'DELETE,OPTIONS')
        return response

    logger.info('=== 删除头像请求 ===')
    try:
        current_user_id = get_jwt_identity()
        current_user_id_int = int(current_user_id)
        user = User.query.get(current_user_id_int)

        if not user:
            return jsonify({'code': 404, 'message': '用户不存在', 'data': None}), 404

        if user.avatar_url:
            from utils.storage import storage_manager
            old_key = _extract_storage_key(user.avatar_url)
            try:
                storage_manager.delete_file(old_key)
                logger.info(f'头像文件已删除: {old_key}')
            except Exception as del_err:
                logger.warning(f'删除头像文件失败: {str(del_err)}')

            user.avatar_url = None
            db.session.commit()
            logger.info(f'头像已删除: user_id={current_user_id_int}')

        return jsonify({
            'code': 200,
            'message': '头像已删除',
            'data': None
        }), 200

    except Exception as e:
        logger.error(f'删除头像异常: {str(e)}', exc_info=True)
        db.session.rollback()
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500


@auth_bp.route('/users/<int:user_id>', methods=['DELETE', 'OPTIONS'])
@cross_origin(origins=CORS_ORIGINS, supports_credentials=True)
@jwt_required()
def delete_user(user_id):
    if request.method == 'OPTIONS':
        response = make_response()
        origin = request.headers.get('Origin', 'http://localhost:3001')
        response.headers.add('Access-Control-Allow-Origin', origin)
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'DELETE,OPTIONS')
        return response
    
    logger.info(f'=== 删除用户请求: user_id={user_id} ===')
    try:
        current_user_id = get_jwt_identity()
        current_user = User.query.get(current_user_id)
        
        if not current_user or current_user.user_type != 'admin':
            return jsonify({'code': 403, 'message': '权限不足', 'data': None}), 403
        
        user = User.query.get(user_id)
        if not user:
            return jsonify({'code': 1003, 'message': '用户不存在', 'data': None}), 404
        
        if user.user_type == 'admin':
            return jsonify({'code': 403, 'message': '不能删除管理员账户', 'data': None}), 403
        
        user.is_deleted = True
        db.session.commit()
        logger.info(f'用户删除成功: {user.username}')
        
        return jsonify({
            'code': 200,
            'message': 'success',
            'data': None
        }), 200
        
    except Exception as e:
        logger.error(f'删除用户异常: {str(e)}', exc_info=True)
        db.session.rollback()
        return jsonify({'code': 500, 'message': str(e), 'data': None}), 500
