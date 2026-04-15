from marshmallow import Schema, fields, validate, ValidationError


class LoginSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=50))


class VerifyCaptchaSchema(Schema):
    code = fields.Str(required=True, validate=validate.Length(min=1, max=10))


class RefreshTokenSchema(Schema):
    refresh_token = fields.Str(required=True)


class GetVerificationCodeSchema(Schema):
    category = fields.Str(required=True, validate=validate.OneOf([
        'authentication', 'login_confirmation', 'login_exception',
        'user_registration', 'change_password', 'information_change'
    ]))
    phone = fields.Str(required=True, validate=validate.Length(min=11, max=11))


class PhoneLoginSchema(Schema):
    account = fields.Str(required=True, validate=validate.Length(min=11, max=11))
    code = fields.Str(required=True, validate=validate.Length(min=6, max=6))


class WXLoginSchema(Schema):
    code = fields.Str(required=True)
    flag = fields.Str(required=True)


class ArticleSchema(Schema):
    title = fields.Str(required=True, validate=validate.Length(min=1, max=200))
    content = fields.Str(allow_none=True)
    author = fields.Str(allow_none=True, validate=validate.Length(max=100))
