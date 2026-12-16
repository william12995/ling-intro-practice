# 上線步驟：GitHub Pages ＋ Google Sheet 記成績

整套分兩個部分。網頁放在 GitHub Pages 上，學生從那裡作答。成績寫進你自己的 Google Sheet，Sheet 前面接一支 Apps Script 負責收資料。

```
學生瀏覽器（docs/ch01_morphology/index.html）
   │  每答一題送一筆（JSONP GET；斷網時先存在瀏覽器，連上後自動補送）
   ▼
Apps Script 網頁應用程式（apps_script/Code.gs）
   ▼
Google Sheet：answers 分頁（每次作答一列）→ 選單「成績 → 重算總表」產生 summary 分頁
```

## 1. 建 Sheet 和後端（約 5 分鐘）

1. 用你的帳號新建一份空白 Google Sheet，取名例如「語言學概論練習成績」。這份 Sheet 會存學生的學號和姓名，**不要開放公開連結**。
2. 在 Sheet 裡按 **擴充功能 → Apps Script**，把 `apps_script/Code.gs` 全文貼上，存檔。
3. 按 **部署 → 新增部署**，類型選 **網頁應用程式**：
   - 執行身分：**我**
   - 具存取權者：**任何人**。選「同網域」的話，學生必須在同一個瀏覽器登入 NTU Google 帳號才送得出去，沒登入的人會一直顯示「上傳中」。NTU 的 Workspace 帳號有可能根本不給「任何人」這個選項，遇到的話改用個人 Gmail 帳號建這份 Sheet 和 Apps Script。
4. 第一次會要求授權存取試算表，同意即可。
5. 複製「網頁應用程式」網址，長得像 `https://script.google.com/macros/s/AKfy…/exec`。
6. 先測後端有沒有活著：把網址直接貼進瀏覽器，應該看到 `callback({"ok":true,"ping":true})`。

2026-09-26 起 `answers` 多了 `reasoning`、`truncated` 兩欄。如果你在這之前已經用舊版測試過、Sheet 裡已經有 `answers` 分頁，先把那個分頁整個刪掉，讓新版重建表頭。

之後如果改了 Code.gs，要用 **部署 → 管理部署 → 編輯 → 版本選「新版本」**，網址才會維持不變。用「新增部署」會產生一個新網址，網頁就得重建。

## 2. 把網址烤進網頁

每一章記在自己的 Sheet，所以每章有自己的網址，存在 `endpoints.json`。設定或更新某一章的網址：

```
C:\Python313\python.exe build_site.py --endpoint ch01_morphology=https://script.google.com/macros/s/AKfy…/exec
```

之後只要重建、不改網址，直接 `python build_site.py` 就好，它會用 `endpoints.json` 裡的網址。還沒有網址的章節不會輸出到 `docs/`，也就不會上線。

會重新產生 `docs/`。頁面右上角應該顯示「成績已記錄」，而不是「成績只存在這台電腦」。

## 3. 放上 GitHub Pages

1. GitHub 開一個 **public** repo（免費帳號的 private repo 不能開 Pages）。例如 `ling-intro-practice`。
2. 把這個資料夾推上去。`.gitignore` 已經排除 `textbook/`，課本 PDF 不會被推上去。
3. repo 的 **Settings → Pages**：Source 選 **Deploy from a branch**，branch 選 `main`、資料夾選 `/docs`。
4. 一兩分鐘後網址會是 `https://<帳號>.github.io/ling-intro-practice/`，第 1 章在 `…/ch01_morphology/`。
5. `docs/.nojekyll` 不要刪。之前台語標註頁遇過，沒有它 GitHub 會用 Jekyll 處理，頁面可能壞掉。

## 4. 上線前自己跑一次

