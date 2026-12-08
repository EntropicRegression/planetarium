# 把空間桌布包嵌進 project hoshimi(Lively 桌布頁)

給接手 Hoshimi 背景層(#74)的人。播放器是單一檔案 `desktop-player/player.js`(0.3.1,零相依)。
原樣複製到 Hoshimi,不要修改;檔頭的 GPL-3.0 聲明、版本號和原始碼連結都要保留。
API 在 0.3.x 內不變,之後升版只需要換掉這個檔案。

## 0. 先確認:Lively 頁面讀得到本機檔案嗎

Hoshimi 的 Lively 頁面是從本機檔案載入的。播放器會用 `fetch()` 讀 manifest 和 shader,再把圖片上傳成 WebGL 貼圖。
Chromium 在 `file://` 下可能擋住這兩件事;`<img>` 和 `<video>` 沒有這個問題,所以 #74 現有的圖片和影片不受影響。
動工前,先在 Lively 裡放一頁小探針:fetch 同目錄的 `manifest.json`,再用 `texImage2D` 上傳一張同目錄的 PNG。

- 兩項都能過:照下面的做法,直接用資料夾網址載入。
- 不能過:要改成由本機 HTTP(只綁 127.0.0.1)提供 `runtime\backdrops\<id>\`,
  或請 Lively 用虛擬主機載入頁面。不建議把圖片轉成 data URL 硬塞進設定檔。

## 1. 部署:解壓,不在頁面裡解 zip

播放器不解 zip。`source` 只接受三種:

- 資料夾網址(結尾加 `/`);
- `{ files: Map<路徑, Blob> }`;
- `{ read: async (路徑) => Blob }`。

由 `apply-theme.ps1` 在部署時把 zip 解到 `runtime\backdrops\<id>\`,並檢查:

- 不可含 `.js`、`.html` 或其他程式。桌布包只能有 `manifest.json`、`params.json`、GLSL 文字、圖片和影片;
- 每個解出的路徑都不可離開該資料夾:拒絕 `..`、絕對路徑和磁碟代號;
- 設總大小上限(建議 200 MB),以及檔案數上限;
- `manifest.json` 必須存在,而且是 JSON。

`settings.ps1` 的 `backdrop` 加上 `kind: "pack"`,`file` 指向那個資料夾;`poster` 指向一張全尺寸的靜態圖。
poster 是暫停、低顯存和載入失敗時用的底圖,可以用 MCP 的 `render_preview` 輸出一張 1920×1080。

## 2. 建立

```js
// bdPackEl:在 #backdrop 裡新增一個填滿的 <div>,放在 #bd-scrim 前面(遮罩才會蓋在上面)。
// 給播放器一個容器元素,它會在裡面放自己的 canvas,destroy 時一併移除。
var player = null;
function packStart() {
  return PlanetariumPlayer.create(bdPackEl, BD.file.replace(/\\/g, "/") + "/", {
    trackPointer: false,      // 視差由 Hoshimi 送(見下),只有一個開關、一個滑鼠來源
    trackClicks: false,       // 播放器的 canvas 壓在 #sky 和 HUD 底下,點擊本來就到不了
    pauseWhenHidden: true,
    maxFps: 30,
    onWarning: function (m) { /* 記到 HUD 或記錄檔;不要 alert */ }
  }).then(function (p) { player = p; bdPoster.classList.remove("visible"); },
          function () { bdFail("pack"); });          // 失敗就退回 poster,再不行退回內建背景
}
```

套用空間桌布包時,要**關掉 Hoshimi 自己的 `#sky` 星空繪製**(停掉它的動畫迴圈並隱藏 canvas)。
否則會出現兩層天空,GPU 也要畫兩份。暗化遮罩 `#bd-scrim` 留在播放器上方,不用改。

## 3. 視差:由 `state.parallax` 決定

```js
window.addEventListener("pointermove", function (e) {         // 只用 passive,不 preventDefault
  if (!player) return;
  if (!state.parallax) { player.setPointer(null); return; }    // 關掉視差:回到中間(之後有環境微動)
  player.setPointer(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2);  // -1..1,y 向上
}, { passive: true });
```

如果 Hoshimi 已經有自己的 pointermove,直接在那裡多呼叫一次 `setPointer`,不必再掛一個。

## 4. 暫停、低顯存、空白頁、熱重載

| 時機 | 做法 |
|---|---|
| 被遮住:`livelyWallpaperPlaybackChanged` 或 `visibilitychange`(頁面隱藏) | `player.pause()`;回來時 `player.resume()`。暫停時不畫、沒有 rAF 也沒有計時器。這就是 #74 的 `bdSuspend` / `bdResume`。 |
| `backdropLowVram=1` | `player.destroy(); player = null;`,改顯示 `bdPoster`。只 `pause()` 仍會佔著貼圖(hoshimi-02b 約 80 MB)。`destroy()` 會立刻釋放 WebGL context。 |
| `backdropLowVram=0` | 再呼叫一次 `packStart()`;成功後才隱藏 poster。 |
| `hoshimiBlank`(`blankPage`) | **必須先** `player.destroy()`,**再** `location.replace("about:blank")`。#66 和 #90 的經驗是:Lively 拆掉正在顯示 GPU 內容的播放程序時,GPU 程序會卡住。 |
| `hoshimiReload`(`hotReload`) | 原本就是 `location.reload()`,context 會跟著頁面釋放。可以在 reload 前呼叫 `destroy()`,保險但不是必要。 |
| 同頁換另一個包(不重載) | 先 `player.destroy()`,再 `packStart()`。連續換 24 次仍只有一個 context,`tools/lifecycle.html` 驗證過。 |

## 5. 授權(使用者已決定採 GPL-3.0)

- `player.js` 是 GPL-3.0-or-later。保留檔頭聲明、版本號和原始碼連結
  <https://github.com/EntropicRegression/planetarium>(`desktop-player/`)。
- Hoshimi 散布出去時(分享 Lively zip 或公開 repo),和播放器一起運作的頁面程式碼也以 GPL-3.0 提供,並附原始碼連結。
- 桌布包本身是資料(圖片、GLSL、JSON),不受影響。

## 6. 驗證清單(接進 Hoshimi 後)

- 用 hoshimi-02b 實機開啟:畫面和 `render_preview` 一致,視差跟著滑鼠,shader 的燈火在動;
- 時鐘、Mystic、Nexus 都在背景之上,`#bd-scrim` 有作用,`#sky` 已停;
- 遮住桌布時 GPU 使用率降到接近 0;`backdropLowVram=1` 後顯存回落;
- 送 `hoshimiBlank` 後,工作管理員裡沒有殘留卡住的 GPU 程序(#66 的檢查方法)。
