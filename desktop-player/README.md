# Planetarium 桌面播放器(原型 0.3.1)

在網頁的 WebGL 2 canvas 裡播放 Planetarium 桌布包(格式見 [../docs/PACK_FORMAT.md](../docs/PACK_FORMAT.md))。
用在三個地方:嵌入其他程式的背景層、Lively Wallpaper 的網頁桌布,以及匯出 PNG 和影片時用來繪製畫格。

`player.js` 是單一檔案,沒有任何相依套件。它是 Android 繪製引擎(`app/src/main/java/app/planetarium/engine`)的移植,
規則不一致時,以 Kotlin 程式和 PACK_FORMAT.md 為準,下面「和手機版不同的地方」列出的桌面規則除外。

## 用法

```html
<div id="bg" style="position:absolute;inset:0"></div>
<script src="player.js"></script>
<script>
  const player = await PlanetariumPlayer.create(document.getElementById('bg'), 'packs/night-balcony/');
  // 之後:
  player.pause();                 // 停下來:不畫、不跑 rAF、沒有計時器
  player.resume();
  player.setPointer(x, y);        // -1..1,y 向上;關掉 trackPointer 時由宿主傳入
  player.setTilt(x, y);           // 直接指定傾斜(手機的慣例),null 表示回到滑鼠控制
  player.setTouch(x, y, down);    // 宿主自己轉送點擊時用(CSS 像素,從 canvas 左上角起算)
  player.setParams({ speed: 2 }); // 桌布包的 params
  player.setOptions({ maxFps: 24, tiltAmount: 0.3, ambient: false });
  player.renderAt(4.0, { x: 0, y: 0 }); // 匯出用:畫出第 4 秒的畫面,回傳 canvas
  player.destroy();               // 刪除貼圖與 program,並立刻釋放 WebGL context(0.3.1)
</script>
```

`create(target, source, options)`:

- `target`:一個 `<canvas>`,或一個元素(播放器會在裡面放一個填滿它的 canvas)。
- `source`:三種形式。
  - 桌布包資料夾的網址。
  - `{ files: Map<路徑, Blob> }`,例如解開的 zip。
  - `{ read: async (路徑) => Blob }`。

| 選項 | 預設 | 說明 |
|---|---|---|
| `maxFps` | 30 | 有東西在動時,每秒最多畫幾格 |
| `renderScale` | 1 | 0.5–1,繪製解析度 |
| `tilt` | true | 滑鼠視差 |
| `tiltAmount` | 0.4 | 滑鼠在 canvas 邊緣時的傾斜量,以手機最大傾斜量為 1(會議共識是 30–50%) |
| `tiltSmoothing` | 0.45 | 阻尼時間常數(秒) |
| `ambient` / `ambientAmount` / `ambientDelay` | true / 0.35 / 3 | 滑鼠靜止 3 秒後,淡入緩慢的環境微動 |
| `trackPointer` | true | 在 window 上掛 passive 的 `pointermove`;設 false 時由宿主呼叫 `setPointer` |
| `trackClicks` | true | 在 window 上掛 passive 的 `pointerdown` / `pointerup` / `pointercancel`,把點擊變成 `uTouch` / `iMouse`;設 false 時由宿主呼叫 `setTouch` |
| `clickTarget` | `'canvas'` | `'canvas'`:只有直接點在 canvas(或播放器放 canvas 的那個元素)上才算,點在蓋在上面的介面不算;`'any'`:canvas 範圍內的點擊都算 |
| `pauseWhenHidden` | true | `document.hidden` 時自動暫停 |
| `maxFeedbackScale` | 0.5 | `self` 回饋緩衝區最大是畫面的幾倍 |
| `preserveDrawingBuffer` | false | 要從畫面上的 canvas 匯出 PNG 時設 true |
| `frameBudgetMs` | 8 | 所有 shader 圖層合計每格 GPU 時間的目標(毫秒),超過就一起降解析度;0 = 關閉(匯出要全尺寸時用) |
| `frameTimeoutMs` | 50 | 單一 shader 圖層單格 GPU 時間超過這個值,立刻把解析度減半,已經最低就停用;0 = 關閉 |
| `params`、`limits`、`onWarning` | | 覆寫參數值、覆寫成本上限、接收警告 |

## 和手機版不同的地方(桌面規則)

- **uOffset 固定 0.5**:桌面沒有換頁捲動。手機上靠捲動移動的畫面(dunes、plasma、ripple 的地磚)在桌面上停在中間。
- **傾斜改由滑鼠控制**:振幅約手機的 40%,強阻尼,可以關掉;滑鼠不動時有環境微動。外部也可以用 `setTilt` 直接指定。
- **點擊**:滑鼠左鍵、觸控筆和手指按下時變成 `uTouch` / `iMouse`,按住拖曳會跟著移動。所有監聽都是 passive,從不呼叫 `preventDefault`,所以宿主頁面的點擊照常運作。
  - 按下和放開落在同一格之間的快速點擊,會保持按下一格再放開,shader 才看得到。
  - 暫停時點擊只會記下狀態,不會排任何畫格或計時器。
  - Lively 要開啟 InputForward(滑鼠輸入轉送)才會把桌面上的點擊送進頁面。
