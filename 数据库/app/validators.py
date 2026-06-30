from __future__ import annotations


class ValidationError(ValueError):
    """用户输入或业务规则校验失败。"""


def require_non_empty(value: str, field_label: str) -> str:
    text = value.strip()
    if not text:
        raise ValidationError(f"{field_label}不能为空。")
    return text


def validate_length(value: str, *, min_len: int, max_len: int, field_label: str) -> str:
    if len(value) < min_len or len(value) > max_len:
        raise ValidationError(f"{field_label}长度需在 {min_len}～{max_len} 之间。")
    return value


def validate_username(username: str) -> str:
    u = require_non_empty(username, "用户名")
    return validate_length(u, min_len=2, max_len=64, field_label="用户名")


def validate_password_plain(password: str) -> None:
    if len(password) < 6:
        raise ValidationError("密码长度至少为 6 位。")


def validate_score_0_to_5(raw: str | float | int) -> float:
    try:
        score = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValidationError("评分必须是数字。") from exc
    if score < 0 or score > 5:
        raise ValidationError("评分必须在 0～5 之间。")
    return round(score * 2) / 2.0
