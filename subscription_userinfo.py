import re
import os
from datetime import datetime

import httpx


product_id = "66666"
username = "账号"
password = "密码"


def save_cookie(cookie: str):
    with open("cookie", "w", encoding="utf8") as f:
        f.write(cookie)


def load_cookie() -> str:
    if not os.path.exists("cookie"):
        return ""
    with open("cookie", "r", encoding="utf8") as f:
        return f.read().strip()


def should_login():
    cookie = load_cookie()
    if not cookie:
        return True
    url = "https://www.akkocloud.com/clientarea.php?action=services"
    headers = {"Cookie": f"WHMCSy551iLvnhYt7={cookie}"}
    response = httpx.get(url, headers=headers)
    return "用户登录" in response.text


def get_cookie():
    if not should_login():
        return load_cookie()
    login_url = "https://www.akkocloud.com/dologin.php"
    data = {
        "username": username,
        "password": password
    }
    response = httpx.post(login_url, data=data)
    cookie = response.cookies.get("WHMCSy551iLvnhYt7")
    save_cookie(cookie)
    return cookie


def get_expire_date(html: str) -> int | None:
    """从 HTML 中提取"下次付款日期"并转为时间戳"""
    # 去掉所有 HTML 标签并合并空白，在纯文本中匹配
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).strip()
    m = re.search(r"下次付款日期[\s：:]*(\d{4}[-/]\d{1,2}[-/]\d{1,2})", text)
    if not m:
        return None
    date_str = m.group(1).replace("/", "-")
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return int(dt.timestamp())
    except ValueError:
        return None


def get_traffic(html: str) -> dict | None:
    """从 HTML 中提取流量统计：已用、总量，返回数值（字节）"""
    # 去掉所有 HTML 标签并合并空白，在纯文本中匹配
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).strip()
    # text 中会出现: "...流量统计 ... 13.42 GB 已用 ... 500 GB 总量 ..."
    used_match = re.search(r"流量统计.*?([\d.]+)\s*(MB|GB)\s*已用", text)
    total_match = re.search(r"流量统计.*?([\d.]+)\s*(MB|GB)\s*总量", text)

    if not used_match or not total_match:
        return None

    def to_bytes(value: str, unit: str) -> int:
        multiplier = 1024 ** 3 if unit == "GB" else 1024 ** 2
        return int(float(value) * multiplier)

    return {
        "used": to_bytes(used_match.group(1), used_match.group(2)),
        "total": to_bytes(total_match.group(1), total_match.group(2)),
    }


def get_statistics():
    product_url = f"https://www.akkocloud.com/clientarea.php?action=productdetails&id={product_id}"
    cookie = get_cookie()

    headers = {
        "Cookie": f"WHMCSy551iLvnhYt7={cookie}"
    }

    response = httpx.get(product_url, headers=headers)
    html = response.text

    expire = get_expire_date(html)
    traffic = get_traffic(html)
    used = traffic["used"]
    total = traffic["total"]

    # subscription-userinfo: upload=1234; download=2234; total=1024000; expire=2218532293
    return f"upload={used // 2}; download={used // 2}; total={total}; expire={expire}"


if __name__ == "__main__":
    statistics = get_statistics()
    print(statistics)