- **回饋緩衝區**最大為畫面的 0.5 倍(RGBA8)。只影響 `scale` 大於 0.5 的 feedback 圖層;四個範例都不受影響。
- **成本上限與降級**(手機版沒有;數字來自下面的實測):
  - 只有 `while` / `do` 迴圈(可能無限)和超過 1 MiB 的原始碼會直接拒絕。
  - 迴圈預算:常數上限的 `for` 每像素 1024 次,巢狀合計也是 1024 次。超過時只警告,並把起始解析度降為 √(預算 ÷ 次數)(最低 0.25);超過 64 倍(最低解析度下仍超出 4 倍)才停用該圖層。
  - 上限不是常數的迴圈只警告,交給下面兩道執行期保護。
  - **載入時試畫**:從 4×2 像素開始逐步放大試畫,每一步都先用上一步的時間預估,預估超過 8 ms 就不畫;量到每百萬像素的成本後,在第一次真正繪製前就預估全尺寸的耗時。所有 shader 圖層合計超過 `frameBudgetMs` 時,一起降解析度;單一圖層在最低解析度下仍預估超過 `frameTimeoutMs`,就停用。
  - **單幀逾時保護**:用 GPU 計時查詢(`EXT_disjoint_timer_query_webgl2`)量每個 shader 圖層每一格的時間,不必等 GPU 完成。單格超過 `frameTimeoutMs` 就立刻把該層解析度減半,已經最低就停用。降級前已送出的畫格不會重複計算。沒有這個擴充功能的瀏覽器,只剩載入試畫和原本的掉格保護(連續 60 格中有六成遲到就降 25%)。
  - 一個桌布包最多 8 個 shader 圖層,每格最多 16 個 pass;多出來的圖層會停用並警告。
  - `budgetReport()` 會列出每個 shader 圖層的試畫成本、目前解析度、預估與實測的 GPU 時間,以及是否已停用。
- **只接受資料檔**:
  - 圖片要同時通過副檔名和檔頭檢查(PNG、JPEG、WebP、GIF、BMP),所以 SVG 或偽裝成圖片的 HTML 都不會被載入。
  - shader 的副檔名只能是 `.frag`、`.glsl`、`.fs`、`.txt`。
  - 路徑不能離開桌布包。
  - 播放器從不載入或執行桌布包裡的程式碼。
- **影片圖層**(`type: "video"`):
  - 支援 MP4(H.264)和 WebM(VP9),副檔名 `.mp4` `.m4v` `.webm` `.mkv` `.mov`,而且檔頭要是 MP4 的 `ftyp` 或 WebM 的 EBML。
  - 擺放(`x` `y` `scale` `rotation` `opacity` `blend`)與 Android 的 VideoLayer 相同,在模擬器上對照過。
  - 影片永遠靜音、循環(`loop: false` 時停在最後一格)。
  - 有新的影片格才重畫並上傳紋理(`requestVideoFrameCallback`),仍受 `maxFps` 限制;暫停播放器時影片也暫停。
  - 網址來源直接串流影片;`files` / `read` 來源會轉成 blob URL,換桌布包或 `destroy` 時釋放。
  - `renderAt` 遇到影片圖層時,畫的是影片當下那一格,不會依時間跳到對應的格。逐格匯出還需要另外做。

## 嵌入宿主與 context 釋放(0.3.1)

- `destroy()` 除了刪除貼圖、program 和頂點緩衝,還會呼叫 `WEBGL_lose_context.loseContext()`,
  立刻把 context 和顯存還給瀏覽器,不用等垃圾回收。所以同一頁反覆換包時,不會累積多個 context(Chrome 同時最多 16 個)。
- 播放器自己建立的 canvas 會在 destroy 時移除。宿主自備的 `<canvas>` 會留著;之後在同一個 canvas 上建立新播放器,會自動還原 context。
- 載入途中呼叫 `destroy()` 是安全的:載入完成後不會建立場景。
- API 在 0.3.x 內不變。嵌入 project hoshimi 的建議設定與時機見 [HOSHIMI.md](HOSHIMI.md)。

## 驗證

需要用 HTTP 提供 repo 根目錄,因為播放器要 fetch 桌布包的檔案:

