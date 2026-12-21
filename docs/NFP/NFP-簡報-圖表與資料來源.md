# NFP 簡報圖表與資料來源

本文件記錄 [主管版 NFP 簡報](NFP-簡報.html) 與 [第 2 頁詳細分析](NFP-詳細分析.html) 的繪圖及回測依據，也保留 原始 PowerPoint（本機資料） 六張圖與先前分析的索引。月資料在 data/charts，逐筆分析在 data/analysis。

月資料以 `reference_month` 表示統計所屬月，格式為 `YYYY-MM`。公布日分析以 `release_date` 表示美東公布日期，與資料所屬月通常相差一個月。欄位尾碼 `_k` 代表千個職位或千件，`_pct` 代表百分比，`_pp` 代表百分點，`_bp` 代表基點。空白表示當期未發布、缺少資料或無法自圖辨識。

## 主管版圖表

| 報告位置 | 圖表 | 採用資料與計算 |
| --- | --- | --- |
| 02｜公布前 | 12/4 非農預估與誤差範圍 | 以 92,000 的市場共識為點估計。將 2022 年起 57 筆「初值減共識」的第 10、90 百分位（−61,400、+153,600）加回，得 30,600 至 245,600 個職位。圖上四捨五入為 3.1 萬、9.2 萬、24.6 萬。 [12/4 盤前快照](data/analysis/briefing-inputs-2026-12-04.csv) · [就業公布資料](data/employment-releases.csv) |
| 03.2｜三個代表情境 | Nasdaq-100 平均收盤報酬 | 從 2017-01-06 至 2026-11-06 的 93 次公布日，按非農初值距共識 ±30k 及 2 年期美債殖利率日變動 5 基點分組。選列三組的樣本數與均值（14 次、−0.45%；12 次、−0.07%；20 次、+0.40%）。 [公布日事件逐筆資料](data/analysis/release-events.csv) · [市場日資料](data/market-daily.csv) |

兩張圖以 HTML 和 CSS 呈現。若更新數值，區間圖的點估計位置為（點估計 − 下界）÷（上界 − 下界）。情境圖左右各以 0.50% 為滿寬，所以 0.45% 對應全條 45% 的長度。原簡報的月資料圖、模型係數及完整回測留供查閱。

## 原簡報逐圖資料

### 第 6 頁｜美國非農就業初值與兩次修正