1. 開線上網址，用假學號 `Z00000000`、姓名「測試」登入，答兩三題。其中一題的推理欄貼滿 600 個字元再送出。
2. 回 Sheet 看 `answers` 分頁多出對應的列，`reasoning` 欄有那些字（`truncated` 欄空白代表沒被截短）。推理是用網址送的，中文一個字編碼後佔 9 個字元，這一步就是確認 Google 收得下最長的情況。如果頁面一直顯示「上傳中」，就是網址太長，要把頁面裡的 `WHY_MAX` 調小。
3. 按 Sheet 上方選單 **成績 → 重算總表**，看 `summary` 分頁有這個假學號。第一次用選單會再要求一次授權。
4. 測完把 `answers` 裡的測試列刪掉。

## 5. AI 回饋（預設關閉）

學生送出一題後，頁面另外呼叫後端的 `action=feedback`，後端把題目、標準答案、解說和學生的答案與推理送給 Gemini，回饋顯示在解說下面，同時寫進 Sheet 的 `feedback` 分頁。回饋失敗或變慢都不影響 `answers` 的作答紀錄。送給 Gemini 的內容不含學號和姓名。

開啟前要先做到：

1. 老師同意。免費版 Gemini 的條款寫明輸入內容會被 Google 拿去改進產品，頁面上已經告訴學生推理會送到 Google Gemini。
2. 39 題的標準答案核過。回饋是照標準答案寫的，答案錯了回饋也會跟著錯。

設定步驟：

1. 用 rino881209@gmail.com 到 https://aistudio.google.com/apikey 建一把金鑰。所屬的 Google Cloud 專案不要綁帳單，綁了就不是免費版，會被收費。
2. 到 https://aistudio.google.com/rate-limit 看這把金鑰每個模型的每分鐘和每日上限，挑全班同時作答撐得住的。
3. 打開 Apps Script 編輯器 → 專案設定 → 指令碼屬性，加：
   - `GEMINI_FREE_KEY`：上面那把金鑰
   - `FEEDBACK_MODELS`（選填）：依序嘗試的模型，逗號分隔，預設 `gemini-3.8-flash,gemini-3.5-flash-lite`。遇到 503（免費版常見的「需求過高」）先重試一次，還不行或 429（額度用完）就換下一個。只支援 Gemini 系列，Gemma 試過不能用。
   - `GEMINI_PAID_KEY`（選填）：免費的全部失敗才用，會收費。
4. 在編輯器裡選 `testFeedback` 執行一次（appsscript.json 要明列 `oauthScopes`，否則編輯器不會跳授權，UrlFetchApp 會直接報沒權限；2026-09-26 踩過）。它會把 `FEEDBACK_MODELS` 裡每個模型各跑四個案例，每行開頭標模型名稱和 OK/FAIL；FAIL 後面是 Google 回的錯誤訊息。第一次會要求「連線到外部服務」的授權，這是新加的權限，要按同意，不然網頁版也呼叫不了 Gemini。執行紀錄會印出四個測試案例的回饋，重點看第 2 個：答案對但推理錯，模型要能指出推理的問題，不能只附和標準答案。
5. 都沒問題再加 `FEEDBACK_ON` = `true`。改屬性不用重新部署，頁面重新整理就會生效。要關掉就把它改成別的值。

`feedback` 分頁的欄位：`disagree` 是學生按了「I disagree with this feedback」（`disagree_note` 是學生寫的理由），`ta_check`、`ta_note` 留給助教抽查時填。建議優先看三種：學生不同意的、答案對但回饋說推理有問題的、申論題。每個學號每分鐘最多 8 次回饋，擋住有人拿後端網址當免費聊天機器人。

## 學生回報題目、複習自己的作答（2026-10-14 加，四頁都有）

