import jwt
from datetime import datetime, timedelta
from flask import current_app, request, session, g
from functools import wraps
from app.utils.code import ResponseCode
from app.utils.util import ResMsg


class Auth(object):
    key = 'super-man$&123das%qzq'

    @classmethod
    def generate_access_token(cls, user_id, role='normal', algorithm: str = 'HS256', exp: float = 2):
        """
        生成access_token
        :param user_id:自定义部分
        :param role: 用户角色
        :param algorithm:加密算法
        :param exp:过期时间
        :return:
        """

        key = current_app.config.get('SECRET_KEY', cls.key)
        now = datetime.utcnow()
        exp_datetime = now + timedelta(hours=exp)
        access_payload = {
            'exp': exp_datetime,
            'flag': 0,
            'iat': now,
            'iss': 'qin',
            'user_id': user_id,
            'role': role
        }
        access_token = jwt.encode(access_payload, key, algorithm=algorithm)
        return access_token

    @classmethod
    def generate_refresh_token(cls, user_id, role='normal', algorithm: str = 'HS256', fresh: float = 30):
        """
        生成refresh_token

        :param user_id:自定义部分
        :param role: 用户角色
        :param algorithm:加密算法
        :param fresh:过期时间
        :return:
        """
        key = current_app.config.get('SECRET_KEY', cls.key)

        now = datetime.utcnow()
        exp_datetime = now + timedelta(days=fresh)
        refresh_payload = {
            'exp': exp_datetime,
            'flag': 1,
            'iat': now,
            'iss': 'qin',
            'user_id': user_id,
            'role': role
        }

        refresh_token = jwt.encode(refresh_payload, key, algorithm=algorithm)
        return refresh_token

    @classmethod
    def encode_auth_token(cls, user_id: str,
                          role: str = 'normal',
                          exp: float = 2,
                          fresh: float = 30,
                          algorithm: str = 'HS256') -> [str, str]:
        """
        :param user_id: 用户ID
        :param role: 用户角色
        :param exp: access_token过期时间
        :param fresh:  refresh_token过期时间,刷新access_token使用
        :param algorithm: 加密算法
        :return:
        """
        access_token = cls.generate_access_token(user_id, role, algorithm, exp)
        refresh_token = cls.generate_refresh_token(user_id, role, algorithm, fresh)
        return access_token, refresh_token

    @classmethod
    def decode_auth_token(cls, token: str):
        """
        验证token
        :param token:
        :return:
        """
        key = current_app.config.get('SECRET_KEY', cls.key)

        try:
            payload = jwt.decode(token, key=key, algorithms=['HS256'])

        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError, jwt.InvalidSignatureError):
            return None
        else:
            return payload

    def identify(self, auth_header):
        """
        用户鉴权
        :return: dict or False
        """
        if auth_header:
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]
            else:
                token = auth_header

            payload = self.decode_auth_token(token)
            if payload is None:
                return False
            if "user_id" in payload and "flag" in payload:
                if payload["flag"] == 1:
                    return False
                elif payload["flag"] == 0:
                    return {
                        'user_id': payload["user_id"],
                        'role': payload.get('role', 'normal')
                    }
                else:
                    return False
            else:
                return False
        else:
            return False


def login_required(f):
    """
    登陆保护，验证用户是否登陆
    :param f:
    :return:
    """

    @wraps(f)
    def wrapper(*args, **kwargs):
        res = ResMsg()
        token = request.headers.get("Authorization", default=None)
        if not token:
            res.update(code=ResponseCode.PleaseSignIn)
            return res.data

        auth = Auth()
        user_info = auth.identify(token)
        if not user_info:
            res.update(code=ResponseCode.PleaseSignIn)
            return res.data

        session["user_name"] = user_info['user_id']
        g.user_info = user_info
        return f(*args, **kwargs)

    return wrapper


def role_required(allow_get_only=False):
    """
    角色权限校验装饰器
    :param allow_get_only: 是否只允许 GET 请求（normal 用户只能访问 GET 接口）
    :return:
    """
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            res = ResMsg()
            user_info = getattr(g, 'user_info', None)
            
            if not user_info:
                res.update(code=ResponseCode.PleaseSignIn)
                return res.data
            
            role = user_info.get('role', 'normal')
            
            if role == 'admin':
                return f(*args, **kwargs)
            
            if role == 'normal':
                if allow_get_only and request.method == 'GET':
                    return f(*args, **kwargs)
                elif not allow_get_only:
                    return f(*args, **kwargs)
                else:
                    res.update(code=ResponseCode.AccessDenied)
                    return res.data
            
            res.update(code=ResponseCode.AccessDenied)
            return res.data
        
        return wrapper
    return decorator
