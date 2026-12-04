# AGENTS.md

M5Stack と Unitree J288 / S288 サーボをつなぐ基板の KiCad 9 プロジェクトです。JLCPCB の部品実装 (PCBA) にそのまま発注できる状態を保ちます。

## 参照先

| ファイル | 読むとき |
| --- | --- |
| `docs/design.md` | 部品、ピン配置、配置、銅箔、回路図、製造ルールを変える前。決めたことと理由、レビューでの指摘と対応 |
| `README.md` | 仕様、ピン配置、BOM (利用者向け) |
| `work/README.md` | 作業ファイル (git 管理外。ない環境もある) |
| 作者の harness の skill `pcb-layout`、`pcb-circuit-design` (作者の Mac の `$HOME/Projects/fff-robot-design-harness` だけにある。`PCB_HARNESS` で場所を変えられる) | 基板と回路の一般的な決まりとその根拠。`check_all.sh` が呼ぶ検査のスクリプト、`render_images.sh` が呼ぶ寸法図のスクリプト、`tools/jlcpcb_export.py` の原本 |
| 作者の別リポジトリ [`m5stack_playground_unitree_servo`](https://github.com/kim-xps12/m5stack_playground_unitree_servo) の `atoms3r/docs/ttl_board_redesign.md` | 送信の自動切り替えの定数 (R1、C6、D1、U1) やタイミングを変えるとき |

## コマンド

```bash
tools/check_all.sh                # 変更のたびに実行し、最後が "== ALL OK" であることを確かめる
tools/render_images.sh            # スクショ 9 枚と README 用の画像を production/images/ に作る
tools/render_images.sh --readme   # 中身が変わった README の画像を docs/ に上書きする
```

- `check_all.sh` は次を順に実行する。検査のスクリプトは作者の harness にあり、`check_all.sh` がそのパスで呼ぶ (harness のない環境では止まる)。
  - DRC (回路図との整合を含む)、ERC
  - 全部品の全ピンのネットとピンの機能、LCSC 番号、コネクタのシルクの位置 (`tools/checks/pin_spec.py` の仕様表と照合)
  - ベタの塗り直し漏れ、ベタの外形と他ネットの間に残る細い帯、ビアによるベタの出っ張り、取り付け穴まわりの銅 (`tools/checks/holecheck.py`)
  - JLCPCB の発注ファイルの出力 (`tools/jlcpcb_export.py`、補正の表は `tools/jlcpcb_table.py`)
  - CPL の照合 (`work/jlc_land_patterns.pretty` があるときだけ。作り方は `work/README.md`)
- 結果は `production/checks/` に残る。
- KiCad の場所は `KICAD_CLI` と `KICAD_PYTHON` で変えられる (既定は macOS の KiCad 9 のアプリ)。

## 編集のルール

- **正本**: リポジトリ直下の KiCad ファイルが正本。KiCad のアプリか、KiCad 同梱の Python (pcbnew) で直接編集する。
  - `work/kicad/` の生成スクリプトは再実行しない。部品の UUID が変わり、直接加えた変更も消える。
- **書き換える前**: `~*.lck` があれば、ユーザが KiCad で開いている。ファイルを書き換える前にユーザに伝える。
- **pcbnew で保存するとき**:
  - 保存の前にゾーンを塗り直す (`pcbnew.ZONE_FILLER(board).Fill(board.Zones())`)。ガーバーは保存済みの塗りをそのまま出力する。
  - 保存で `.kicad_pro` が書き直されたら、意図しない差分を戻す。
- **作業用のスクリプトと中間ファイル**: `work/` に置く。
- **部品を足すとき**: フットプリントは `Library.pretty` にコピーしてシルクの線幅を 0.15 mm にしたものを使う。KiCad 標準にない回路図記号は `Library.kicad_sym` に作る。`LCSC` フィールドに品番を入れる。
- **品番やフットプリントを変えたら**: `tools/jlcpcb_table.py` の `CORRECTION` (照合の例外 `PADMAP`、`NEAREST`、`LIMIT` も) を求め直す (`docs/design.md` §5)。
- **部品、ピン配置、ネットを意図して変えたら**: `tools/checks/pin_spec.py` の仕様表 (`SPEC`) とラベルの表も、データシートを見て直す。今の状態から写さない。
- **`tools/jlcpcb_export.py`**: 作者の harness の原本の写し。このリポジトリで直接直さず、原本を直して写し直す (README が公開の読者に実行を案内するので、写しをリポジトリに置く)。
- **DRC と ERC**: 警告も含めて 0 件を保つ。
- **JLCPCB に出すファイル**: `tools/jlcpcb_export.py` の出力 (`production/` の `gerber_jlcpcb.zip`、`bom_jlcpcb.csv`、`cpl_jlcpcb.csv`) だけを使う。KiCad のプラグインや基板ファイルの直接アップロードは、品番ごとの回転と原点の補正がないので使わない。
- **`check_all.sh` では見つけられない制約**: 守るか、変えるならユーザに確認する。
  - 部品本体 (F.Fab) を基板端から 2.5 mm 以上離す。
  - ベタや配線に 90° の入り隅や矩形の切り欠きを作らず、45° で面取りする。
  - 通信速度は 4 Mbps だけを扱う。文書やサンプルに別の速度を書かない (サーボは使う前に公式ツールで 4 Mbps に設定する前提)。
  - 外形 (50 × 35 mm、角 R1)、取り付け穴、J1〜J7 のピン番号は変えない。JP1 (BAT–+5V のジャンパ) は戻さない。
  - 回路図は左から右へ信号の流れで描き、線をラベルで飛ばさない (`docs/design.md` §6)。

## やりとり

- 回答と報告は日本語で書く。用語は説明してから使い、平易に書く。
- 仕様、部品、配置、外観の判断は推測で決めない。選択肢と推奨を添えて、1 件ずつユーザに質問する。
- 変更したら、変更前と変更後の画像を自分で見て確かめてから、ユーザに示す。
- README は日本語だけで書く (英語の段落を併記しない)。句読点は「，」「．」。
- 回路の出自 (「OpenRB-150 風」など) は、README、回路図、シルクに書かない。

## Git

- remote は GitHub の `kim-xps12/m5stack_board_unitree_brushless_digital_servo` (Public)。push はユーザに頼まれたときだけ行う。
- 作業はブランチで行い、PR で `main` に入れる。PR のマージはユーザがブラウザで行う。
- コミットはユーザに頼まれたときだけ作る。1 コミット = 1 つの論理的な変更。
- コミットメッセージは英語で書く。件名は命令形、本文に理由を書く。
- PR の説明文は、見出しも含めてすべて日本語で書く。