- 每題底下有「Something wrong with this question? Tell your TA」，送出前後都能按。學生寫的意見記在該章 Sheet 的 `reports` 分頁（第一次有人回報時自動建立）：題號、attempt、題目、學生當時的答案（還沒作答就空白）、意見。`status`、`ta_note` 兩欄留給助教處理時填。每個學號每分鐘最多 5 則。
- 「Signed in as …」那一行有「My answers」，用 `action=history` 從 `answers` 分頁抓回這個學號在這一章的全部作答（每次 attempt 的答案、對錯、推理，加上解說），換電腦或清掉瀏覽器也看得到。只列出來看，不會還原成可以作答的畫面。只靠學號，沒有密碼，知道別人學號就看得到對方的作答；使用者 10-14 判斷練習頁可以接受。12-14 起可以打開每人代碼擋住，見下一節。
- 構詞（ch01）的段落結束畫面多了「Redo the N I got wrong」，只清掉答錯的題目重做，答對的保留，attempt 加 1。三個樹的頁面本來就能單題「Try again」。重做之前已經看過解說，所以成績要看 summary 的「首次答對」，不要看「最佳答對」。
- 改了 `apps_script/Code.gs` 之後四份後端都要更新：三份跑 `deploy_clasp.py`，構詞那份在 repo 根目錄跑 `clasp push -f` 再 `clasp update-deployment <endpoints.json 裡 ch01 網址 /s/ 後面那段>`。
- 測試：`ch02-2_cfg/tests/test_report_history.py`，接真的後端，學號 Z00000000，四份 Sheet 各會多一則測試回報和幾筆測試作答。

## 每人代碼（2026-12-14 加，六頁都有，預設關閉）

本來只靠學號：知道別人學號就能看對方的作答、替對方交答案。打開代碼之後，每個動作（作答、My answers、回報、AI 回饋）都要附上那個學號的 6 字代碼，代碼錯就不收。

- 代碼 = HMAC-SHA256(密鑰, 學號) 取 6 個字（沒有 I L O 0 1），前後端算法在 `apps_script/Code.gs` 的 `accessCode_` 和 `tools/make_codes.py`。
- 密鑰放在每份 Sheet 的 **指令碼屬性 `ACCESS_SECRET`**，五份填同一串，學生一個代碼通用每一章。**密鑰不要放進 repo**，repo 是公開的。
- 沒設 `ACCESS_SECRET` 的後端不檢查，跟以前一樣。網頁的新版不管後端有沒有開都能用。
- 學生第一次送出時，網頁跳出視窗要代碼；代碼存在那台電腦，同網站各章共用。代碼錯時答案留在學生瀏覽器的佇列，輸入正確代碼後自動補送，不會變成「沒被接受」。
- 打開步驟：
  1. 五份 Sheet 都貼上新版 `Code.gs` 並部署新版本（clasp 的章節用 `python clasp_deploy/deploy_clasp.py <quiz id>`；ch01 用 `clasp push -f` 加 `clasp update-deployment`）。
  2. `python tools/make_codes.py 名單.txt --new-secret` 產生密鑰和代碼表（存到 `_output/private/codes.csv`，不會進 git）。
  3. 把代碼個別發給學生（例如 NTU COOL 私訊或紙條），**不要貼在全班看得到的地方**。
  4. 發完再到五份 Sheet 的指令碼屬性填 `ACCESS_SECRET`。填了就生效，不用重新部署。
- 限制：答對與否（`correct`）還是網頁算好送來的，會寫程式的學生仍能改自己的作答結果；代碼只擋「冒用別人學號」。

## 成績怎麼算

