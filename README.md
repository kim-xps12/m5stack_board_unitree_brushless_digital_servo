# Unitree Servo UART Board for M5Stack

![実物の基板 / The actual board](docs/actual_board.jpeg)

## About
M5Stack (AtomS3R など) から Unitree J288 / S288 ブラシレスデジタルサーボを操作するためのオリジナル基板です．KiCad 9 で設計しました．
サーボのバスは 1 本の信号線で送受信する半二重の TTL バス (8N1，4 Mbps) です．この基板は 4 Mbps だけを扱います．サーボのボーレートは，使う前に Unitree の公式ツールで 4 Mbps に変更しておいてください．送信と受信の切り替えは，基板が TX 信号から自動で行います．マイコン側に方向制御用のピンは要りません．ロジックはすべて 3.3 V です．
サーボ電源から 5 V (0.5 A まで) を作り，Grove の 5 V ピンから M5Stack に給電します．
JLCPCB の部品実装 (PCBA) にそのまま発注できるように作っています．

This board connects Unitree J288 / S288 brushless digital servos to an M5Stack controller (e.g. AtomS3R). The servo bus is a single-wire, half-duplex TTL bus (8N1, 4 Mbps). The board supports 4 Mbps only: change the baud rate of the servos to 4 Mbps with the official Unitree tool before use. The board switches between transmit and receive by itself from the TX signal, so the controller needs no direction pin. All logic runs at 3.3 V. The board also makes 5 V (up to 0.5 A) from the servo supply and powers the M5Stack through the 5 V pin of the Grove connector. The design is ready for JLCPCB assembly (PCBA).

## Appearance

3D モデルの表示です (実物の写真ではありません)．

![3D view](docs/unitree_3d.png)

![3D view, top](docs/unitree_3d_top.png)

## Schematics

![](docs/unitree_schematic.png)

## Pin assign

| コネクタ | 部品 | ピン |
| --- | --- | --- |
| J2 (M5Stack と接続) | Grove，HY2.0-4P | Rx = M5Stack の TX から (基板が受け取る)，Tx = M5Stack の RX へ (基板が送り出す)，V = 5 V (サーボ電源から作った 5 V を M5Stack へ出す)，G = GND |
| J1 (サーボ電源) | XT30UPB-M | + = BAT (F1 を通ってサーボへ)，− = GND |
| F1 (ヒューズ) | ミニ平型ヒューズのホルダー (XFCN XF-508P-B-B) | J1 の + とサーボの BAT の間．ヒューズは付属しません |
| J3〜J7 (サーボ) | JST PH 2.0 3 ピン | 1 = GND，2 = BAT，3 = Signal (サーボ本体のコネクタと同じ番号) |
| TP1 | テストパッド | 送信イネーブル信号 (TXEN) の確認用 |

- J2 の並びは M5Stack の PORT.C (黄 = M5Stack の TX，白 = M5Stack の RX) に合わせてあります．ストレートの Grove ケーブルでつなぎます．AtomS3R では G2 (黄) が TX，G1 (白) が RX です．
- J2 のシルクの Rx と Tx は，M5Stack の Unit GPS と同じく，基板から見た名前です．Rx (黄) で M5Stack の TX を受け取り，Tx (白) から M5Stack の RX へ送ります．
- J3〜J7 は 5 個とも並列です．サーボ本体のコネクタと同じピン番号なので，サーボに付属の PH 2.0 ケーブル (両端の同じ番号のピン同士がつながるもの) をそのまま挿せます．
- F1 にはミニ平型ヒューズ (自動車用，32 V) を差します．ヒューズは基板に付いていないので，カー用品店などで用意してください．定格は，つなぐサーボの最大電流の合計の 1.33 倍以上を目安に選びます．J288 を 5 台つなぐなら 15 A，1〜2 台なら 5 A です．J1 の XT30 の定格に合わせ，15 A より大きいヒューズは使わないでください．
- F1 は基板と電源配線の短絡から守るためのものです．1 つのポートだけに流れる過電流 (PH は 1 ピン 2 A) は防げません．
- J1 にサーボ電源をつなぐと，基板が 5 V を作り，J2 の V から M5Stack に給電します (0.5 A まで)．J2 の電圧は逆流を止めるダイオードのぶん 5 V より低く，約 4.7 V (0.5 A のとき，計算値) です．
- サーボ電源をつながないときは，これまでどおり J2 の 5 V (M5Stack 側) で基板のロジック (3.3 V レギュレータ) が動きます．M5Stack の 5 V がサーボ電源の側へ流れ込むことはありません．
- AtomS3R は，USB の 5 V と Grove の 5 V が中でつながっています．PC につなぐときは次を守ってください．
  - USB を先に挿してから，サーボ電源を入れる (USB-C の PC は，先に 5 V がかかっていると接続しないことがあります)．
  - サーボ電源を入れたまま，電源の切れた PC やハブに USB をつながない (基板の 5 V がそちらへ流れ込みます)．
  - 心配な場合は，5 V の線を切ってデータだけを通す USB アダプタを使う．