```bash
node desktop-player/tools/serve.mjs 8791   # 支援 Range,影片可以拖曳時間軸
node desktop-player/tools/capture.mjs "C:/Program Files/Google/Chrome/Application/chrome.exe" desktop-player/compare \
  "http://127.0.0.1:8791/desktop-player/demo/?capture=1&w=1080&h=2400&t=4&pack=/app/src/main/assets/samples/{pack}/" \
  night-balcony plasma ripple dunes
```

- `demo/index.html`:互動展示,播放器放在面板旁的一個框裡;加上 `?capture=1` 會畫出可重現的單一畫格。選單裡也有四個範例的電腦版。
- `tools/lifecycle.html`:嵌入宿主用的生命週期檢查(0.3.1):`destroy()` 立刻釋放 context、連續換包 24 次只剩一個 context、宿主自備的 canvas 在 destroy 後還能給下一個播放器用、載入途中 destroy、暫停與恢復、低顯存流程(destroy → 靜態 poster → 重新建立)。
- `tools/selftest.html`:最小檢查,包括暫停時沒有 rAF 也沒有計時器、passive 監聽、成本檢查、路徑與檔案類型、點擊(快速點擊、蓋住的元素、右鍵、暫停時),以及影片圖層的暫停與釋放。
- `demo/?capture=1&click=x,y,秒`:在指定時間、canvas 的指定比例位置送出一次真實的點擊(驗證用)。
- `tools/shaderbench.html`:shader 成本實測(迴圈長度 × 三種迴圈內容 × 1080p / 4K,以及 pass 數)。逐步加倍,上一步的兩倍超過 120 ms 就停止,結果寫到 `test-packs/shaderbench.json`。
- `tools/guardtest.html`:在真的 GPU 上檢查降級行為(迴圈預算、載入試畫、單幀逾時、停用、拒絕)和四個範例的成本,結果寫到 `test-packs/guardtest.json`。
- `tools/videobench.html` + `tools/sample-chrome.ps1`:影片負擔測量(繪製 fps、上傳時間、解碼與掉格、紋理大小、顯存、CPU)。用 `CAPTURE_GPU=1` 跑 capture.mjs 才會用到真的 GPU。
- `tools/make-clip.html`:用 Chrome 的 MediaRecorder 產生測試影片(VP9 / H.264),存到 `test-packs/`。
- `test-packs/`:影片測試用的桌布包(1080p / 2160p 的 WebM 與 MP4、擺放測試、只有圖片的基準)。repo 只收 `manifest.json`,影片和圖片太大不收,用 `tools/make-clip.html` 在本機重新產生。
- `tools/compare.html`:Android 截圖和桌面截圖的並排圖與差異圖。
- `compare/`:對照結果。`android-*.png` 是模擬器上的動態桌布預覽,`desktop-*.png` 是這支播放器的輸出,`sbs-*.png` 是並排加差異圖。這些截圖只留在本機,不進 repo。

## 電腦版範例(`samples/`)

`app/src/main/assets/samples` 的四個範例是直式手機版。`samples/` 裡是各自的電腦版:16:9 的 1920×1080 畫布,
在橫式畫面上重新排版,不是把直式延伸出來。手機版維持不變。

**為什麼另外做成橫式包,而不是一個包放多種比例**:PACK_FORMAT 的 `canvas` 一個包只有一個,
Android App、這支播放器和編輯器都照這個規則運作。要讓同一個包帶多種版面,得同時修改格式、三邊的程式和匯入檢查,
而現有格式已經能完整描述一個橫式包。另外,App 會自動把 `assets/samples` 裡的每個資料夾加進手機的桌布庫,
橫式包放在那裡會出現在手機上,所以放在這裡,由播放器、展示頁和日後的 Lively 匯出使用。

共同規則:

- 畫布 1920×1080。21:9 的螢幕會上下各裁掉約 12%,所以那兩條帶狀區域裡沒有重要的東西。
- 主體放在中間偏右、底部以上:桌面圖示在左側,工作列在底部。
- 視差 `strength` 0.07:最近的圖層每邊有約 6.7% 的出血,播放器會把圖層放大到滑鼠視差時邊緣不露黑。
  滑鼠的傾斜量約是手機的 40%,所以比手機版的 0.045 大。
- uOffset 固定 0.5。手機版靠換頁捲動移動的 shader,在電腦版改用 `uTilt`(滑鼠)移動。
- shader 都通過 0.3.0 的成本檢查(迴圈最多 5 次,倍率 1)。