- `answers` 每次作答都留一列，不覆蓋。學生按「重新作答」會開新的 attempt，舊的紀錄還在。
- `summary` 的「首次答對」看的是每題最早那一次作答，「最佳答對」看的是每題有沒有任何一次答對。要拿哪一個當成績由老師決定。
- 老師 2026-10-13 定的門檻：四份作業都要寫一半以上才算分（構詞 39 題要 20 題、構詞樹 24 題要 12 題、句法 9 題要 5 題、詞組結構律 4 句要 2 句）。構詞那份另外規定申論題 S7-01 一定要做，分數取其他題裡最高的 6 題。申論題怎麼給分、其他三份怎麼算分還沒定。
- 學號格式限定一個英文字母加 8 位數字，前後端都會擋。
- 每題學生要先作答、再寫推理過程（至少 20 個字元，最多 600 個字元；頁面改成英文後放寬），按「送出」後才判分和顯示解說，送出後兩欄都鎖住。系統只判答案，推理存在 `reasoning` 欄給老師抽查。
- 第 7 部分（習題 5 申論）不計分，`correct` 欄留白，只算進「已作答題數」。
- 題號（`S1-01`、`S5-07`）是照題目順序編的。學生開始作答之後，不要調換或替換既有題目，新題目只加在最後，不然 Sheet 裡同一個題號會對到不同的題目。
- 網路重送偶爾會讓 `answers` 出現重複的列（同一個 event_id），重算總表時只算一次，不用手動刪。

## 限制

- 答案寫在網頁原始碼裡，懂得看原始碼的學生查得到。後端網址也在原始碼裡，理論上有人可以偽造紀錄。這套適合練習和參與分數，不適合當正式考試。
- 學生換電腦或清掉瀏覽器資料，頁面上的進度會從頭開始（舊的作答可以在 My answers 看），但 Sheet 裡的紀錄不受影響，首次作答仍以最早那筆為準。
- 姓名是學生自己填的，對照點名單時以學號為準。

## 6. 句法頁（ch02_syntax）：另一份 Sheet

句法的成績記在另一份 Sheet，跟構詞分開。後端程式是同一支 `apps_script/Code.gs`，差別只在指令碼屬性 `QUIZZES`：每一份 Sheet 只收自己那一章，送錯網址會被拒收，不會默默寫進別章的 Sheet。

2026-10-03 已經用 clasp 建好了，帳號 rino881209@gmail.com，Sheet 叫「語言學概論 句法練習成績」（https://drive.google.com/open?id=1DM6D84b5SGCnGUVc3rF1KCN2opY3SY_fo23nGISZRJY ）。clasp 的設定在 `clasp_deploy/ch02_syntax/`，部署 id 在同資料夾的 `deployment.txt`，網址已寫進 `endpoints.json`。

這份不用設指令碼屬性 `QUIZZES`：clasp 推上去時多帶一個 `config.gs`，裡面寫 `DEFAULT_QUIZZES = 'ch02_syntax'`。改了 `apps_script/Code.gs` 之後，這樣更新後端（網址不變）：

```
C:\Python313\python.exe clasp_deploy\deploy_clasp.py ch02_syntax
```

構詞那份的 clasp 設定是 repo 根目錄的 `.clasp.json`，它把整個 `apps_script/` 推上去，所以別章的檔案不要放進 `apps_script/`。

如果要手動重建（不用 clasp），步驟是：

1. 用建構詞 Sheet 的同一個帳號，新建一份空白 Google Sheet。一樣不要開公開連結。
2. **擴充功能 → Apps Script**，把目前 repo 裡的 `apps_script/Code.gs` 全文貼上，存檔。
3. **專案設定 → 指令碼屬性**，新增 `QUIZZES` = `ch02_syntax`。
4. **部署 → 新增部署 → 網頁應用程式**，執行身分「我」、具存取權者「任何人」，授權。
5. 把網址貼進瀏覽器，看到 `callback({"ok":true,"ping":true})` 就是活的。不管用哪個方法建，第一次都要擁有者自己開一次網址按授權，不然網址回的是 Google 的授權頁。
6. 把網址烤進網頁並推上去：
   ```
   C:\Python313\python.exe build_site.py --endpoint ch02_syntax=https://script.google.com/macros/s/AKfy…/exec
   ```
   推上 GitHub 後，句法頁在 `https://william12995.github.io/ling-intro-practice/ch02_syntax/`，首頁也會多一個連結。
