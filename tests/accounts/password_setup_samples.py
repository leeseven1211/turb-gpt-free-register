"""账号用例共用样本与替身；不执行真实远端操作。"""
import base64
import json

def matching_session(email, token="fresh-token"):
    return {"accessToken": token, "user": {"email": email, "id": "fixture-user"},
            "account": {"id": "fixture-account"}, "expires": "2099-01-01"}

def identity_token(*, email=None, user_id=None, account_id=None):
    payload = {"https://api.openai.com/profile": {"email": email},
               "https://api.openai.com/auth": {"chatgpt_user_id": user_id, "chatgpt_account_id": account_id}}
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"fixture.{encoded}.signature"