| 範例 | 橫式的做法 |
|---|---|
| `night-balcony` | 用 `tools/make_night_balcony_desktop.py` 在 480×270 的格子上重新畫(放大 4 倍,不平滑)。台北 101 和旁邊的天際線是手機版產生器畫出的同一批像素;天空、山丘、陽台和貓是為寬畫面重新構圖。月亮在塔左邊,貓和冷氣室外機在右邊(畫面 77–86%)。星星閃爍改成每格 12 px,和手機上同樣大小。 |
| `dunes` | 改成 mainImage 寫法,有 canvas 時才會按畫布裁切;太陽移到右邊 62%、高度 56%;沙丘頻率減半,在寬畫面上比較平緩;換頁捲動改成滑鼠視差。 |
| `plasma` | 本來就以高度為單位,橫式不會變形;換頁捲動改成滑鼠微移。 |
| `ripple` | 地磚以高度為單位,橫式仍是正方形;點擊的水波在點擊位置、是圓的;換頁捲動改成滑鼠微移地板。 |

`test-packs/video-landscape/` 是橫式畫布上擺放、旋轉影片的測試包。

## 影片負擔實測

RTX 4060 Ti(ANGLE D3D11),Chrome 無頭模式,canvas 1920×1080,每個測 14 秒。測試片是 6 秒循環,實際約 23 fps
(MediaRecorder 在無頭模式錄到的格率)。CPU 是 Chrome 所有行程合計,以單一核心為 100%。

| 桌布包 | 繪製 fps | 每格繪製 | 上傳一格 | 掉格 | 紋理 | 顯存(GPU 行程) | CPU |
|---|---|---|---|---|---|---|---|
| 只有圖片(基準) | 0 | – | – | – | – | 61 MB | 2% |
| VP9 1080p | 22–24 | 0.6 ms | 0.55 ms | 0 | 7.9 MB | 73 MB | 23% |
| H.264 1080p | 22 | 0.2 ms | 0.1 ms | 0 | 7.9 MB | 88 MB | 11% |
| VP9 2160p | 23 | 1.7 ms | 1.6 ms | 0–1 | 31.6 MB | 156 MB | 73% |
| H.264 2160p | 24.5 | 0.15 ms | 0.1 ms | 0 | 31.6 MB | 229 MB | 12% |

- 四種影片 `mediaCapabilities` 都回報可硬體解碼(`powerEfficient`),每個解碼出來的格都有上傳,沒有漏格。
- H.264 的 CPU 最低;VP9 4K 明顯吃 CPU(約 0.7 核),建議桌布影片用 H.264 MP4,或 VP9 不超過 1080p。
- 顯存隨解析度增加,4K H.264 比基準多約 170 MB。

## shader 成本實測

RTX 4060 Ti(ANGLE D3D11),每一格畫完後用 1 像素讀回等 GPU 完成,取 5 次的中位數。表中是單一全螢幕 pass 的毫秒數。

| 每像素迴圈次數 | ALU(1 個 sin)1080p | ALU 4K | 雜訊一層(4 個 hash)1080p | 雜訊 4K | 貼圖讀取 1080p | 貼圖 4K |
|---|---|---|---|---|---|---|
| 64 | 0.2 | 0.5 | 1.1 | 4.7 | 0.5 | 1.6 |
| 256 | 0.6 | 1.8 | 4.0 | 17.4 | 1.6 | 6.6 |
| 512 | 1.0 | 3.7 | 9.0 | 36.3 | 3.2 | 13.0 |
| 1024 | 1.8 | 6.9 | 17.9 | 71.6 | 6.5 | 26.3 |
| 2048 | 3.5 | 13.7 | 36.1 | (未測) | 13.6 | 55.1 |
| 4096 | 7.3 | 28.4 | 70.4 | (未測) | 26.5 | (未測) |
| 8192 | 15.6 | 58.0 | (未測) | (未測) | 53.1 | (未測) |

- 「未測」是預估會超過 120 ms 而刻意不畫的步驟。整個測試中最慢的單幀是 72 ms,Windows TDR 的逾時是 2 秒。
- 每 1000 次迴圈的成本:ALU 1.7 / 7.1 ms、雜訊 17 / 70 ms、貼圖 6.5 / 27 ms(1080p / 4K),和像素數成正比。
- pass 數:單純混色的全螢幕 pass,4K 下 16 個 1.3 ms、32 個 2.5 ms;每個 pass 加 64 次 ALU 迴圈時,4K 下 16 個 7.7 ms。
- 舊上限(巢狀 8192 次)用雜訊迴圈在 4K 下約 570 ms 一格,所以巢狀上限降到 1024;單一迴圈上限從 512 放寬到 1024,兩者一致。
- 四個範例在 4K 下的實測 GPU 時間:night-balcony 0.09 ms、plasma 0.11 ms、ripple 0.29 ms、dunes 為靜態畫面(只畫一次)。都沒有被降級。

## 授權

GPL-3.0-or-later,原始碼在 <https://github.com/EntropicRegression/planetarium>(`desktop-player/`)。
`player.js` 開頭有授權聲明。凡是會散布出去的匯出物(Lively zip、嵌入的模組),都必須保留這段聲明,並附上原始碼連結。
