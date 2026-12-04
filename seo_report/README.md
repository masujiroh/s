# seo_report

lpppm.co.jp のSEO記事リサーチ用ツール。Search Console / GA4 のデータを取得し、記事を分類してHTMLレポートを生成する。

## 必要な環境変数
- `GOOGLE_APPLICATION_CREDENTIALS_B64` … サービスアカウントJSONをbase64にしたもの
- `GSC_SITE_URL` … 例 `https://lpppm.co.jp/`
- `GA4_PROPERTY_ID` … 例 `514468685`

## 使い方
```bash
python3 -m seo_report.fetch_data   DATA_DIR            # データ取得（既定: 直近16か月）
python3 -m seo_report.analyze      DATA_DIR            # 分類 → analysis.json
python3 -m seo_report.build_report DATA_DIR out.html   # HTMLレポート生成
```

## ファイル
- `google_api.py` … サービスアカウント認証と Search Console / GA4 Data API の薄いクライアント
- `fetch_data.py` … WordPress REST・Search Console・GA4 からJSONを保存
- `analyze.py` … 記事の5分類、カニバリゼーション、キーワードギャップの算出
- `build_report.py` / `report_template.html` … レポート生成
- `tracking/ga4-contact-tracking.html` … 問い合わせ計測用のサイト設置コード

## 問い合わせの数え方
- **有効問い合わせ** = オーナー向けフォーム（/contact/）の `contact_submit` のうち、お問い合わせ種別が「その他」以外のもの。
  「その他」は営業目的の送信（フォーム営業）が大半のため除外する。計測は 2026-10-29 から。
- 記事別の件数は、問い合わせたセッションの入口ページ（GA4 landingPage）で集計する。
- 記事内CTAのクリックは `contact_cta_click`（パラメータ from_path）で記事別に集計する。

## ライター向けデータ出力
```bash
python3 -m seo_report.export_xlsx DATA_DIR out.xlsx   # 記事一覧・記事別クエリ・重複テーマ・ギャップをExcelに
```
直近90日の記事×クエリは `gsc_page_query_recent.json` があれば含める（`google_api.gsc_query(start, end, ["page","query"])` で取得）。
