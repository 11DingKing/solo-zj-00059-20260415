import logging
import random
import uuid
import os
from flask import Blueprint, jsonify, session, request, current_app, g
from datetime import datetime, timedelta
from decimal import Decimal
from marshmallow import ValidationError

from app.api.tree import Tree
from app.utils.code import ResponseCode
from app.utils.response import ResMsg
from app.utils.util import route, Redis, CaptchaTool, PhoneTool
from app.utils.auth import Auth, login_required, role_required
from app.utils.schemas import (
    LoginSchema, VerifyCaptchaSchema, RefreshTokenSchema,
    GetVerificationCodeSchema, PhoneLoginSchema, WXLoginSchema
)
from app.api.report import excel_write, word_write, pdf_write
from app.api.wx_login_or_register import get_access_code, get_wx_user_info, wx_login_or_register
from app.api.phone_login_or_register import SendSms, phone_login_or_register
from app.celery import add, flask_app_context

bp = Blueprint("test", __name__, url_prefix='/')

logger = logging.getLogger(__name__)


def validate_request(schema):
    """
    校验请求参数的装饰器
    """
    def decorator(f):
        @route(bp, *f.__route_args__, **f.__route_kwargs__)
        def wrapper(*args, **kwargs):
            res = ResMsg()
            try:
                if request.method in ['POST', 'PUT', 'PATCH']:
                    data = request.get_json(force=True) if request.is_json else {}
                else:
                    data = request.args.to_dict()
                
                validated_data = schema().load(data)
                g.validated_data = validated_data
            except ValidationError as e:
                res.update(code=ResponseCode.ValidationError, data=e.messages)
                return res.data
            return f(*args, **kwargs)
        return wrapper
    return decorator


@bp.route('/logs', methods=["GET"])
def test_logger():
    """
    测试自定义logger
    :return:
    """
    logger.info("this is info")
    logger.debug("this is debug")
    logger.warning("this is warning")
    logger.error("this is error")
    logger.critical("this is critical")
    return "ok"


@bp.route("/unifiedResponse", methods=["GET"])
def test_unified_response():
    """
    测试统一返回消息
    :return:
    """
    res = ResMsg()
    test_dict = dict(name="zhang", age=18)
    res.update(code=ResponseCode.Success, data=test_dict)
    return jsonify(res.data)


@route(bp, '/packedResponse', methods=["GET"])
def test_packed_response():
    """
    测试响应封装
    :return:
    """
    res = ResMsg()
    test_dict = dict(name="zhang", age=18)
    res.update(code=ResponseCode.Success, data=test_dict)
    return res.data


@route(bp, '/typeResponse', methods=["GET"])
def test_type_response():
    """
    测试返回不同的类型
    :return:
    """
    res = ResMsg()
    now = datetime.now()
    date = datetime.now().date()
    num = Decimal(11.11)
    test_dict = dict(now=now, date=date, num=num)
    res.update(code=ResponseCode.Success, data=test_dict)
    return res.data


@route(bp, '/testRedisWrite', methods=['GET'])
def test_redis_write():
    """
    测试redis写入
    """
    Redis.write("test_key", "test_value", 60)
    return "ok"


@route(bp, '/testRedisRead', methods=['GET'])
def test_redis_read():
    """
    测试redis获取
    """
    data = Redis.read("test_key")
    return data


@route(bp, '/testGetCaptcha', methods=["GET"])
def test_get_captcha():
    """
    获取图形验证码
    :return:
    """
    res = ResMsg()
    new_captcha = CaptchaTool()
    img, code = new_captcha.get_verify_code()
    res.update(data=img)
    session["code"] = code
    return res.data


@route(bp, '/testVerifyCaptcha', methods=["POST"])
def test_verify_captcha():
    """
    验证图形验证码
    :return:
    """
    res = ResMsg()
    try:
        obj = request.get_json(force=True)
        validated_data = VerifyCaptchaSchema().load(obj)
    except ValidationError as e:
        res.update(code=ResponseCode.ValidationError, data=e.messages)
        return res.data
    
    code = validated_data.get('code')
    s_code = session.get("code", None)
    print(code, s_code)
    if not all([code, s_code]):
        res.update(code=ResponseCode.InvalidParameter)
        return res.data
    if code != s_code:
        res.update(code=ResponseCode.VerificationCodeError)
        return res.data
    return res.data