The pins of J2 follow PORT.C of the M5Stack (yellow = TX of the M5Stack, white = RX of the M5Stack): connect them with a straight Grove cable. On the AtomS3R, G2 (yellow) is TX and G1 (white) is RX. The labels Rx and Tx on J2 name the pins of this board, as on the M5Stack Unit GPS: Rx (yellow) receives from TX of the M5Stack, and Tx (white) sends to RX of the M5Stack.

When J1 has the servo supply, the board makes 5 V and powers the M5Stack through V of J2 (up to 0.5 A). V of J2 is about 4.7 V at 0.5 A (calculated), because a diode that blocks back-feed drops a few tenths of a volt. Without the servo supply, the board logic runs from the 5 V of the M5Stack as before; that 5 V cannot flow into the servo supply. The AtomS3R connects its USB 5 V to the 5 V of its Grove port. With a PC, plug in USB first and then turn on the servo supply (a USB-C PC may not connect when 5 V is already there), and do not connect USB to a PC or hub that is turned off while the servo supply is on (the 5 V of the board would flow into it). If in doubt, use a USB adapter that cuts the 5 V line and passes data only.

## Specifications

| 項目 | 値 |
| --- | --- |
| 外形 | 50 × 35 mm (角 R1)，M3 取り付け穴 × 4 (40 × 25 mm 間隔) |
| サーボ電源 | J1 から入力．Unitree の推奨値は J288 が 25.2 V，S288 が 12.6 V (最低 6.4 V) |
| ヒューズ | ミニ平型 (Littelfuse MINI 297 / Bussmann ATM 相当，32 V)．J288 × 5 台で 15 A．付属しない |
| 入力コンデンサ | 100 µF 50 V (C7，F1 の後ろ) |
| ホストへの 5 V | サーボ電源 (6〜25.2 V) から U5 (降圧) で 5.0 V を作り，J2 の V へ出す．連続 0.5 A．J2 では約 4.7 V (0.5 A，計算値) |
| ホストへの 5 V の保護 | D2 で M5Stack 側からの逆流を止める．U6 は入力が 5.95 V を超えると出力を切る (U5 の故障時に，サーボ電源が M5Stack に出ないように) |
| ポートの電流 | 1 ピン 2 A (JST PH)．全力運転の J288 (最大 1.92 A) は 1 ポートに 1 台まで |
| 通信 | 半二重 TTL，3.3 V，4 Mbps (8N1) のみ．サーボは使う前に公式ツールで 4 Mbps に設定する |

## Layout

![](docs/unitree_layout.png)

## BOM

