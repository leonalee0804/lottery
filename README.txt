樂透號碼統計網站 — 檔案說明
============================
index.html                    網頁本體（放在 repo 最外層）
update_data.py                抓台彩資料，產生 data.json（放最外層）
run_update.bat                Windows 一鍵更新並 push（備用）
.github/workflows/update.yml  GitHub 每天自動更新（要放在 repo 最外層的 .github/workflows/ 裡）
data.json                     由程式產生，不用手動建立

更新網站的步驟
1. 把以上檔案覆蓋到你的專案資料夾（.github 是隱藏資料夾，要勾選顯示隱藏的項目）。
2. 在專案資料夾執行：
     git add .
     git commit -m "update"
     git pull --rebase origin main
     git push origin main
3. 等 1~2 分鐘，開啟網站按 Ctrl+F5 強制重新整理（平板請關掉重開）。

資料如何自動更新（雙重保險）
A. GitHub Actions 每天台灣時間 22:30 更新 data.json。
B. 網頁每次打開，會自己向台彩補抓最新月份，不用等 A。
頁面最上方（標題下方的灰色小字）會顯示更新狀態。

備用：run_update.bat
  電腦端手動更新用（需安裝 Python）。若 Actions 與網頁即時更新都正常，可以不用。