@route(bp, '/testLogin', methods=["POST"])
def test_login():
    """
    登陆成功获取到数据获取token和刷新token
    :return:
    """
    res = ResMsg()
    try:
        obj = request.get_json(force=True)
        validated_data = LoginSchema().load(obj)
    except ValidationError as e:
        res.update(code=ResponseCode.ValidationError, data=e.messages)
        return res.data
    
    user_name = validated_data.get("name")
    
    if user_name == "admin":
        role = "admin"
    elif user_name == "qin":
        role = "normal"
    else:
        res.update(code=ResponseCode.AccountOrPassWordErr)
        return res.data
    
    access_token, refresh_token = Auth.encode_auth_token(user_id=user_name, role=role)
    
    data = {"access_token": access_token.decode("utf-8"),
            "refresh_token": refresh_token.decode("utf-8")
            }
    res.update(data=data)
    return res.data


@route(bp, '/testGetData', methods=["GET"])
@login_required
@role_required(allow_get_only=True)
def test_get_data():
    """
    测试登陆保护下获取数据
    :return:
    """
    res = ResMsg()
    name = session.get("user_name")
    user_info = getattr(g, 'user_info', {})
    data = "{}，你好！角色: {}".format(name, user_info.get('role', 'unknown'))
    res.update(data=data)
    return res.data


@route(bp, '/testRefreshToken', methods=["GET"])
def test_refresh_token():
    """
    刷新token，获取新的数据获取token
    :return:
    """
    res = ResMsg()
    try:
        validated_data = RefreshTokenSchema().load(request.args.to_dict())
    except ValidationError as e:
        res.update(code=ResponseCode.ValidationError, data=e.messages)
        return res.data
    
    refresh_token = validated_data.get("refresh_token")
    payload = Auth.decode_auth_token(refresh_token)
    if not payload:
        res.update(code=ResponseCode.PleaseSignIn)
        return res.data

    if "user_id" not in payload:
        res.update(code=ResponseCode.PleaseSignIn)
        return res.data
    
    role = payload.get('role', 'normal')
    access_token = Auth.generate_access_token(user_id=payload["user_id"], role=role)
    data = {"access_token": access_token.decode("utf-8"), "refresh_token": refresh_token}
    res.update(data=data)
    return res.data


@route(bp, '/testExcel', methods=["GET"])
@login_required
@role_required(allow_get_only=True)
def test_excel():
    """
    测试excel报表输出
    :return:
    """
    res = ResMsg()
    report_path = current_app.config.get("REPORT_PATH", "./report")
    file_name = "{}.xlsx".format(uuid.uuid4().hex)
    path = os.path.join(report_path, file_name)
    path = excel_write(path)
    path = path.lstrip(".")
    res.update(data=path)
    return res.data


@route(bp, '/testWord', methods=["GET"])
@login_required
@role_required(allow_get_only=True)
def test_word():
    """
    测试word报表输出
    :return:
    """
    res = ResMsg()
    report_path = current_app.config.get("REPORT_PATH", "./report")
    file_name = "{}.docx".format(uuid.uuid4().hex)
    path = os.path.join(report_path, file_name)
    path = word_write(path)
    path = path.lstrip(".")
    res.update(data=path)
    return res.data


@route(bp, '/testTree', methods=["GET"])
@login_required
@role_required(allow_get_only=True)
def test_tree():
    """
    测试无限层级目录树
    :return:
    """
    res = ResMsg()
    data = [
        {"id": 1, "father_id": None, "name": "01"},
        {"id": 2, "father_id": 1, "name": "0101"},
        {"id": 3, "father_id": 1, "name": "0102"},
        {"id": 4, "father_id": 1, "name": "0103"},
        {"id": 5, "father_id": 2, "name": "010101"},
        {"id": 6, "father_id": 2, "name": "010102"},
        {"id": 7, "father_id": 2, "name": "010103"},
        {"id": 8, "father_id": 3, "name": "010201"},
        {"id": 9, "father_id": 4, "name": "010301"},
        {"id": 10, "father_id": 9, "name": "01030101"},
        {"id": 11, "father_id": 9, "name": "01030102"},
    ]

    new_tree = Tree(data=data)
    data = new_tree.build_tree()
    res.update(data=data)
    return res.data