| 記号 | 部品 | 値 | LCSC |
| --- | --- | --- | --- |
| U1 | 74LVC1G14 (SOT-23-5) | シュミットトリガ・インバータ | C7835 |
| U2 | XC6206P332MR (SOT-23) | 3.3 V レギュレータ | C5446 |
| U3 | 74LVC1G126 (SOT-23-5) | バスドライバ | C7834 |
| U4 | 74LVC1G125 (SOT-23-5) | 受信バッファ | C23654 |
| U5 | LMR51420YDDCR (SOT-23-6) | 降圧 DC-DC (5 V) | C5383002 |
| U6 | AW32901FCR (FCQFN-12) | 過電圧で切れるスイッチ (5.95 V) | C407920 |
| L1 | Sunlord MWSA0503S-4R7MT | 4.7 µH | C408410 |
| D2 | SS54 (SMA) | ショットキーダイオード (逆流防止) | C22452 |
| D1 | RB751V-40 (SOD-323) | ショットキーダイオード | C7502691 |
| R1，R2，R3，R4 | 0603 | 68k，47，10k，470 | C23231，C23182，C25804，C23179 |
| R5，R6 | 0603 | 22k，3k | C31850，C4211 |
| C1，C4，C5 | 0603 | 0.1 µF | C14663 |
| C2，C3 | 0603 | 1 µF | C15849 |
| C6 | 0603，C0G | 100 pF | C14858 |
| C7 | 電解コンデンサ 6.3 × 7.7 mm | 100 µF 50 V | C3445238 |
| C8，C9，C10 | 0805，50 V | 10 µF | C440198 |
| C11 | 0402 | 0.1 µF | C1525 |
| C12 | 0402，50 V | 0.1 µF | C307331 |
| C13 | 0402 | 1 µF | C52923 |
| J1 | XT30UPB-M | | C428721 |
| F1 | XFCN XF-508P-B-B (ミニ平型ヒューズのホルダー，絶縁ブロック付き) | ヒューズは付属しない | C19727305 |
| J2 | ZX-HY2.0-4PZZ | | C7429580 |
| J3〜J7 | JST B3B-PH-K-S(LF)(SN) | | C131339 |

## Example code

サンプルコードは準備中です．AtomS3R では UART を TX = G2，RX = G1 に割り当て，4 Mbps (4,000,000 bps) で通信します．

## JLCPCB で製造する

`tools/jlcpcb_export.py` を KiCad 同梱の Python で実行すると，JLCPCB の部品実装 (PCBA) に使うファイルが `production/` (git 管理外) に出力されます．

```bash
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/jlcpcb_export.py
```

- `gerber_jlcpcb.zip`: ガーバーとドリル
- `bom_jlcpcb.csv`: BOM
- `cpl_jlcpcb.csv`: 部品の配置 (JLCPCB のランドパターンに合わせて回転と原点を補正済み)