7. 用假學號 `Z00000000` 做一題計分題（練習句不送成績），回 Sheet 看 `answers` 分頁有一列、`response` 欄是帶標籤的括號寫法、`reasoning` 欄是推理。再按 **成績 → 重算總表**，然後刪掉測試列。

句法頁的紀錄長這樣（10-12 起改成選樹＋論證，拖拉版的紀錄格式作廢；改版前學生還沒作答過）：

- 練習句（A dog barked）不計分，也不送。計分題 `S1-01`～`S1-09`，之後加題只能加在後面。
- `response` 是 `Tree B: [TP …]`（學生選的那棵，方括號寫法），`correct` 1 或 0，`reasoning` 是送出前必填的論證（至少 20 字元）。
- 學生按「Try again」會重做同一題，`attempt` 加 1。第一次送出後就看得到哪棵對，第二次以後一定答得對；評分看 summary 的「首次答對」。

構詞那份 Sheet 不用動。如果哪天把它的 Code.gs 也換成新版，不要設 `QUIZZES`（沒設就是 `ch01_morphology`）。新版的 summary 只列有計分作答的部分，構詞頁的欄位跟以前一樣是 S1–S6。

## 7. 構詞樹頁（資料夾 ch01-2_morph_tree，quiz id 仍是 ch03_morph_tree）：第三份 Sheet

做法跟第 6 節的句法頁一樣。2026-10-04 用 clasp 建好，Sheet 叫「語言學概論 構詞樹練習成績」（https://docs.google.com/spreadsheets/d/1ntELF7RcI20udt-wriuT8waeEiCiUn9P8UA7L3aG7GE/edit ），clasp 設定在 `clasp_deploy/ch03_morph_tree/`，網址已寫進 `endpoints.json`。改了 `apps_script/Code.gs` 之後這樣更新後端：

```
C:\Python313\python.exe clasp_deploy\deploy_clasp.py ch03_morph_tree
```

10-12 起跟句法頁一樣改成選樹＋論證，紀錄格式同第 6 節。計分題 `S1-01`～`S1-24`，練習題 reusable 不送。歧義詞那四題和外語詞的 `prompt` 會帶意思，例如 `unlockable (able to be unlocked)`。Meskwaki *neta·nesaki*（S1-23）有兩棵樹都算對。

## 8. 詞組結構律頁（資料夾 ch02-2_cfg，quiz id ch02_cfg）：第四份 Sheet

2026-10-12 用 clasp 建好，Sheet 叫「語言學概論 詞組結構律練習成績」（https://drive.google.com/open?id=1KQJSK3pQcRVI7uZ1vEajzI1Ls13-2pv3BM8-1h6ERx8 ），clasp 設定在 `clasp_deploy/ch02_cfg/`，網址已寫進 `endpoints.json`。改了 `apps_script/Code.gs` 之後這樣更新後端：

```
C:\Python313\python.exe clasp_deploy\deploy_clasp.py ch02_cfg
```

每句送兩筆，attempt 相同：

- `S1-01`～`S1-04`：學生用詞組測試法論證自己文法畫出的樹，不計分（correct 空白）。`response` 是剖析結果摘要（同 S2），`reasoning` 是論證（至少 20 字元）。文法要畫得出樹才能送出。10-13 以前是「兩棵樹選一棵」的計分題，已拿掉，`Code.gs` 的 FIXED 也不再替 ch02_cfg 列 S1 欄。
- `S2-01`～`S2-05`：學生寫的文法，不計分（correct 空白）。`reasoning` 是文法全文，`response` 是剖析結果摘要（幾棵樹和括號寫法、no tree、missing words、grammar error；第 5 題是 `x/7 checks pass`）。第 5 題只有這一筆，學生按 Submit my grammar 才送。
- 練習題（Mary saw Bob）不送。

## 9. 語音學頁（資料夾 ch03_phonetics，quiz id ch03_phonetics）：第五份 Sheet