@route(bp, '/testWXLoginOrRegister', methods=["GET"])
def test_wx_login_or_register():
    """
    测试微信登陆注册
    :return:
    """
    res = ResMsg()
    try:
        validated_data = WXLoginSchema().load(request.args.to_dict())
    except ValidationError as e:
        res.update(code=ResponseCode.ValidationError, data=e.messages)
        return res.data
    
    code = validated_data.get("code")
    flag = validated_data.get("flag")
    
    access_code = get_access_code(code=code, flag=flag)
    if access_code is None:
        res.update(code=ResponseCode.WeChatAuthorizationFailure)
        return res.data
    
    wx_user_info = get_wx_user_info(access_data=access_code)
    if wx_user_info is None:
        res.update(code=ResponseCode.WeChatAuthorizationFailure)
        return res.data

    data = wx_login_or_register(wx_user_info=wx_user_info)
    if data is None:
        res.update(code=ResponseCode.Fail)
        return res.data
    res.update(data=data)
    return res.data


@route(bp, '/testGetVerificationCode', methods=["GET"])
def test_get_verification_code():
    """
    获取手机验证码
    :return:
    """
    now = datetime.now()
    res = ResMsg()
    
    try:
        validated_data = GetVerificationCodeSchema().load(request.args.to_dict())
    except ValidationError as e:
        res.update(code=ResponseCode.ValidationError, data=e.messages)
        return res.data

    category = validated_data.get("category")
    phone = validated_data.get("phone")

    re_phone = PhoneTool.check_phone(phone)
    if re_phone is None:
        res.update(code=ResponseCode.MobileNumberError)
        return res.data

    try:
        flag = Redis.hget(re_phone, 'expire_time')
        if flag is not None:
            flag = datetime.strptime(flag, '%Y-%m-%d %H:%M:%S')
            if (flag - now).total_seconds() < 60:
                res.update(code=ResponseCode.FrequentOperation)
                return res.data

        code = "".join([str(random.randint(0, 9)) for _ in range(6)])
        template_param = {"code": code}
        sms = SendSms(phone=re_phone, category=category, template_param=template_param)
        sms.send_sms()
        Redis.hset(re_phone, "code", code)
        Redis.hset(re_phone, "expire_time", (now + timedelta(minutes=1)).strftime('%Y-%m-%d %H:%M:%S'))
        Redis.expire(re_phone, 60 * 3)
        return res.data
    except Exception as e:
        logger.exception(e)
        res.update(code=ResponseCode.Fail)
        return res.data


@route(bp, '/testPhoneLoginOrRegister', methods=["POST"])
def test_phone_login_or_register():
    """
    用户验证码登录或注册
    :return:
    """
    res = ResMsg()

    try:
        obj = request.get_json(force=True)
        validated_data = PhoneLoginSchema().load(obj)
    except ValidationError as e:
        res.update(code=ResponseCode.ValidationError, data=e.messages)
        return res.data

    phone = validated_data.get('account')
    code = validated_data.get('code')
    
    flag = PhoneTool.check_phone_code(phone, code)
    if not flag:
        res.update(code=ResponseCode.InvalidOrExpired)
        return res.data

    data = phone_login_or_register(phone)

    if data is None:
        res.update(code=ResponseCode.Fail)
        return res.data
    res.update(data=data)
    return res.data


@route(bp, '/testPDF', methods=["GET"])
@login_required
@role_required(allow_get_only=True)
def test_pdf():
    """
    测试pdf报表输出
    :return:
    """
    res = ResMsg()
    report_path = current_app.config.get("REPORT_PATH", "./report")
    file_name = "{}.pdf".format(uuid.uuid4().hex)
    path = os.path.join(report_path, file_name)
    path = pdf_write(path)
    path = path.lstrip(".")
    res.update(data=path)
    return res.data


@route(bp, '/testCeleryAdd', methods=["GET"])
def test_add():
    """
    测试相加
    :return:
    """
    result = add.delay(1, 2)
    return result.get(timeout=1)


@route(bp, '/testCeleryFlaskAppContext', methods=["GET"])
def test_flask_app_context():
    """
    测试获取flask上下文
    :return:
    """
    result = flask_app_context.delay()
    return result.get(timeout=1)


@route(bp, '/testAdminOnly', methods=["POST"])
@login_required
@role_required(allow_get_only=False)
def test_admin_only():
    """
    测试仅管理员可访问的接口
    :return:
    """
    res = ResMsg()
    user_info = getattr(g, 'user_info', {})
    data = "管理员接口，当前角色: {}".format(user_info.get('role', 'unknown'))
    res.update(data=data)
    return res.data
