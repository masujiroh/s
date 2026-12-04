"""Export the analysis as an Excel workbook for the writer (article list, per-article queries, overlaps, gaps).

Usage: python3 -m seo_report.export_xlsx DATA_DIR OUT_XLSX
DATA_DIR must hold analysis.json, gsc_page_query.json and (optionally) gsc_page_query_recent.json.
"""
import json
import os
import sys
from urllib.parse import urlparse

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

BUCKET = {"grow": "伸ばす", "rewrite": "リライト優先", "keep": "維持", "merge": "統合・再構成", "new": "新規（様子見）"}
AUD = {"tenant": "入居者向け", "owner": "オーナー向け", "mixed": "混在", "unknown": "不明"}


def norm_path(url):
    p = urlparse(url).path
    return p if p.endswith("/") else p + "/"


def page_query_rows(path_file, titles):
    """Aggregate GSC page×query rows onto normalized article paths."""
    agg = {}
    for r in json.load(open(path_file, encoding="utf-8")):
        path = norm_path(r["keys"][0])
        if path not in titles:
            continue
        key = (path, r["keys"][1])
        a = agg.setdefault(key, [0, 0, 0.0])
        a[0] += r["clicks"]
        a[1] += r["impressions"]
        a[2] += r["position"] * r["impressions"]
    out = []
    for (path, query), (c, i, pw) in agg.items():
        out.append([titles[path], "https://lpppm.co.jp" + path, query, i, c, (c / i) if i else 0, (pw / i) if i else 0])
    out.sort(key=lambda x: (x[0], -x[3]))
    return out


def add_sheet(wb, name, header, rows, widths, formats=None, note=None):
    ws = wb.create_sheet(name)
    start = 1
    if note:
        ws.cell(row=1, column=1, value=note).font = Font(italic=True, color="666666")
        start = 3
    ws.append([]) if start == 3 else None
    if start == 3:
        ws.append(header)
    else:
        ws.append(header)
    hrow = start
    for c in range(1, len(header) + 1):
        cell = ws.cell(row=hrow, column=c)
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="E8EEF7")
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for col, fmt in (formats or {}).items():
        for row in ws.iter_rows(min_row=hrow + 1, min_col=col, max_col=col):
            for cell in row:
                cell.number_format = fmt
    ws.freeze_panes = ws.cell(row=hrow + 1, column=1)
    ws.auto_filter.ref = f"A{hrow}:{get_column_letter(len(header))}{hrow + len(rows)}"
    return ws