2026-11-04 老師給了一份用 Claude 做的語音學 APP（15 課、每課 3 組練習，沒有自動記成績），搬進來接上跟其他四頁一樣的 Sheet、回報、My answers。內容和題目沿用老師的版本；原本「把紀錄寄給老師」那一套（成績碼、Gmail、教師解碼）拿掉了，改成登入要學號（一個字母加 8 位數字）和姓名。Sheet「語言學概論 語音學練習成績」，clasp 設定在 `clasp_deploy/ch03_phonetics/`，網址在 `endpoints.json`。改了 `apps_script/Code.gs` 之後這樣更新後端：

```
C:\Python313\python.exe clasp_deploy\deploy_clasp.py ch03_phonetics
```

新建的部署第一次要擁有者（rino881209@gmail.com）自己開一次網址按授權，沒授權前網址回 403。

每題答完送一筆：

- `qid` 是 `L05-2-03`（第 5 課、第 2 組、第 3 題），`level` 是課號，所以 summary 的欄位是 S1–S15（每課一欄的「首次答對」）。
- `correct` 是 1 或 0：第一次就答對才算 1（第二次才答對算 0；頁面上第二次答對給半分，Sheet 不記半分）。配對題全部配對零錯誤才算 1。
- 這頁沒有推理欄位，`reasoning` 放「完整題目 + `---` + Key: 標準答案」。很多題是隨機生成的（每次抽的音不同），`history` 只回傳 reasoning，所以題目一定要放在這裡。
- 同一組練習重做，`attempt` 加 1。送出後學生馬上看得到解說，所以成績看 summary 的「首次答對」。
- 隨機生成的題目題號是位置，不是固定題目：同一個 `L05-2-03` 每次可能是不同的音。要統計「哪一題最難」得看 `prompt`，不能只看 qid。

## 10. 拖移版句法樹（資料夾 ch02-3_syntax_build，quiz id ch02_syntax_build）：記在句法那份 Sheet

12-14 老師要求把 10-08 的拖移版找回來，給自願的學生練習，紀錄會當老師論文的素材。

- 上線步驟：
  1. 句法那份 Sheet 的指令碼屬性 `QUIZZES` 設成 `ch02_syntax,ch02_syntax_build`。
  2. `python clasp_deploy/deploy_clasp.py ch02_syntax`，換成有 `trace` 的新版 Code.gs。
  3. `python build_site.py --endpoint ch02_syntax_build=<句法那份的網址>`，它會確認後端收這一章、也收作答過程，再 push。
- 作答照常寫進 `answers`（題號 S1-01…，S1-00 練習句不寫進 answers，但 trace 有它的過程），計分方式跟選樹版一樣。
- 作答過程寫進 `trace` 分頁（第一次有資料時自動建立），跟 `answers` 分開，不影響總表。每列是學生在一題上的一段：
  `qid`、`attempt`、`item_ver`（題目內容的雜湊，改題目後分得出版本）、`page_ver`、`reason`（這段怎麼結束：submit / again / switch 換題 / leave 關頁面 / chunk 太長切段 / logout）、
  `seg_start`、`seg_ms`（這段經過的時間）、`active_ms`（頁面在前景的時間）、`n_events`、`part`（太長拆成幾列時是第幾列）、`events`。
- `events` 是 JSON 陣列，每個元素 `[距離這段開始的毫秒, 動作, 操作方式, ...細節]`。操作方式是 `drag`、`tap`、`key` 或空白。節點寫成 `n3:NP`，詞寫成 `w0:the`，沒有寫成 `-`。動作：
  `open`（working 或 reviewing，畫布上已有幾個節點）、`arm`（選了標籤）、`select`、`add_above`（詞或節點, 新節點, 新節點的上層）、`add_free`（新節點, x, y）、`relabel`（節點, 新標籤）、
  `attach`（子, 原本的上層, 新的上層）、`cut`（子, 原本的上層）、`delete`（節點, 上層）、`move`、`undo`、`clear`（清掉幾個節點）、`refused`（不能做的操作和原因）、`drop_nowhere`、
  `glossary`（打開/關上標籤說明）、`tutorial`（打開/關上教學）、`why`（推理欄改完時的字數）、`submit`（對錯, 括號表示, 推理字數）、`again`、`std_tree`（看標準答案）、`hide`/`show`（切到別的分頁又回來）。