U6 (AW32901FCR，C407920) は JLCPCB の Standard PCBA でしか実装できないので，Standard PCBA で発注してください．Standard PCBA では，70 × 70 mm より小さい基板に，JLCPCB が 5 mm のエッジレールを 2 辺に付けます．
部品本体は，JLCPCB の組立規約に従って，すべて基板端から 2.5 mm 以上離してあります．
JLCPCB の製造能力 (2 層，1 oz) の推奨値は DRC のルールファイル `m5stack_board_unitree_brushless_digital_servo.kicad_dru` に入れてあり，KiCad の DRC でそのまま確認できます．
F1 は BOM ではホルダーとして出力します (コメント「XF-508P-B-B fuse holder (fuse not included)」)．ヒューズ本体は JLCPCB では実装しません．
KiCad のプラグインや，基板ファイルをそのまま JLCPCB にアップロードする方法は使わないでください．部品ごとの回転と原点の補正が入らず，C7 の極性や J3〜J7 の向きが逆になります．
発注時は，JLCPCB の配置プレビューで部品の向き (D1，D2，IC の 1 番ピン，C7 の極性，コネクタ) を確認してください．
J3〜J7 はプレビューで箱として表示されます．箱の左下に 1 番ピンの目印「[」が見え，箱の右にシルクの枠がはみ出していなければ，正しい向きです (逆向きだと箱が 1.1 mm 左にずれます)．

To make the files for JLCPCB assembly (Gerber, BOM, CPL), run `tools/jlcpcb_export.py` with the Python bundled with KiCad (command above). The files are written to `production/`. U6 (AW32901FCR, C407920) can only be assembled with JLCPCB's Standard PCBA, so order Standard PCBA. For Standard PCBA, JLCPCB adds 5 mm edge rails on two sides of a board smaller than 70 × 70 mm. Every component body is at least 2.5 mm from the board edge, as JLCPCB's assembly rules require. The DRC rule file holds JLCPCB's recommended values (2 layers, 1 oz). The BOM lists F1 as the fuse holder only; the fuse itself is not assembled. Do not use KiCad plugins or a direct upload of the board file: they miss the per-part rotation and origin corrections (C7 polarity, J3-J7 orientation). Check the placement preview when ordering (D1, D2, pin 1 of the ICs, C7 polarity, connectors). J3-J7 show as plain boxes there: they face the right way when the pin-1 mark "[" shows at the lower left of each box and no silkscreen outline sticks out on its right (a reversed connector shifts its box 1.1 mm to the left).

## NOTE
J1 (XT30UPB)，J2 (HY2.0-4P)，F1 (ミニ平型ヒューズのホルダー XFCN XF-508P-B-B) のフットプリントは，プロジェクト内のライブラリ `Library.pretty` (`fp-lib-table` に登録済み) にあります．
ほかの部品も，KiCad 標準ライブラリのフットプリントをシルクの線幅だけ 0.15 mm に太らせたコピーを `Library.pretty` に置いて使っています (JLCPCB では 0.15 mm 未満の線や文字が判読できないため)．PH コネクタはパッド幅も 1.25 mm に広げています (JLCPCB 推奨のランド幅 0.25 mm)．
U6 (AW32901) のフットプリントと回路図記号は，データシートから作りました．フットプリントは `Library.pretty` に，記号はプロジェクトの記号ライブラリ `Library.kicad_sym` (`sym-lib-table` に登録済み) にあります．U6 の 3D モデルはないので，外形がほぼ同じ KiCad 標準の DSBGA-12 を代わりに表示しています．
部品が混み合う所の部品番号 (C9，C10，D2，U6，C12，C13，U3，R1，C4) は，裏面のシルクに，部品の真裏の位置で印刷しています．
J1，J2，F1 の 3D モデル (STEP) はリポジトリに含めていません．3D ビューアや STEP 出力で表示するには，リポジトリのルートで次のコマンドを実行してください．LCSC の部品 C428721 (J1)，C7429580 (J2)，C19727305 (F1) の 3D モデルを EasyEDA から取得し，`Library.3dshapes/` に保存します (easyeda2kicad 1.0.1 で確認)．

```bash
pip install easyeda2kicad
easyeda2kicad --3d --lcsc_id C428721 C7429580 C19727305 --output Library
```

The footprints of J1 (XT30UPB), J2 (HY2.0-4P) and F1 (MINI blade fuse holder XFCN XF-508P-B-B) are in the project library `Library.pretty` (registered in `fp-lib-table`).
The other parts also use copies of the KiCad library footprints in `Library.pretty`, changed only in the silkscreen width (0.15 mm), because JLCPCB cannot print legible lines or characters thinner than 0.15 mm. The PH connector copy also has 1.25 mm wide pads (JLCPCB's recommended 0.25 mm annular ring).
The footprint and the schematic symbol of U6 (AW32901) were drawn from its datasheet: the footprint is in `Library.pretty`, the symbol in the project symbol library `Library.kicad_sym` (registered in `sym-lib-table`). U6 has no 3D model; the KiCad library model of a DSBGA-12 of almost the same size stands in for it.
Where the parts are crowded, the reference designators (C9, C10, D2, U6, C12, C13, U3, R1, C4) are printed on the back silkscreen, right behind their parts.
The 3D models (STEP) of J1, J2 and F1 are not included in this repository. To show them in the 3D viewer or in a STEP export, run the commands above in the repository root. They download the 3D models of LCSC parts C428721 (J1), C7429580 (J2) and C19727305 (F1) from EasyEDA into `Library.3dshapes/` (checked with easyeda2kicad 1.0.1).

## Disclaimer
MITライセンスでの公開です．本設計において生じた一切の損害等について作者は責任を負いません．予めご了承ください．

This is released under the MIT license. The author is not responsible for any damage caused by this design. Please note.