def main():
    data_dir, out = sys.argv[1], sys.argv[2]
    a = json.load(open(os.path.join(data_dir, "analysis.json"), encoding="utf-8"))
    m = a["meta"]
    titles = {x["path"]: x["title"] for x in a["articles"]}
    wb = Workbook()
    wb.remove(wb.active)

    period = f"対象期間 {m['start']}〜{m['end']}、直近90日 = {m['recent_start']}〜{m['end']}。順位は表示回数で加重した平均掲載順位。"
    add_sheet(wb, "記事一覧",
              ["記事タイトル", "URL", "公開日", "最終更新", "分類", "読者層（推定）",
               "累計 表示", "累計 クリック", "累計 順位",
               "直近90日 表示", "直近90日 クリック", "直近90日 CTR", "直近90日 順位", "クリック 前90日比",
               "有効問い合わせ（10/29〜）", "記事内CTAクリック（10/29〜）", "判定理由"],
              [[x["title"], x["url"], x["published"], x["modified"], BUCKET.get(x["bucket"], x["bucket"]), AUD.get(x["audience"], ""),
                x["impressions"], x["clicks"], x["position"],
                x["impressions_r"], x["clicks_r"], x["ctr_r"], x["position_r"], x["clicks_trend"] if x["clicks_p"] else None,
                x.get("inquiries", 0), x.get("cta_clicks", 0), x["reason"]] for x in a["articles"]],
              [46, 44, 11, 11, 13, 12, 11, 11, 9, 11, 11, 9, 9, 11, 12, 12, 60],
              {7: "#,##0", 8: "#,##0", 9: "0.0", 10: "#,##0", 11: "#,##0", 12: "0.0%", 13: "0.0", 14: "+0%;-0%"},
              note=period)

    q_header = ["記事タイトル", "URL", "検索クエリ", "表示", "クリック", "CTR", "順位"]
    q_widths = [40, 40, 36, 9, 9, 8, 7]
    q_fmt = {4: "#,##0", 5: "#,##0", 6: "0.0%", 7: "0.0"}
    recent = os.path.join(data_dir, "gsc_page_query_recent.json")
    if os.path.exists(recent):
        add_sheet(wb, "記事別クエリ_直近90日", q_header, page_query_rows(recent, titles), q_widths, q_fmt,
                  note=f"直近90日（{m['recent_start']}〜{m['end']}）に各記事が表示された検索クエリ。表示回数の多い順。")
    add_sheet(wb, "記事別クエリ_16か月", q_header, page_query_rows(os.path.join(data_dir, "gsc_page_query.json"), titles), q_widths, q_fmt,
              note=f"全期間（{m['start']}〜{m['end']}）に各記事が表示された検索クエリ。表示回数の多い順。")

    rows = []
    for c in a["cannibalization"]:
        r = [c["query"], c["impressions"]]
        for p in c["pages"][:3]:
            r += [titles.get(p["path"], p["path"]), p["impressions"], p["position"]]
        rows.append(r)
    add_sheet(wb, "重複テーマ",
              ["検索クエリ", "表示 合計", "記事1", "表示", "順位", "記事2", "表示", "順位", "記事3", "表示", "順位"],
              rows, [30, 10, 40, 9, 7, 40, 9, 7, 40, 9, 7],
              {2: "#,##0", 4: "#,##0", 5: "0.0", 7: "#,##0", 8: "0.0", 10: "#,##0", 11: "0.0"},
              note="同じ検索クエリで2本以上の記事が表示されているもの（16か月、表示100回以上、2本目が表示の25%以上）。")

    add_sheet(wb, "キーワードギャップ",
              ["検索クエリ", "表示（16か月）", "クリック", "サイト内の最高順位", "現在表示されている記事"],
              [[t["query"], t["impressions"], t["clicks"], t["position"], titles.get(t["landing"], t["landing"])] for t in a["new_topics"]],
              [34, 12, 9, 12, 44], {2: "#,##0", 3: "#,##0", 4: "0.0"},
              note="検索されているのにサイトの記事が13位以下にとどまっている検索語（表示150回以上）。新規テーマか既存記事の拡充かの判断材料。")

    ws = wb.create_sheet("読み方", 0)
    lines = [
        "LPP お役立ち記事 検索データ（Google Search Console / GA4）",
        f"作成日 {m['fetched_at'][:10]}　対象期間 {m['start']}〜{m['end']}",
        "",
        "■ シートの説明",
        "記事一覧：全記事の順位・表示・クリック・分類。『分類』は直近90日の数字で機械的に判定したもので、目安です。",
        "記事別クエリ_直近90日：各記事がどんな検索語で、何位に表示され、何回クリックされたか（直近90日）。リライトの検索意図の確認用。",
        "記事別クエリ_16か月：同じ内容の全期間版。公開から日が浅い記事は直近90日と大差ありません。",
        "重複テーマ：同じ検索語で複数の記事が表示されているもの。統合・切り口分けの判断材料。",
        "キーワードギャップ：検索されているのにサイトの記事が上位に入れていない検索語。新規テーマ検討用。",
        "",
        "■ 用語",
        "表示：Googleの検索結果に記事が表示された回数。",
        "順位：検索結果の上から何番目に表示されたか。記事の順位は、表示された全クエリの順位を表示回数で重みづけした平均。",
        "CTR：表示されたうちクリックされた割合。1〜3位なら10%以上、6〜10位では1〜2%が目安。",
        "読者層（推定）：記事に流入している検索語の内容から、入居者側の検索が多いか、オーナー側が多いかを機械的に推定したもの。",
        "有効問い合わせ：オーナー向け問い合わせフォームの送信のうち、種別が『その他』以外のもの（2026年10月29日から計測）。記事別は、問い合わせたセッションの入口ページで集計。",
        "",
        "各シートは1行目の見出しでフィルター・並べ替えができます。",
    ]
    for i, line in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=line)
        if i == 1:
            c.font = Font(bold=True, size=13)
        elif line.startswith("■"):
            c.font = Font(bold=True)
    ws.column_dimensions["A"].width = 120
    wb.save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