- 後端還是舊版時，網頁先問 `action=config` 沒有 `trace:true`，就把過程留在學生瀏覽器，等後端更新後補送，不會寫進 `answers`。


## 11. 音韻學（資料夾 ch04_phonology、ch04-2_phonology_motion，quiz id ch04_phonology）：第六份 Sheet

2026-12-14 老師的兩份 claude.ai artifact 搬進來：「Phonology Lab 音韻學實驗室」（課本那章的 10 節筆記 + 每節練習）和「Phonology in Motion」（九個動畫互動站）。內容、題目、樣式都是老師的版本。改的地方：學號＋姓名登入（跟其他頁共用 `ling_student`，登入一次兩頁都通）；練習答案送到 Sheet；回報題目、My answers；兩頁互相連結、連回單元總覽。拿掉了原本「把紀錄寄給老師」那一套（老師 email、成績碼、教師解碼）。每人代碼的檢查一樣在，但沒設 `ACCESS_SECRET` 就不會開。

Sheet「語言學概論 音韻學練習成績」已經建在 rino881209@gmail.com 的 Drive（https://docs.google.com/spreadsheets/d/1vEmyLXE8Y9QYDmWROKQF_kslP9hjbj-N1RiSlvgDB3w/edit ），還沒有後端。上線步驟：

1. 建後端（在 Sheet 底下建綁定的 Apps Script、推上 Code.gs、建網頁應用程式部署）：
   ```
   C:\Python313\python.exe clasp_deploy\deploy_clasp.py ch04_phonology --create 1vEmyLXE8Y9QYDmWROKQF_kslP9hjbj-N1RiSlvgDB3w
   ```
   跑完會多出 `clasp_deploy/ch04_phonology/.clasp.json` 和 `deployment.txt`，跟其他章一樣 commit 進來。中途失敗的話直接再跑一次同一行，已經建好的 Apps Script 不會重建。
   不想用 clasp 的話照第 1 節手動做：Sheet → 擴充功能 → Apps Script，貼 `apps_script/Code.gs`，指令碼屬性 `QUIZZES` 設 `ch04_phonology`，部署成網頁應用程式（執行身分：我；存取：任何人）。
2. 用瀏覽器開印出來的網址按授權，看到 `callback({"ok":true,"ping":true})`。
3. `python build_site.py --endpoint ch04_phonology=<網址>`，兩頁會一起產生並加進首頁，再 push。
4. 用測試學號 `Z00000000` 各做一題、各點一個互動站，確認 `answers` 和 `trace` 分頁都有資料，再刪掉測試列。

之後改了 Code.gs：`python clasp_deploy/deploy_clasp.py ch04_phonology`。

**作答（`answers` 分頁，只有 Phonology Lab 寫）**

- `qid` 是 `E04-03`（第 4 節、第 3 題；2026-12-16 起），`part` 是 `S`，`level` 是節號，所以 summary 欄位是 S1–S10（每節「首次答對」）。
- 2026-12-16 換題：Lab 的隨堂練習改成從開源課本 Essentials of Linguistics 2e 改寫（第 4 章沒有章末習題，改自 §4.1–4.9 內文例子，加上 §3.10–3.12、§5.4），`page_ver` 改成 `2026-12-16`。第 8 節（口誤）課本沒有，留老師原題，題號仍是 `P08-01`、`P08-02`。12-14～12-16 的舊題是 `P節-題號`，跟新題不會撞號，但 summary 會把新舊題一起算（見 `_output/音韻學題目來源_2026-12-16.md`）。逐題出處也在那個檔案。
- `correct`：每題第一次作答的對錯；按「Show answer」記一筆 `(answer shown)`、`correct` 0。同一節重做，`attempt` 加 1。成績看「首次答對」。
- `reasoning`：2026-12-16 起放學生寫的理由（每題至少 20 字才能按 Check，跟構詞那頁一樣，只存不改）。舊題（P 開頭）放的是「題目 + `---` + Key: 標準答案」。
- Motion 頁不寫 `answers`，不影響成績。