- 期間為 **2025-01 至 2026-10**，每列為一個就業月份，共 22 列。三條線分別為季調後整體非農新增職位的初值、第一次修正後的數值、第二次修正後的數值。
- 逐期從 BLS 就業報告 Table A 的 `Total nonfarm` 月變動列取值。兩條修正線顯示的是修正後的新增職位數。事件研究用的「修正差額」另保存在就業公布日 CSV。
- 2025-10 的獨立報告缺少，所以初值留空。後續報告中列出的 −105k、−173k 依原圖放在兩條修正線上。2026-10 只有初值，末端尚未發布的修正保留空白。
- PNG 縱軸為萬，CSV 為千，重畫時將 CSV 的職位數除以 10。 [原圖](<非農就業指數(初值與修正).png>) · [逐圖 CSV](data/charts/06-nfp-revisions.csv) · 含各次報告連結的 BLS 歷次公布值（本機資料） · [BLS 確認 −105k 與 −173k 的報告](https://www.bls.gov/news.release/archives/empsit_01092026.htm)

### 第 7 頁｜美國非農與 ADP 小非農

- 期間為 **2022-01 至 2026-10**，共 58 列。三條 BLS 線沿用第 6 頁的口徑，範圍向前延伸。ADP 線用 FRED 保存的季調後民間就業水準 `ADPMNUSNERSA` 算當月減上月，並除以 1,000。
- ADP 線採包含歷史修訂的快照。2021-12 水準只用來算首月差額，繪圖從 2022-01 開始。若要驗證盤前資訊，應採第 8 頁所述的 ADP 首次公布口徑並核對發布時間。PNG 用萬個職位，CSV 用千個職位。 [原圖](nfp_adp_post_covid.png) · [逐圖 CSV](data/charts/07-nfp-adp-history.csv) · [FRED ADP 系列](https://fred.stlouisfed.org/series/ADPMNUSNERSA) · [BLS 就業報告存檔](https://www.bls.gov/bls/news-release/empsit.htm)

### 第 8 頁｜ADP 與 BLS 民間、整體非農初值

- 期間為 **2022-01 至 2026-10**，共 58 列。BLS 的整體與民間初值，分別取各月報告 Table A 的 `Total nonfarm` 和 `Total private` 當月月變動。兩系列按相同就業月份配對。
- ADP 線按原圖圖例使用民間就業初值。原逐月 ADP 初值檔未留存，CSV 中 `adp_first_k` 由原 PNG 曲線讀回，為近似值。2022-06、2022-07 的 ADP 線斷開，保留空白。以兩邊都有數值的月份計算，Pearson 相關約 **+0.33**。
- PNG 用萬個職位，CSV 用千個職位。 [原圖](ADP和官方非農和民間就業初值.png) · [逐圖 CSV](data/charts/08-adp-private-nfp.csv) · [ADP 月報](https://adpemploymentreport.com/) · [BLS 就業報告存檔](https://www.bls.gov/bls/news-release/empsit.htm)

### 第 9 頁｜美國失業率與平均時薪

- 期間為 **2022-01 至 2026-10**，共 58 列。上圖是季調 U-3 失業率（%），中圖是季調民間非農平均時薪（美元／小時），下圖是時薪月增率（%）。
- 失業率用 FRED `UNRATE`，時薪水準用 `CES0500000003`。月增率＝（當月時薪 ÷ 上月時薪 − 1）× 100。2025-10 失業率空白，該月仍有時薪資料。
- 圖下方的民間就業相關表另依月份接上 BLS 民間初值。57 筆有效配對重現失業率相關 **−0.596**、時薪月增率相關 **+0.261**。原月圖及此表使用 FRED 歷史快照。整體非農敏感度比較則按公布日採用當時公布的失業率。 [原圖](us_unemployment_hourly_earnings.png) · [逐圖 CSV](data/charts/09-unemployment-earnings.csv) · [民間就業配對 CSV](data/analysis/private-payroll-monthly.csv) · [FRED 失業率](https://fred.stlouisfed.org/series/UNRATE) · [FRED 時薪](https://fred.stlouisfed.org/series/CES0500000003)

### 第 10 頁｜失業率與時薪月增率

- 期間為 **2022-01 至 2026-10**。用第 9 頁相同的兩條月序列，左軸為失業率，右軸為時薪月增率，兩軸單位都是百分比。
- 採 57 筆兩欄皆有值的月份計算 Pearson 相關，結果為 **−0.325**。期間從 2022 年起，排除了 2020 年低薪職位大量流失影響平均時薪的時段。 [原圖](us_unemployment_wage_growth.png) · [逐圖 CSV](data/charts/10-unemployment-wage-growth.csv) · [FRED 失業率](https://fred.stlouisfed.org/series/UNRATE) · [FRED 時薪](https://fred.stlouisfed.org/series/CES0500000003) · [BLS 疫情期間時薪說明](https://www.bls.gov/covid19/employment-situation-covid19-faq-april-2020.htm)

### 第 13 頁｜美國非農就業的領先資料

- 期間為 **2022-01 至 2026-11**，共 59 列。上圖為 ADP 民間就業初值，中圖為初領失業救濟金四週均值較前月同口徑參考週的變化，下圖為 ISM 製造業與服務業的就業分項指數。
- CSV 中 `adp_first_k` 為千個職位，`initial_claims_4wk_change_vs_prior_month_k` 為千件，兩個 ISM 欄位為指數點。這四欄從原圖讀回，均為近似值。2024-10 的 ADP 點被原圖註記遮住，從第 8 頁的同一指標補回。2026-11 的 ADP 與服務業就業欄位按原圖留空。
- 原圖標示的初領來源為美國勞工部／FRED。這份 CSV 保存圖上的月差，原取樣週的精確日期、歷史發布版本及原始週資料未隨 PNG 保存。`chart_annotation` 保存圖中陰影月份的事件標示。ISM 的 50 為該調查的擴張或收縮分界。
- 第 13 頁另外列出的 12/4 盤前快照採當時的官方週報、ISM 與 JOLTS 發布值，獨立於圖上的歷史曲線。 [原圖](us_payroll_leading_indicators.png) · [逐圖 CSV](data/charts/13-leading-indicators.csv) · [ADP 月報](https://adpemploymentreport.com/) · [FRED 初領四週均值 IC4WSA](https://fred.stlouisfed.org/series/IC4WSA) · [ISM 報告](https://www.ismworld.org/supply-management-news-and-reports/reports/rob-report-calendar/) · [12/4 盤前快照](data/analysis/briefing-inputs-2026-12-04.csv)

## 先前版本的樹狀圖、模型與回測

| 簡報內容 | 本機檔案 | 採用資料與計算方式 |
| --- | --- | --- |
| 第 11、12 頁原民間就業模型 | [原模型係數與誤差](data/analysis/original-models.csv)、[民間就業月資料](data/analysis/private-payroll-monthly.csv) | 原簡報的三組係數、MAE、RMSE 和代入值 4.1、0.3。月資料可重現相關係數，原模型的訓練切分及逐筆原始預測誤差仍未核實。 |
| 第 12 頁整體非農盤前回測 | [就業公布](data/employment-releases.csv)、[逐筆回測](data/analysis/payroll-backtest.csv) | 以整體非農初值減同月 Forex Factory 共識為目標差，用預期失業率月變動與時薪月增率共識做線性修正。依公布日擴充訓練集，首輪用 36 筆。主樣本有 58 筆樣本外預測，另有排除 2020 年訓練的 51 筆。兩種設定在輸出檔分列。 |
| 第 14 頁情境樹 | [公布日事件](data/analysis/release-events.csv)、[領先指標繪圖資料](data/charts/13-leading-indicators.csv) | 第一分支用失業率及時薪實值減共識，絕對值 ≤0.1 百分點歸為符合預期。第二分支列出各領先指標的條件，連線、節點文字與連結由 HTML 編寫。 |
| 第 15 頁公布日事件研究 | [就業公布](data/employment-releases.csv)、[市場日資料](data/market-daily.csv)、[公布日事件](data/analysis/release-events.csv) | 依美東日期配對 93 次公布。Nasdaq-100 報酬＝當日收盤 ÷ 前一 NDX 交易日收盤 − 1，以百分比輸出。2 年期殖利率使用同兩日的日值差，換成基點。只有 92 筆同時有前一月及前兩月修正，兩者相加得到淨修正。 |
| 第 15 頁 12/4 條件表及政策分組 | [公布日事件](data/analysis/release-events.csv)、[12/4 盤前快照](data/analysis/briefing-inputs-2026-12-04.csv) | 12/4 情境用非農意外 ±30k 及殖利率變動 ±5 bp 分組，再用 92k 共識換算當次的非農門檻。政策分組使用 2020-03-15、2022-03-16、2024-09-18 三個公告日期。 |
| 主管摘要及第 13 頁盤前快照 | [12/4 盤前快照](data/analysis/briefing-inputs-2026-12-04.csv) | 2026-12-02 13:30（台灣時間）使用的共識、前值與領先資料。快照內逐列存放來源網址。 |

回測就業 CSV 的 `actual_source_url` 和 `forecast_source_url` 可追溯至各次報告與共識。FRED 日行情來源為 Nasdaq-100 收盤指數及聯準會 H.15 的 2 年期定期到期殖利率。 [BLS 就業報告](https://www.bls.gov/bls/news-release/empsit.htm) · [Forex Factory 12/4 頁面](https://www.forexfactory.com/calendar?day=dec04.2026) · [FRED NASDAQ100](https://fred.stlouisfed.org/series/NASDAQ100) · [FRED DGS2](https://fred.stlouisfed.org/series/DGS2) · [聯準會利率沿革](https://www.federalreserve.gov/fomc/fundsrate.htm)

原民間就業模型的代入示例沿用原簡報引用的 Wells Fargo 週報。整體非農的 92k 點估計採同口徑的 Forex Factory 共識。 [Wells Fargo 2026-11-25 週報](https://externalcontent.blob.core.windows.net/pdfs/pdfs/WellsFargo25112026.pdf#page=1)

## 重建與維護

在專案根目錄執行以下指令，可由本機資料重建 6 份逐圖 CSV、民間就業配對，以及兩份逐筆回測 CSV。

```powershell
python data/recover_chart_data.py
python data/analyze_briefing.py --export
```

- 繪圖程式從 BLS Table A 月資料快照（本機資料） 與 FRED 月資料快照（本機資料） 取正式來源值。對缺少原始表的欄位，在 Windows 以原 PNG 的座標軸與曲線顏色讀取各月點位。像素位移、標記重疊與四捨五入可能造成小幅差異。
- 分析程式讀取 [就業公布 CSV](data/employment-releases.csv) 及 [市場日資料 CSV](data/market-daily.csv)。輸出保存每筆樣本、條件差值和報酬。更新資料後須重算，再更新 HTML 內的表格數字。
- 主管版的兩張圖使用前述分析結果。原 PNG 可用對應的逐圖 CSV 重畫。
