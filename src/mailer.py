"""Gmail SMTP によるメール送信ユーティリティ"""
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# 環境変数から SMTP 設定を取得
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
MAIL_FROM = os.getenv("MAIL_FROM", SMTP_USER)


def send_password_reset_email(to_address: str, reset_url: str) -> None:
    """パスワードリセット用メールを送信する"""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "【システム名】パスワード再設定のご案内"
    msg["From"] = MAIL_FROM
    msg["To"] = to_address

    body_text = f"""\
パスワード再設定のご依頼を受け付けました。

以下のURLにアクセスして、新しいパスワードを設定してください。
このURLの有効期限は30分です。

{reset_url}

このメールに心当たりがない場合は、無視してください。
"""
    body_html = f"""\
<!DOCTYPE html>
<html lang="ja">
<body>
<p>パスワード再設定のご依頼を受け付けました。</p>
<p>以下のリンクにアクセスして、新しいパスワードを設定してください。<br>
このリンクの有効期限は<strong>30分</strong>です。</p>
<p><a href="{reset_url}">{reset_url}</a></p>
<p>このメールに心当たりがない場合は、無視してください。</p>
</body>
</html>
"""

    msg.attach(MIMEText(body_text, "plain", "utf-8"))
    msg.attach(MIMEText(body_html, "html", "utf-8"))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.ehlo()
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(MAIL_FROM, to_address, msg.as_string())