**作答過程（`trace` 分頁，兩頁都寫）**

欄位、段落切法、`reason`、`events` 的格式完全照第 10 節，沒有新欄位。兩頁共用 `trace` 分頁，用 `qid` 分：

- Phonology Lab：一段 = 學生停在某一節的時間（捲到哪一節就換段），`qid` 是 `P00`–`P10`，`attempt` 是這一節第幾次重做，`item_ver` 是這一節練習題內容的雜湊。只開了一下、沒有任何操作的段不送。事件：
  `open`（working 或 reviewing, Motion 各站在這台電腦累計看了幾秒，例如 `M1:95+ M3:40`，`+` 表示那站做完了）、`see`（題目捲進畫面, 題號）、`pick`（選了某個選項、還沒按 Check：題號, 選項）、`why_start`（開始寫理由：題號）、`answer`／`show_answer`（題號, 作答, 對錯, 理由字數；12-16 前沒有理由字數）、`hint`（題號）、`again`、`finish`（節, 分數, 題數）、
  `act`（筆記裡的小練習：區塊, 題目, 作答, 對錯）、`widget`（筆記裡的互動圖：哪個, 動作, 細節）、`listen`（按了發音）、`report`（回報題目）、`my_answers`、`my_log`、`motion_link`（點了去 Motion 的連結）、`hide`/`show`。
- Phonology in Motion：一段 = 學生在某一站的時間（換站就換段），`qid` 是 `M0`（路線圖）–`M9`，`attempt` 是第幾次進這一站，`item_ver` 是那一站程式內容的雜湊。事件：
  `open`（new 或 done_before）、`done`（完成這一站的任務）、`listen`、`link`（點了回 Lab 或總覽）、`hint`（規則工作坊的提示）、`hide`/`show`，以及 `act`（站內操作, 細節…），例如
  `suffix`（模式, 詞, 預測, 結果, 預測對錯）、`swap`、`t_wardrobe`、`territory`（題組, 答案, 對錯）、`board`（切了哪個開關, 得到的音）、`challenge_load`/`challenge`（起點>終點, 用了幾次, 最少幾次, 是否最短）、`odd_one_out`、
  `rule_scan`、`rule_read`、`rule_puzzle`（題, 學生寫的規則, 幾列對, 全對）、`rule_type`、`factory`（題組, 詞, 機器順序）、`swap_machines`、`build`（拼出的音節, real/possible/impossible）、`try_word`、
  `stress`（詞, 學生點的音節, 對錯）、`intonation`、`tone_sandhi`（詞, 預測, 對錯）、`spoonerism`、`article_demo`、`article`（題, 答案, 對錯）、`flowchart`、`case_place`（詞, 選的母音, 對錯）、`case_question`（第幾問, 選項, 對錯）。
- 「做練習前用過哪些 Motion 站」看 Lab 每段的 `open` 事件，也可以用學號和時間把兩頁的 trace 對起來。
- 後端是舊版（`config` 沒回 `trace:true`）時，兩頁都把過程留在學生瀏覽器，後端更新後補送。

**研究倫理**：頁面上沒有放任何同意書或研究說明。如果老師之後拿到倫理審查核可，知情同意的說明放在兩頁的登入畫面（`#login` 表單上方），可以加一個勾選框，沒勾的人仍可練習，只是 trace 不送。
