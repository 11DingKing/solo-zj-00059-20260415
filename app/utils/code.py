class ResponseCode(object):
    Success = 0
    Fail = -1
    NoResourceFound = 40001
    InvalidParameter = 40002
    AccountOrPassWordErr = 40003
    VerificationCodeError = 40004
    PleaseSignIn = 40005
    WeChatAuthorizationFailure = 40006
    InvalidOrExpired = 40007
    MobileNumberError = 40008
    FrequentOperation = 40009
    AccessDenied = 40010
    ValidationError = 40011


class ResponseMessage(object):
    Success = "成功"
    Fail = "失败"
    NoResourceFound = "未找到资源"
    InvalidParameter = "参数无效"
    AccountOrPassWordErr = "账户或密码错误"
    VerificationCodeError = "验证码错误"
    PleaseSignIn = "请登陆"
    AccessDenied = "无权限访问"
    ValidationError = "参数校验失败"
