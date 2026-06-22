"""認証画面詳細設計書 PDF生成スクリプト（reportlab版）"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

OUTPUT = "詳細設計書_認証画面_v3.pdf"

# フォント登録
pdfmetrics.registerFont(UnicodeCIDFont("HeiseiKakuGo-W5"))
pdfmetrics.registerFont(UnicodeCIDFont("HeiseiMin-W3"))

FONT = "HeiseiKakuGo-W5"
FONT_MIN = "HeiseiMin-W3"

# カラー定義
NAVY = colors.HexColor("#1a3a5c")
NAVY2 = colors.HexColor("#2c5282")
LIGHT_BLUE = colors.HexColor("#e8f0fe")
LIGHT_GRAY = colors.HexColor("#f5f7fa")
YELLOW_BG = colors.HexColor("#fff8e1")
YELLOW_BORDER = colors.HexColor("#f59e0b")
RED_BG = colors.HexColor("#fff0f0")
RED_BORDER = colors.HexColor("#cc0000")
YELLOW_HL = colors.HexColor("#fff3cd")
TABLE_BORDER = colors.HexColor("#bbbbbb")
WHITE = colors.white


def get_styles():
    base = getSampleStyleSheet()
    s = {}

    def ps(name, **kw):
        defaults = dict(fontName=FONT, fontSize=9, leading=14, spaceAfter=4)
        defaults.update(kw)
        return ParagraphStyle(name, **defaults)

    s["cover_title"] = ps("cover_title", fontSize=20, alignment=TA_CENTER, leading=28,
                           spaceAfter=8, textColor=NAVY, fontName=FONT)
    s["cover_sub"] = ps("cover_sub", fontSize=11, alignment=TA_CENTER, spaceAfter=4)
    s["cover_meta"] = ps("cover_meta", fontSize=9, alignment=TA_CENTER,
                          textColor=colors.HexColor("#666666"), spaceAfter=4)
    s["h1"] = ps("h1", fontSize=14, textColor=NAVY, leading=18, spaceBefore=16, spaceAfter=6,
                  fontName=FONT, borderPadding=(0, 0, 4, 0))
    s["h2"] = ps("h2", fontSize=11, textColor=NAVY2, leading=15, spaceBefore=12, spaceAfter=4)
    s["h3"] = ps("h3", fontSize=10, textColor=NAVY2, leading=14, spaceBefore=8, spaceAfter=3)
    s["body"] = ps("body", fontSize=8.5, leading=13, spaceAfter=4)
    s["note"] = ps("note", fontSize=8, leading=12, spaceAfter=4,
                    backColor=YELLOW_BG, borderColor=YELLOW_BORDER,
                    borderWidth=1, borderPadding=5, leftIndent=6)
    s["warning"] = ps("warning", fontSize=8, leading=12, spaceAfter=4,
                       backColor=RED_BG, borderColor=RED_BORDER,
                       borderWidth=1, borderPadding=5, leftIndent=6)
    s["toc_section"] = ps("toc_section", fontSize=10, fontName=FONT, spaceBefore=4, spaceAfter=1)
    s["toc_item"] = ps("toc_item", fontSize=9, leftIndent=16, spaceAfter=1)
    s["caption"] = ps("caption", fontSize=7.5, alignment=TA_CENTER,
                       textColor=colors.HexColor("#555555"), spaceAfter=6)
    s["bullet"] = ps("bullet", fontSize=8.5, leading=13, leftIndent=12,
                      bulletIndent=4, spaceAfter=2)
    return s


def make_table(data, col_widths, header_bg=NAVY, row_bg=LIGHT_GRAY, font_size=8):
    """標準テーブルを生成する"""
    cell_style = ParagraphStyle("cell", fontName=FONT, fontSize=font_size, leading=12)
    formatted = []
    for r_idx, row in enumerate(data):
        frow = []
        for cell in row:
            if isinstance(cell, str):
                frow.append(Paragraph(cell, cell_style))
            else:
                frow.append(cell)
        formatted.append(frow)

    t = Table(formatted, colWidths=col_widths, repeatRows=1)
    style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), FONT),
        ("FONTSIZE", (0, 0), (-1, 0), font_size),
        ("FONTNAME", (0, 1), (-1, -1), FONT),
        ("FONTSIZE", (0, 1), (-1, -1), font_size),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, row_bg]),
        ("GRID", (0, 0), (-1, -1), 0.5, TABLE_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ])
    t.setStyle(style)
    return t


def make_flow_table(data, col_widths, font_size=8):
    return make_table(data, col_widths, header_bg=NAVY2, font_size=font_size)


def note_box(text, s, is_warning=False):
    style = s["warning"] if is_warning else s["note"]
    return Paragraph(text, style)


def build_doc():
    s = get_styles()
    story = []
    W = A4[0] - 36*mm  # 有効幅

    # ─────────────────────────────────────────
    # 表紙
    # ─────────────────────────────────────────
    story.append(Spacer(1, 40*mm))
    story.append(Paragraph("詳 細 設 計 書", s["cover_title"]))
    story.append(Spacer(1, 3*mm))
    story.append(Paragraph("認証画面（ログイン / パスワードリセット / ログアウト）", s["cover_sub"]))
    story.append(Paragraph("作成日：2026/6/19　　版数：3.0", s["cover_meta"]))
    story.append(Spacer(1, 20*mm))

    rev_data = [
        ["版数", "改訂日", "改訂内容"],
        ["1.0", "2026/6/19", "初版作成"],
        ["2.0", "2026/6/19", "レビュー指摘反映（レイアウト図追加等）"],
        ["3.0", "2026/6/19",
         "実装前レビュー反映（セッションタイムアウト追加、ロック解除ロジック明確化、"
         "パスワードトグル追加、メニュー最終ログイン日時削除、sessions.updated_at削除 他）"],
    ]
    story.append(make_table(rev_data, [15*mm, 25*mm, W - 40*mm], header_bg=colors.HexColor("#4a4a4a")))
    story.append(PageBreak())

    # ─────────────────────────────────────────
    # 目次
    # ─────────────────────────────────────────
    story.append(Paragraph("目次", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=6))

    toc = [
        ("1. ログイン画面", True),
        ("1.1 画面レイアウト", False), ("1.2 画面項目定義", False),
        ("1.3 バリデーション仕様", False), ("1.4 認証処理フロー", False),
        ("1.5 API仕様", False), ("1.6 セッション管理", False),
        ("2. パスワードリセット画面", True),
        ("2.1 画面レイアウト", False), ("2.2 画面項目定義", False),
        ("2.3 バリデーション仕様", False), ("2.4 強度インジケーター判定基準", False),
        ("2.5 パスワード変更処理フロー", False), ("2.6 API仕様", False),
        ("3. ログアウト確認", True),
        ("3.1 画面レイアウト", False), ("3.2 表示方式", False),
        ("3.3 画面項目定義", False), ("3.4 ログアウト処理フロー", False),
        ("3.5 キャッシュ制御", False), ("3.6 アクセシビリティ対応", False), ("3.7 API仕様", False),
        ("4. メニュー画面", True),
        ("4.1 概要", False), ("4.2 画面レイアウト", False), ("4.3 画面構成", False),
        ("4.4 ヘッダー項目定義", False), ("4.5 機能要件", False),
        ("4.6 セッション検証", False), ("4.7 画面遷移", False),
        ("5. アカウントロック詳細仕様", True),
        ("5.1 ロック判定ロジック", False), ("5.2 ロック解除ロジック", False),
        ("5.3 ロック中の制限", False),
        ("6. データベース設計", True),
        ("6.1 E-R図", False), ("6.2 usersテーブル", False), ("6.3 sessionsテーブル", False),
        ("6.4 インデックス設計", False), ("6.5 リレーション", False),
        ("7. 技術スタック・実装方針", True),
        ("7.1 技術スタック", False), ("7.2 プロジェクト構成", False),
        ("7.3 パスワード保存に関する実装方針", False), ("7.4 開発コマンド", False),
    ]
    for text, is_section in toc:
        st = s["toc_section"] if is_section else s["toc_item"]
        story.append(Paragraph(text, st))
    story.append(PageBreak())

    # ─────────────────────────────────────────
    # 1章 ログイン画面
    # ─────────────────────────────────────────
    story.append(Paragraph("1. ログイン画面", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=4))

    story.append(Paragraph("1.1 画面レイアウト", s["h2"]))

    # レイアウト図（テキスト表現）
    layout_data = [
        [Paragraph("【システム名】", ParagraphStyle("lh", fontName=FONT, fontSize=8.5,
                                                      textColor=WHITE, leading=12))],
        [Paragraph(
            "<br/><b>ログイン</b><br/><br/>"
            "ログインID<br/>"
            "[ ユーザーIDを入力　　　　　　　　 ]<br/><br/>"
            "パスワード<br/>"
            "[ パスワードを入力　　　　　 ] [👁]<br/><br/>"
            "[ IDまたはパスワードが違います ]　※認証失敗・ロック時のみ表示<br/><br/>"
            "[ ログイン　　　　　　　　　　]<br/><br/>"
            "パスワードをお忘れの方はこちら",
            ParagraphStyle("lb", fontName=FONT, fontSize=8, leading=14, alignment=TA_CENTER)
        )],
    ]
    lt = Table(layout_data, colWidths=[W * 0.55])
    lt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#fafafa")),
        ("BOX", (0, 0), (-1, -1), 1, TABLE_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(lt)
    story.append(Paragraph("図1：ログイン画面レイアウトイメージ", s["caption"]))

    story.append(Paragraph("1.2 画面項目定義", s["h2"]))
    tbl = [
        ["項目名", "HTML要素／属性", "制約・初期値", "バリデーション"],
        ["ログインID", 'input[type="text"]', "maxlength=100, required", "未入力不可"],
        ["パスワード", 'input[type="password"]',
         "maxlength=16, required,\nautocomplete=\"new-password\"", "未入力不可"],
        ["表示/非表示トグル", "button[type=button]", "初期：非表示（マスク）",
         "押下でtype=password / text を切替"],
        ["ログインボタン", "button[type=submit]", "常に活性", "全項目入力済み後に押下可能"],
        ["パスワードリセットリンク", "a[href=/password-reset]", "常に表示", "なし"],
        ["エラーメッセージ", 'div[role="alert"]', "初期：非表示", "認証失敗・ロック時のみ表示"],
    ]
    story.append(make_table(tbl, [30*mm, 38*mm, 42*mm, W - 110*mm]))

    story.append(Paragraph("1.3 バリデーション仕様", s["h2"]))
    story.append(Paragraph("1.3.1 クライアントサイド", s["h3"]))
    tbl = [
        ["対象項目", "チェック内容", "エラーメッセージ", "タイミング"],
        ["ログインID", "未入力チェック", "ログインIDを入力してください", "ボタン押下時"],
        ["パスワード", "未入力チェック", "パスワードを入力してください", "ボタン押下時"],
    ]
    story.append(make_table(tbl, [28*mm, 30*mm, 60*mm, W - 118*mm]))

    story.append(Paragraph("1.3.2 サーバーサイド", s["h3"]))
    tbl = [
        ["チェック内容", "条件", "HTTPステータス", "表示メッセージ"],
        ["ロック状態チェック\n（解除判定含む）", "ロック中かつ解除時間未到達",
         "423 Locked", "そのアカウントはロックされています。"],
        ["認証チェック", "IDまたはPW不一致", "401 Unauthorized",
         "IDまたはパスワードが違います"],
        ["PW有効期限チェック", "最終変更日から180日超過",
         "200 + 期限切れフラグ", "パスワードリセット画面へ自動遷移"],
    ]
    story.append(make_table(tbl, [36*mm, 38*mm, 30*mm, W - 104*mm]))
    story.append(note_box(
        "【注意】ロック状態チェックはログインボタン押下時にサーバー側で実施する。"
        "チェック時に自動解除の判定（経過時間確認）も同時に行い、"
        "解除条件を満たしている場合は正常ログインフローへ進む。", s))

    story.append(Paragraph("1.4 認証処理フロー", s["h2"]))
    tbl = [
        ["ステップ", "処理内容", "担当"],
        ["1", "クライアントサイドバリデーション実行", "フロントエンド"],
        ["2", "POST /api/auth/login へID・パスワードを送信（HTTPS）", "フロントエンド"],
        ["3",
         "ロック状態チェック。locked_at がNULLでない場合、現在日時と比較して自動解除判定を実施。"
         "解除時間未到達なら423を返す。解除時間到達済みの場合はロック解除扱いとし次ステップへ進む"
         "（locked_atは成功時にリセット）", "バックエンド"],
        ["4", "DBからlogin_idに一致するレコードを検索", "バックエンド"],
        ["5", "DBから取得したpasswordと入力パスワードを照合（平文比較）", "バックエンド"],
        ["6",
         "照合失敗時：failed_login_countをインクリメント。failed_login_atがNULLの場合は現在日時をセット。"
         "failed_login_atから5分以内にfailed_login_countが3に達した場合はアカウントをロック"
         "（locked_at=現在日時、lock_count+1）", "バックエンド"],
        ["7",
         "照合成功時：failed_login_count=0・failed_login_at=NULLにリセット。"
         "ロック解除後の初回成功ログインの場合はlocked_at=NULLにリセット。"
         "last_login_atを現在日時に更新", "バックエンド"],
        ["8",
         "password_changed_atから180日超過チェック。超過時は期限切れフラグをレスポンスに付与",
         "バックエンド"],
        ["9",
         "セッションIDを生成しsessionsテーブルに保存。last_activity_at=現在日時をセット。"
         "HttpOnly・Secure Cookie発行", "バックエンド"],
        ["10",
         "フロントエンドが期限切れフラグを確認し遷移先を決定（通常→/menu、期限切れ→/password-reset）",
         "フロントエンド"],
    ]
    story.append(make_flow_table(tbl, [12*mm, W - 54*mm, 30*mm]))

    story.append(Paragraph("1.5 API仕様", s["h2"]))
    story.append(Paragraph("POST /api/auth/login", s["h3"]))
    tbl = [
        ["項目", "内容"],
        ["メソッド / URL", "POST /api/auth/login"],
        ["Content-Type", "application/json"],
        ["リクエスト Body", '{ "loginId": "string", "password": "string" }'],
        ["成功レスポンス（通常）",
         "200 OK / Set-Cookie: session_id=xxx; HttpOnly; Secure; SameSite=Strict\n"
         '/ Body: { "redirect": "/menu" }'],
        ["成功レスポンス（PW期限切れ）",
         "200 OK / Set-Cookie: session_id=xxx; HttpOnly; Secure; SameSite=Strict\n"
         '/ Body: { "redirect": "/password-reset", "reason": "PASSWORD_EXPIRED" }'],
        ["失敗レスポンス（認証失敗）",
         '401 / Body: { "code": "AUTH_FAILED", "message": "IDまたはパスワードが違います" }'],
        ["失敗レスポンス（ロック中）",
         '423 / Body: { "code": "ACCOUNT_LOCKED", "message": "そのアカウントはロックされています。" }'],
    ]
    story.append(make_table(tbl, [42*mm, W - 42*mm]))

    story.append(Paragraph("1.6 セッション管理", s["h2"]))
    tbl = [
        ["項目", "仕様"],
        ["有効期間", "最終操作から90分間操作なしでタイムアウト。操作のたびにlast_activity_atを更新する"],
        ["タイムアウト判定タイミング",
         "保護ルートへのリクエスト受信時にサーバーサイドで判定（現在日時 - last_activity_at > 90分）"],
        ["タイムアウト時の動作", "セッションを論理削除し、302 Foundで /login へリダイレクト"],
        ["発行方式", "HttpOnly・Secure・SameSite=Strict 属性付き Cookie（Cookie名：session_id）"],
        ["格納場所", "サーバーサイドDB（SQLite）のsessionsテーブル"],
        ["再発行タイミング", "パスワード変更完了時（セッション固定攻撃対策）"],
        ["多重ログイン", "複数セッション共存を許可"],
        ["CSRF対策", "SameSite=Strict Cookie方式"],
    ]
    story.append(make_table(tbl, [42*mm, W - 42*mm]))
    story.append(PageBreak())

    # ─────────────────────────────────────────
    # 2章 パスワードリセット画面
    # ─────────────────────────────────────────
    story.append(Paragraph("2. パスワードリセット画面", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=4))

    story.append(Paragraph("2.1 画面レイアウト", s["h2"]))
    layout_data2 = [
        [Paragraph("【システム名】", ParagraphStyle("lh2", fontName=FONT, fontSize=8.5,
                                                       textColor=WHITE, leading=12))],
        [Paragraph(
            "<b>パスワードリセット</b><br/><br/>"
            "ログインID　　　　　　　　　　　<i>*本人確認</i><br/>"
            "[ ユーザーIDを入力　　　　　　　　 ]<br/><br/>"
            "現在のパスワード　　　　　　　　<i>*本人確認</i><br/>"
            "[ 現在のパスワードを入力　　 ] [👁]<br/><br/>"
            "新パスワード<br/>"
            "[ 新パスワードを入力（8〜16文字）] [👁]<br/>"
            "強度：■□□　弱<br/><br/>"
            "新パスワード（確認）<br/>"
            "[ もう一度入力してください　　　　 ]<br/><br/>"
            "[ パスワードを変更する　　　　　　]<br/><br/>"
            "ログイン画面に戻る",
            ParagraphStyle("lb2", fontName=FONT, fontSize=8, leading=14, alignment=TA_CENTER)
        )],
    ]
    lt2 = Table(layout_data2, colWidths=[W * 0.6])
    lt2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#fafafa")),
        ("BOX", (0, 0), (-1, -1), 1, TABLE_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(lt2)
    story.append(Paragraph("図2：パスワードリセット画面レイアウトイメージ", s["caption"]))

    story.append(Paragraph("2.2 画面項目定義", s["h2"]))
    tbl = [
        ["項目名", "HTML要素／属性", "制約・初期値", "備考"],
        ["ログインID", 'input[type="text"]', "maxlength=100, required", "本人確認用"],
        ["現在のパスワード", 'input[type="password"]', "maxlength=16, required", "本人確認用。マスク表示"],
        ["現在のPW\n表示/非表示トグル", "button[type=button]", "初期：非表示（マスク）",
         "押下でtype=password / text を切替"],
        ["新パスワード", 'input[type="password"]', "maxlength=16, required", "強度インジケーター連動"],
        ["新PW\n表示/非表示トグル", "button[type=button]", "初期：非表示（マスク）",
         "押下でtype=password / text を切替"],
        ["強度インジケーター", "div（3段階バー）", "初期：非表示",
         "新パスワード欄に1文字入力後からリアルタイム更新"],
        ["新パスワード（確認）", 'input[type="password"]', "maxlength=16, required",
         "新パスワードと一致チェック。トグルなし"],
        ["変更ボタン", "button[type=submit]", "常に活性", "全項目入力時のみ押下可"],
        ["完了メッセージ", 'div[role="status"]', "初期：非表示", "変更成功時のみ表示"],
        ["ログイン画面へのリンク", "a[href=/login]", "常に表示", ""],
    ]
    story.append(make_table(tbl, [30*mm, 36*mm, 30*mm, W - 96*mm]))

    story.append(Paragraph("2.3 バリデーション仕様", s["h2"]))
    story.append(Paragraph("2.3.1 クライアントサイド", s["h3"]))
    tbl = [
        ["対象", "チェック内容", "エラーメッセージ", "タイミング"],
        ["ログインID", "未入力", "ログインIDを入力してください", "ボタン押下時"],
        ["現在のパスワード", "未入力", "現在のパスワードを入力してください", "ボタン押下時"],
        ["新パスワード", "未入力", "新パスワードを入力してください", "ボタン押下時"],
        ["新パスワード", "8文字未満", "8文字以上で入力してください", "入力中リアルタイム"],
        ["新パスワード", "17文字以上", "16文字以下で入力してください", "入力中リアルタイム"],
        ["新パスワード", "英字を含まない", "半角英字を含めてください", "入力中リアルタイム"],
        ["新パスワード", "数字を含まない", "半角数字を含めてください", "入力中リアルタイム"],
        ["新パスワード（確認）", "新パスワードと不一致", "パスワードが一致しません", "確認欄入力後"],
    ]
    story.append(make_table(tbl, [28*mm, 28*mm, 58*mm, W - 114*mm]))

    story.append(Paragraph("2.3.2 サーバーサイド", s["h3"]))
    tbl = [
        ["チェック内容", "条件", "HTTPステータス", "表示メッセージ"],
        ["ロック中チェック", "アカウントがロック中\n（解除時間未到達）",
         "423", "アカウントがロックされているため変更できません"],
        ["本人確認", "IDまたは現在のPWが不一致",
         "401", "IDまたは現在のパスワードが違います"],
        ["直前PW再利用チェック", "新PWがpassword_prevと一致",
         "400", "直前と同じパスワードは使用できません"],
        ["ポリシーチェック", "英数字混在・8〜16文字に違反",
         "400", "パスワードポリシーを満たしていません"],
    ]
    story.append(make_table(tbl, [34*mm, 38*mm, 22*mm, W - 94*mm]))
    story.append(note_box(
        "【注意】パスワードリセット画面へのページ遷移はロック中でも可能。"
        "ただし変更ボタン押下後のAPI呼び出し時にロックチェックを実施し、"
        "ロック中の場合は変更を拒否する。", s))

    story.append(Paragraph("2.4 強度インジケーター判定基準", s["h2"]))
    tbl = [
        ["判定", "条件", "表示色"],
        ["弱", "8文字未満（ポリシー未満）", "赤（#CC0000）"],
        ["中", "ポリシーを満たしているが12文字未満", "黄（#E67700）"],
        ["強", "ポリシーを満たし12文字以上", "緑（#2E7D32）"],
    ]
    story.append(make_table(tbl, [20*mm, 80*mm, W - 100*mm]))
    story.append(Paragraph(
        "表示開始タイミング：新パスワード欄に<b>1文字入力された時点</b>から表示・リアルタイム更新する。",
        s["body"]))

    story.append(Paragraph("2.5 パスワード変更処理フロー", s["h2"]))
    tbl = [
        ["ステップ", "処理内容", "担当"],
        ["1", "クライアントサイドバリデーション実行", "フロントエンド"],
        ["2", "POST /api/auth/change-password へ送信", "フロントエンド"],
        ["3", "ロック状態チェック（locked_atと現在日時を比較し解除時間未到達なら423を返す）",
         "バックエンド"],
        ["4", "DBからlogin_idを検索し、現在のPWを平文で照合", "バックエンド"],
        ["5", "新PWとpassword_prevを照合（直前PW再利用チェック）", "バックエンド"],
        ["6", "新PWのポリシーチェック（英数字混在・8〜16桁）", "バックエンド"],
        ["7",
         "users更新：password←新PW（平文）、password_prev←旧PW、"
         "password_changed_at←現在日時、password_change_count←+1", "バックエンド"],
        ["8",
         "既存セッションを破棄（sessionsテーブルを論理削除）し新セッションを発行。"
         "last_activity_at=現在日時", "バックエンド"],
        ["9", "完了レスポンスをフロントエンドへ返却", "バックエンド"],
        ["10", "完了メッセージ・ログイン画面リンクを表示", "フロントエンド"],
    ]
    story.append(make_flow_table(tbl, [12*mm, W - 54*mm, 30*mm]))

    story.append(Paragraph("2.6 API仕様", s["h2"]))
    story.append(Paragraph("POST /api/auth/change-password", s["h3"]))
    tbl = [
        ["項目", "内容"],
        ["メソッド / URL", "POST /api/auth/change-password"],
        ["Content-Type", "application/json"],
        ["認証", "セッション不要（loginId + currentPassword で本人確認）"],
        ["リクエスト Body",
         '{ "loginId": "string", "currentPassword": "string", "newPassword": "string" }'],
        ["成功レスポンス",
         "200 OK / Set-Cookie: session_id=新ID; HttpOnly; Secure; SameSite=Strict\n"
         '/ Body: { "message": "パスワードを変更しました" }'],
        ["失敗（本人確認失敗）",
         '401 / Body: { "code": "AUTH_FAILED", "message": "IDまたは現在のパスワードが違います" }'],
        ["失敗（ロック中）",
         '423 / Body: { "code": "ACCOUNT_LOCKED", "message": "アカウントがロックされているため変更できません" }'],
        ["失敗（ポリシー違反・直前PW）",
         '400 / Body: { "code": "VALIDATION_ERROR", "errors": ["..."] }'],
    ]
    story.append(make_table(tbl, [42*mm, W - 42*mm]))
    story.append(PageBreak())

    # ─────────────────────────────────────────
    # 3章 ログアウト確認
    # ─────────────────────────────────────────
    story.append(Paragraph("3. ログアウト確認", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=4))

    story.append(Paragraph("3.1 画面レイアウト", s["h2"]))
    layout_data3 = [
        [Paragraph(
            "<font color='white'>【システム名】</font>"
            "　　　　　　　　　　　　　　　　　　　　"
            "<font color='white'>[ ログアウト ]</font>",
            ParagraphStyle("lh3", fontName=FONT, fontSize=8.5, textColor=WHITE, leading=12))],
        [Paragraph(
            "<br/>"
            "　　　　　　<b>確認</b><br/>"
            "　　　ログアウトしますか？<br/><br/>"
            "　　[ キャンセル ]　[ ログアウト ]<br/>",
            ParagraphStyle("lb3", fontName=FONT, fontSize=8.5, leading=16, alignment=TA_CENTER)
        )],
    ]
    lt3 = Table(layout_data3, colWidths=[W * 0.65])
    lt3.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#888888")),
        ("BOX", (0, 0), (-1, -1), 1, TABLE_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(lt3)
    story.append(Paragraph("図3：ログアウト確認ダイアログレイアウトイメージ", s["caption"]))

    story.append(Paragraph("3.2 表示方式", s["h2"]))
    story.append(Paragraph(
        "グローバルナビゲーション（ヘッダー右上）のログアウトボタン押下時にモーダルダイアログを表示する。"
        "背景はオーバーレイで覆い、ダイアログ外クリックは無効とする。", s["body"]))

    story.append(Paragraph("3.3 画面項目定義", s["h2"]))
    tbl = [
        ["項目名", "HTML要素／属性", "動作"],
        ["モーダルオーバーレイ", 'div[role="dialog"][aria-modal="true"]',
         "背景をオーバーレイ（半透明黒）で覆う。外側クリック無効"],
        ["確認メッセージ", 'p[id="dialog-title"]', "「ログアウトしますか？」を表示"],
        ["ログアウトボタン", "button[type=button][autofocus]",
         "POST /api/auth/logout を実行後、/login へリダイレクト"],
        ["キャンセルボタン", "button[type=button]", "ダイアログを閉じて元の画面へ戻る"],
    ]
    story.append(make_table(tbl, [34*mm, 52*mm, W - 86*mm]))

    story.append(Paragraph("3.4 ログアウト処理フロー", s["h2"]))
    tbl = [
        ["ステップ", "処理内容", "担当"],
        ["1", "ヘッダーのログアウトボタン押下 → モーダルダイアログ表示", "フロントエンド"],
        ["2", "ログアウトボタン押下 → POST /api/auth/logout を送信", "フロントエンド"],
        ["3", "セッション CookieからセッションIDを取得", "バックエンド"],
        ["4", "sessionsテーブルの該当レコードをdelete_flg=1・deleted_at=現在日時に更新（論理削除）",
         "バックエンド"],
        ["5", "Set-Cookie: session_id=; Max-Age=0 でCookieを無効化", "バックエンド"],
        ["6", "Cache-Control: no-store などキャッシュ制御ヘッダーを付与", "バックエンド"],
        ["7", "303 See Other で /login へリダイレクト", "バックエンド"],
    ]
    story.append(make_flow_table(tbl, [12*mm, W - 54*mm, 30*mm]))

    story.append(Paragraph("3.5 キャッシュ制御", s["h2"]))
    story.append(Paragraph(
        "ログアウト後に「戻る」ボタンで認証済み画面へ戻れないよう、"
        "認証が必要な全画面のレスポンスに以下のヘッダーを付与する。", s["body"]))
    tbl = [
        ["HTTPヘッダー", "設定値"],
        ["Cache-Control", "no-store, no-cache, must-revalidate, private"],
        ["Pragma", "no-cache"],
        ["Expires", "0"],
    ]
    story.append(make_table(tbl, [40*mm, W - 40*mm]))

    story.append(Paragraph("3.6 アクセシビリティ対応", s["h2"]))
    tbl = [
        ["対応項目", "実装内容"],
        ["フォーカス管理", "ダイアログ表示時はログアウトボタン（autofocus）にフォーカスを移動"],
        ["フォーカストラップ",
         "Tabキー移動をダイアログ内に限定する。実装にはfocus-trap等のライブラリを使用してよい"],
        ["Escキー", "押下でダイアログを閉じる（キャンセルと同等）"],
        ["スクリーンリーダー対応",
         'role="dialog" aria-modal="true" aria-labelledby="dialog-title" を付与'],
    ]
    story.append(make_table(tbl, [34*mm, W - 34*mm]))

    story.append(Paragraph("3.7 API仕様", s["h2"]))
    story.append(Paragraph("POST /api/auth/logout", s["h3"]))
    tbl = [
        ["項目", "内容"],
        ["メソッド / URL", "POST /api/auth/logout"],
        ["認証", "セッション Cookie 必須"],
        ["リクエスト Body", "なし"],
        ["成功レスポンス",
         "303 See Other / Location: /login / Set-Cookie: session_id=; Max-Age=0; HttpOnly; Secure"],
        ["異常系（セッション無効）", "302 Found / Location: /login（強制的にログイン画面へ）"],
    ]
    story.append(make_table(tbl, [42*mm, W - 42*mm]))
    story.append(PageBreak())

    # ─────────────────────────────────────────
    # 4章 メニュー画面
    # ─────────────────────────────────────────
    story.append(Paragraph("4. メニュー画面", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=4))

    story.append(Paragraph("4.1 概要", s["h2"]))
    story.append(Paragraph(
        "ログイン成功後に最初に表示される画面。ログイン中ユーザーのログインIDと権限を表示し、"
        "各機能へのナビゲーションおよびログアウトへの導線を提供する。", s["body"]))
    story.append(Paragraph(
        "※ 本章は共通機能（ヘッダー・サイドバー）のみを定義する。"
        "各機能のコンテンツエリアは機能追加時に別途設計する。", s["body"]))

    story.append(Paragraph("4.2 画面レイアウト", s["h2"]))
    layout_data4 = [
        [Paragraph(
            "<font color='white'>【システム名】</font>"
            "　　　　　　　　　　　　"
            "<font color='white'>ログイン中：tanaka　[ ログアウト ]</font>",
            ParagraphStyle("lh4", fontName=FONT, fontSize=8.5, textColor=WHITE, leading=12))],
        [Paragraph(
            "メニュー | 機能1（未定） | 機能2（未定） | 機能3（権限制限）　　　　　　"
            "ようこそ、tanaka さん　　権限：user\n\n"
            "（コンテンツエリア　機能追加予定）",
            ParagraphStyle("lb4", fontName=FONT, fontSize=8, leading=14))],
    ]
    lt4 = Table(layout_data4, colWidths=[W * 0.7])
    lt4.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#fafafa")),
        ("BOX", (0, 0), (-1, -1), 1, TABLE_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 18),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(lt4)
    story.append(Paragraph("図4：メニュー画面レイアウトイメージ", s["caption"]))

    story.append(Paragraph("4.3 画面構成", s["h2"]))
    tbl = [
        ["エリア", "説明"],
        ["ヘッダー", "システム名・ログインID表示・ログアウトボタンを配置。全画面共通で表示する"],
        ["サイドバー", "ナビゲーションメニューを配置。現時点では項目未定（機能追加時に定義）"],
        ["コンテンツエリア", "各機能の画面を表示する領域。現時点では未定義"],
    ]
    story.append(make_table(tbl, [30*mm, W - 30*mm]))

    story.append(Paragraph("4.4 ヘッダー項目定義", s["h2"]))
    story.append(note_box(
        "【変更点 v3.0】最終ログイン日時のヘッダー表示は削除。"
        "DBへの last_login_at 更新（ログイン成功時）は引き続き実施する。", s))
    tbl = [
        ["項目名", "HTML要素／属性", "表示内容・動作"],
        ["システム名", "span", "「システム名」を固定表示"],
        ["ログインID表示", "span",
         "セッション情報から取得したログインIDを表示（例：「ログイン中：tanaka」）"],
        ["権限表示", "span", "users.role の値を表示（user / admin）"],
        ["ログアウトボタン", "button[type=button]",
         "押下でログアウト確認ダイアログを表示（3章参照）"],
    ]
    story.append(make_table(tbl, [30*mm, 36*mm, W - 66*mm]))

    story.append(Paragraph("4.5 機能要件", s["h2"]))
    tbl = [
        ["要件ID", "要件内容"],
        ["MN-F01",
         "ページ表示時にセッションの有効性を検証し、無効または90分タイムアウトの場合はログイン画面へリダイレクトする"],
        ["MN-F02", "ヘッダーにセッションから取得したログインIDを表示する"],
        ["MN-F03", "ヘッダーにusersテーブルのroleを表示する"],
        ["MN-F04", "ログアウトボタン押下でログアウト確認ダイアログを表示する（3章と共通）"],
    ]
    story.append(make_table(tbl, [22*mm, W - 22*mm]))

    story.append(Paragraph("4.6 セッション検証", s["h2"]))
    story.append(Paragraph("認証が必要な全ルートにセッション検証ミドルウェアを適用する。", s["body"]))
    tbl = [
        ["項目", "内容"],
        ["検証方式", "リクエスト受信時にFastAPIの依存性注入（Depends）でセッション検証関数を実行"],
        ["検証内容",
         "① Cookie に session_id が存在するか\n"
         "② sessionsテーブルに有効な（delete_flg=0）レコードが存在するか\n"
         "③ last_activity_at から90分以内か"],
        ["検証成功時", "last_activity_at を現在日時に更新してリクエストを続行"],
        ["検証失敗時",
         "セッションを論理削除（該当レコードが存在する場合）し、302 Found で /login へリダイレクト"],
        ["レスポンスへの情報付与",
         "検証成功後、セッションに紐づくuser_idからusersテーブルのlogin_id・roleを取得し、テンプレートへ渡す"],
    ]
    story.append(make_table(tbl, [38*mm, W - 38*mm]))

    story.append(Paragraph("4.7 画面遷移", s["h2"]))
    tbl = [
        ["操作・条件", "遷移先"],
        ["ログイン成功後のリダイレクト", "メニュー画面（/menu）"],
        ["ログアウトボタン押下", "ログアウト確認ダイアログ表示"],
        ["セッション無効・90分タイムアウト", "ログイン画面（/login）"],
    ]
    story.append(make_table(tbl, [60*mm, W - 60*mm]))
    story.append(PageBreak())

    # ─────────────────────────────────────────
    # 5章 アカウントロック
    # ─────────────────────────────────────────
    story.append(Paragraph("5. アカウントロック詳細仕様", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=4))

    story.append(Paragraph("5.1 ロック判定ロジック", s["h2"]))
    tbl = [
        ["項目", "仕様"],
        ["ロック条件", "5分以内に同一ログインIDでログイン3回連続失敗"],
        ["判定方法",
         "failed_login_at（最初の失敗日時）から5分以内にfailed_login_countが3に達した場合"],
        ["ロック単位", "ログインID（アカウント）単位"],
        ["ロック記録", "locked_atに現在日時を記録し、lock_countを+1する"],
        ["失敗カウントリセット",
         "ログイン成功時にfailed_login_count=0・failed_login_at=NULLにリセット"],
    ]
    story.append(make_table(tbl, [40*mm, W - 40*mm]))

    story.append(Paragraph("5.2 ロック解除ロジック", s["h2"]))
    tbl = [
        ["ロック回数", "自動解除までの時間", "判定方法"],
        ["初回（lock_count = 1）", "15分", "locked_at + 15分 <= 現在日時"],
        ["2回目以降（lock_count >= 2）", "30分", "locked_at + 30分 <= 現在日時"],
    ]
    story.append(make_table(tbl, [52*mm, 36*mm, W - 88*mm]))
    story.append(note_box(
        "※ ロック解除はログイン試行時にサーバーサイドで判定する（定期バッチ不要）。\n\n"
        "※ ロック解除後のlocked_atリセットタイミング：ログイン成功時にlocked_at=NULLにリセットする。"
        "解除時間到達後でも再度ログイン失敗した場合は新たにロックが記録され"
        "（locked_at=現在日時、lock_count+1）、次回のロック時間はlock_countに応じた時間が適用される。",
        s))
    story.append(Paragraph("ロック解除後のログイン成功時にリセットするカラム：", s["body"]))
    for item in ["failed_login_count = 0", "failed_login_at = NULL", "locked_at = NULL"]:
        story.append(Paragraph(f"・{item}", s["bullet"]))

    story.append(Paragraph("5.3 ロック中の制限", s["h2"]))
    tbl = [
        ["制限対象", "動作"],
        ["ログイン",
         "「そのアカウントはロックされています。」を表示。ロック解除までの残り時間表示は任意"],
        ["パスワード変更",
         "パスワードリセット画面へのページ遷移は可能。"
         "ただし変更API呼び出し時に「アカウントがロックされているため変更できません」を返し変更を拒否する"],
    ]
    story.append(make_table(tbl, [30*mm, W - 30*mm]))
    story.append(PageBreak())

    # ─────────────────────────────────────────
    # 6章 DB設計
    # ─────────────────────────────────────────
    story.append(Paragraph("6. データベース設計", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=4))

    story.append(Paragraph("6.1 E-R図", s["h2"]))

    # E-R図をテーブルで表現
    cs = ParagraphStyle("cs", fontName=FONT, fontSize=7.5, leading=11)
    cs_h = ParagraphStyle("cs_h", fontName=FONT, fontSize=8.5, leading=12,
                           textColor=WHITE, fontWeight="bold")

    users_rows = [
        [Paragraph("users", cs_h)],
        [Paragraph("PK　id　　　　　　　BIGINT", cs)],
        [Paragraph("login_id　　　　　VARCHAR(100)", cs)],
        [Paragraph("password　　　　VARCHAR(100)", cs)],
        [Paragraph("password_prev　 VARCHAR(100)", cs)],
        [Paragraph("password_changed_at　DATETIME", cs)],
        [Paragraph("password_change_count　INT", cs)],
        [Paragraph("failed_login_count　　INT", cs)],
        [Paragraph("failed_login_at　　　DATETIME", cs)],
        [Paragraph("locked_at　　　　　DATETIME", cs)],
        [Paragraph("lock_count　　　　INT", cs)],
        [Paragraph("last_login_at　　　DATETIME", cs)],
        [Paragraph("role　　　　　　　VARCHAR(50)", cs)],
        [Paragraph("delete_flg　　　　TINYINT(1)", cs)],
        [Paragraph("created_at　　　　DATETIME", cs)],
        [Paragraph("updated_at　　　　DATETIME", cs)],
    ]
    sessions_rows = [
        [Paragraph("sessions", cs_h)],
        [Paragraph("PK　session_id　　VARCHAR(128)", cs)],
        [Paragraph("FK　user_id　　　BIGINT", cs)],
        [Paragraph("created_at　　　　DATETIME", cs)],
        [Paragraph("ip_address　　　　VARCHAR(45)", cs)],
        [Paragraph("★ last_activity_at　DATETIME", cs)],
        [Paragraph("delete_flg　　　　TINYINT(1)", cs)],
        [Paragraph("deleted_at　　　　DATETIME", cs)],
    ]

    def make_er_table(rows, bg_header=NAVY, new_row_idx=None):
        t = Table(rows, colWidths=[60*mm])
        style_cmds = [
            ("BACKGROUND", (0, 0), (-1, 0), bg_header),
            ("GRID", (0, 0), (-1, -1), 0.5, TABLE_BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]
        if new_row_idx:
            style_cmds.append(("BACKGROUND", (0, new_row_idx), (-1, new_row_idx),
                                YELLOW_HL))
        t.setStyle(TableStyle(style_cmds))
        return t

    er_inner = Table(
        [[make_er_table(users_rows),
          Paragraph("1\n|\n|\nN", ParagraphStyle("rel", fontName=FONT, fontSize=8,
                                                   alignment=TA_CENTER, leading=14)),
          make_er_table(sessions_rows, new_row_idx=5)]],
        colWidths=[60*mm, 16*mm, 60*mm]
    )
    story.append(er_inner)
    story.append(Paragraph(
        "図5：E-R図（認証関連テーブル）　　★ 黄色ハイライト：v3.0新規追加カラム",
        s["caption"]))

    story.append(Paragraph("6.2 usersテーブル", s["h2"]))
    story.append(note_box(
        "【重要】password・password_prevを平文で保存しています。"
        "本番環境への適用前には必ずハッシュ化（bcrypt等）に切り替えてください。"
        "ハッシュ化対応時は照合ロジック（1.4 Step5、2.5 Step4〜5）も合わせて変更すること。",
        s, is_warning=True))
    tbl = [
        ["カラム名", "型", "制約", "説明"],
        ["id", "BIGINT", "PK, NOT NULL,\nAUTO_INCREMENT", "システム内部の識別子（自動採番）"],
        ["login_id", "VARCHAR(100)", "UNIQUE, NOT NULL", "ログインID（任意のユーザーID形式）"],
        ["password", "VARCHAR(100)", "NOT NULL", "パスワード（平文）※将来ハッシュ化対応予定"],
        ["password_prev", "VARCHAR(100)", "NULL", "直前のパスワード（再利用チェック用）"],
        ["password_changed_at", "DATETIME", "NOT NULL", "パスワード最終変更日時"],
        ["password_change_count", "INT", "NOT NULL, DEFAULT 0", "パスワード変更回数（累計）"],
        ["failed_login_count", "INT", "NOT NULL, DEFAULT 0", "連続ログイン失敗回数"],
        ["failed_login_at", "DATETIME", "NULL", "最初の失敗日時（5分判定の基準）"],
        ["locked_at", "DATETIME", "NULL", "アカウントロック日時（NULLは未ロック）"],
        ["lock_count", "INT", "NOT NULL, DEFAULT 0", "累計ロック回数（解除時間判定用）"],
        ["last_login_at", "DATETIME", "NULL", "最終ログイン日時（ログイン成功時に更新）"],
        ["role", "VARCHAR(50)", "NOT NULL", "権限種別：user / admin"],
        ["delete_flg", "TINYINT(1)", "NOT NULL, DEFAULT 0",
         "論理削除フラグ（0：有効 / 1：削除済み）"],
        ["created_at", "DATETIME", "NOT NULL", "作成日時（INSERT時にトリガーで自動セット）"],
        ["updated_at", "DATETIME", "NOT NULL",
         "更新日時（INSERT/UPDATE時にトリガーで自動更新）"],
    ]
    story.append(make_table(tbl, [32*mm, 24*mm, 36*mm, W - 92*mm], font_size=7.5))

    story.append(Paragraph("6.3 sessionsテーブル", s["h2"]))

    # 新規追加カラムをハイライト
    cs2 = ParagraphStyle("cs2", fontName=FONT, fontSize=7.5, leading=11)
    tbl_data = [
        ["カラム名", "型", "制約", "説明"],
        ["session_id", "VARCHAR(128)", "PK, NOT NULL", "セッションID（ランダム文字列）"],
        ["user_id", "BIGINT", "FK(users.id), NOT NULL", "紐付くユーザーID"],
        ["created_at", "DATETIME", "NOT NULL",
         "セッション作成日時（ログイン日時）。INSERT時にトリガーで自動セット"],
        ["ip_address", "VARCHAR(45)", "NULL", "ログイン元IPアドレス（監査用）"],
        ["★ last_activity_at", "DATETIME", "NOT NULL",
         "最終操作日時。リクエストのたびに更新。90分間更新がない場合タイムアウト"],
        ["delete_flg", "TINYINT(1)", "NOT NULL, DEFAULT 0",
         "論理削除フラグ（0：有効 / 1：ログアウト済み）"],
        ["deleted_at", "DATETIME", "NULL",
         "ログアウト日時（論理削除日時。NULLは有効なセッション）"],
    ]
    new_row = 5  # last_activity_at の行インデックス
    t_sessions = make_table(tbl_data, [38*mm, 24*mm, 36*mm, W - 98*mm], font_size=7.5)
    t_sessions.setStyle(TableStyle([
        ("BACKGROUND", (0, new_row), (-1, new_row), YELLOW_HL),
    ]))
    story.append(t_sessions)
    story.append(note_box(
        "【v3.0変更点】updated_atカラムを削除し、代わりにセッション管理用の"
        "last_activity_atを追加。90分タイムアウト判定に使用する。", s))

    story.append(Paragraph("6.4 インデックス設計", s["h2"]))
    tbl = [
        ["テーブル", "対象カラム", "種別", "目的"],
        ["users", "login_id", "UNIQUE INDEX", "ログイン時の検索高速化"],
        ["users", "locked_at", "INDEX", "ロック状態の一括確認"],
        ["users", "delete_flg", "INDEX", "有効ユーザーの絞り込み"],
        ["sessions", "user_id", "INDEX", "ユーザーに紐づくセッション検索"],
        ["sessions", "delete_flg", "INDEX", "有効セッションの絞り込み"],
        ["sessions", "deleted_at", "INDEX", "ログアウト日時の検索"],
        ["sessions", "last_activity_at", "INDEX", "タイムアウト判定の高速化"],
    ]
    story.append(make_table(tbl, [24*mm, 38*mm, 28*mm, W - 90*mm]))

    story.append(Paragraph("6.5 リレーション", s["h2"]))
    tbl = [
        ["親テーブル", "子テーブル", "結合キー", "多重度", "備考"],
        ["users", "sessions", "users.id = sessions.user_id", "1対多",
         "1ユーザーが複数セッションを持てる（多重ログイン許可）"],
    ]
    story.append(make_table(tbl, [22*mm, 22*mm, 50*mm, 18*mm, W - 112*mm]))
    story.append(PageBreak())

    # ─────────────────────────────────────────
    # 7章 技術スタック
    # ─────────────────────────────────────────
    story.append(Paragraph("7. 技術スタック・実装方針", s["h1"]))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=4))

    story.append(Paragraph("7.1 技術スタック", s["h2"]))
    tbl = [
        ["分類", "技術", "備考"],
        ["言語", "Python 3.14", ""],
        ["パッケージ管理", "uv", "pip install 禁止"],
        ["Webフレームワーク", "FastAPI", ""],
        ["テンプレートエンジン", "Jinja2", "FastAPIのJinja2Templatesを使用"],
        ["DB", "SQLite", "DBファイル名：auth.db（環境変数DATABASE_URLで切替可）"],
        ["ORM / マイグレーション", "SQLAlchemy / Alembic", ""],
        ["テスト", "pytest", ""],
        ["フォーカストラップ", "focus-trap（npm）等",
         "ログアウトモーダルのアクセシビリティ対応に使用"],
    ]
    story.append(make_table(tbl, [38*mm, 46*mm, W - 84*mm]))

    story.append(Paragraph("7.2 プロジェクト構成", s["h2"]))
    story.append(Paragraph(
        "本機能は既存のCO2排出量算出システムとは<b>別リポジトリ・別プロジェクト</b>として新規作成する。",
        s["body"]))
    tbl = [
        ["ディレクトリ", "内容"],
        ["src/", "メインのソースコード（app.py, models.py, db_models.py 等）"],
        ["templates/", "Jinja2 HTMLテンプレート（login.html, password_reset.html, menu.html 等）"],
        ["static/", "CSS・JavaScript静的ファイル"],
        ["tests/", "テストコード"],
        ["alembic/", "DBマイグレーション管理"],
    ]
    story.append(make_table(tbl, [30*mm, W - 30*mm]))

    story.append(Paragraph("7.3 パスワード保存に関する実装方針", s["h2"]))
    story.append(Paragraph(
        "現時点では平文保存で実装する。将来的にハッシュ化（bcrypt等）へ改修する可能性を考慮し、"
        "照合ロジックは以下のように関数として分離して実装すること。", s["body"]))
    tbl = [
        ["関数名（案）", "役割"],
        ["hash_password(plain: str) → str",
         "パスワードをハッシュ化して返す（現時点は平文のまま返す）"],
        ["verify_password(plain: str, stored: str) → bool",
         "入力値と保存値を照合する（現時点は == 比較）"],
    ]
    story.append(make_table(tbl, [70*mm, W - 70*mm]))
    story.append(note_box(
        "ハッシュ化対応時はこの2関数の実装を変更するだけで他の処理への影響を最小化できる。", s))

    story.append(Paragraph("7.4 開発コマンド", s["h2"]))
    tbl = [
        ["目的", "コマンド"],
        ["DBマイグレーション初回適用", "uv run alembic upgrade head"],
        ["マスターデータ投入", "uv run python -m src.seed"],
        ["スキーマ変更時（マイグレーション生成）",
         'uv run alembic revision --autogenerate -m "変更内容"'],
        ["サーバー起動", "uv run uvicorn src.app:app --port 8000 --reload"],
        ["テスト実行", "uv run pytest"],
    ]
    story.append(make_table(tbl, [54*mm, W - 54*mm]))

    return story


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT, 8)
    page_num = canvas.getPageNumber()
    canvas.drawCentredString(A4[0] / 2, 12*mm, f"- {page_num} -")
    canvas.restoreState()


def main():
    doc = SimpleDocTemplate(
        OUTPUT,
        pagesize=A4,
        leftMargin=18*mm,
        rightMargin=18*mm,
        topMargin=18*mm,
        bottomMargin=18*mm,
        title="詳細設計書_認証画面_v3",
        author="koyama yumeto",
    )
    story = build_doc()
    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(f"PDF生成完了: {OUTPUT}")


if __name__ == "__main__":
    main()
