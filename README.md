# 打烊

網頁版 3D 格鬥遊戲。市場打烊、鐵捲門拉下來以後，攤商用拳頭把帳算清楚。

玩法受街頭擂台類格鬥遊戲啟發（流派混搭、擒抱、圍觀群眾、利用場景、氣勢終結技）。名稱、角色、場景、故事、美術和音樂都是為這個專案製作的。

## 怎麼開

線上玩：<https://waynegabee.github.io/dayang/>，用電腦版 Chrome 或 Edge，需要鍵盤或手把。

第一次載入約 14 MB。對手的角色模型每個約 1 MB，其他場景每個約 2 到 3 MB，故事模式的主角（含全部髮型和衣服）約 3.6 MB，都是要用時才下載。用 `npm run build` 打包的 `dist/index.html` 是單一檔案（約 43 MB），可以離線直接開。

開發時：

```
npm install
npm run dev      # http://localhost:5188
npm run build    # 產生 dist/index.html
npm run build:pages  # 網站版，角色和場景檔分開放
npm test         # 規則測試
```

## 模式

- 故事模式：自己做一個角色，九個晚上收九把鑰匙。中間可以練能力、換副流派、買衣服。進度存在瀏覽器。
- 單場對決：8 個角色、4 個場景，對手強度在設定裡調。
- 雙人對打：同一台電腦，鍵盤或手把。
- 練習場：對手不會還手，體力會回復。

## 操作

| 動作 | 單人 | 雙人左 | 雙人右 | 手把 |
|---|---|---|---|---|
| 移動 | WASD 或方向鍵 | WASD | 方向鍵 | 左搖桿 |
| 輕擊 | J | F | 數字鍵 1 或 J | X |
| 重擊 | K | G | 數字鍵 2 或 K | Y |
| 擒抱、撿東西 | L | H | 數字鍵 3 或 L | B |
| 格擋（瞬間按是反制） | I | R | 數字鍵 5 或 I | RB |
| 閃身（按住是跑） | 空白鍵 | 空白鍵 | 數字鍵 0 或右 Shift | A |
| 叫陣、加班 | U | T | 數字鍵 6 或 O | LB |

Esc 或 P 暫停，暫停選單裡有招式表。

## 規則重點

- 輕擊只能把人打到「搖晃」。要結束比賽，得用重擊、摔技、場景攻擊或收攤技。
- 抓住對方以後推到場邊再按重擊，可以撞牆、砸爛攤子、拉鐵門。
- 打得花俏，人氣會漲。滿了按「加班」，這段時間抓住對方再按重擊就是收攤技。
- 站太靠近觀眾，人氣低的一方可能被架住。

## 專案結構

- `src/game/sim.js`：比賽規則，固定 60 Hz，不依賴畫面，可以用 Node 直接測。
- `src/game/view.js`：把規則狀態變成畫面和聲音，包含攝影機。
- `src/engine/`：角色雕塑、骨架、姿勢和招式動作。
- `src/world/`：場景（`env.js` 載入 Blender 場景，`arena.js` 組成場地）、觀眾、反射地板。
- `src/ui/`、`src/main.js`：介面和流程。
- `assets/chars/`：打包好的角色模型，由 `tools/blender/` 產生，做法見 `tools/blender/README.md`。
- `assets/env/`：打包好的四個場景、共用材質和可撿的武器，由 `tools/blender/env/` 產生，做法見 `tools/blender/env/README.md`。觀眾在 `assets/chars/crowd.bin`。
- `tools/`：截圖、平衡測試、字型子集化、頭像烘焙。改過文字後要跑 `python tools/fonts.py`，否則新字會用系統字型。這支腳本需要的兩個原始字型檔（`NotoSansTC-VF.ttf`、`WDXLLubrifontTC-Regular.ttf`）沒有放進 repo，請從 Google Fonts 下載到 `assets/fonts/`。

## 素材來源

- 字型：WDXL Lubrifont TC、Noto Sans TC（取自 Google Fonts 的字型庫，SIL Open Font License 1.1，全文在 `public/licenses/`）。
- 3D 引擎：three.js（MIT）。
- 角色人體底模：Blender Studio「Human Base Meshes」1.4.1（CC0）。臉型、衣服、頭髮、配件和貼圖是為這個專案製作的。觀眾用同一套身體和衣服重做成簡化模型。
- 場景、道具、招牌和材質：用 Blender 以程式建模和烘焙，沒有使用外部素材。招牌上的店名、電話和車牌都是虛構的。
- 音樂與音效：用 Stable Audio 3 在本機生成。
- 播報：Gemini TTS。
- 對外或商業使用前，請法務確認上述素材的授權條款。
