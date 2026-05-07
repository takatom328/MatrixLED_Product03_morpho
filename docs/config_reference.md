# Config Reference

`src/config.py` の調整項目一覧です。

基本方針:

- 値を大きくすると「強く・速く・目立つ」ものが多いです。
- `*_ALPHA` は重ねる透明度、`*_INTENSITY` は発光や色の強さです。
- `*_SCALE` はパターンの細かさに関係します。値を大きくすると細かくなるものが多いです。
- 128x128 では細かすぎる模様は潰れやすいので、まず `ALPHA` / `INTENSITY` / `BLEND` から触るのがおすすめです。

## まず触るなら

| 目的 | 触るパラメータ | 変わること |
| --- | --- | --- |
| 全体の再生時間を変える | `LOOP_TOTAL_DURATION_SEC` | ループ全体が長く/短くなる |
| 各フェーズの長さを変える | `PHASE_*_RATIO` | 水銀、マーブル、蝶表示などの時間配分が変わる |
| 背景を静かにする | `JAPANESE_GARDEN_BG_BLEND`, `MOSS_INTENSITY`, `SKY_REFLECTION_INTENSITY` | 石・苔・空反射の存在感が下がる |
| 水面を目立たせる | `WATER_RIPPLE_ALPHA`, `WATER_RIPPLE_INTENSITY`, `WING_REFLECTION_BLEND` | 前面水膜と羽への反射が強くなる |
| 水銀相を目立たせる | `MERCURY_ALPHA`, `MERCURY_INTENSITY`, `MERCURY_SPECULAR_STRENGTH` | 鏡面液体の見え方が強くなる |
| マーブルを目立たせる | `MARBLE_ALPHA`, `MARBLE_INTENSITY` | 銀灰色の流体模様が強くなる |
| プリズム割れを目立たせる | `FRACTURE_ALPHA`, `FRACTURE_INTENSITY` | 細いクラック光が強くなる |
| 液晶色面を目立たせる | `CHROMATIC_CODE_ALPHA`, `CHROMATIC_CODE_INTENSITY` | 色の島・色帯が強くなる |
| 暖色を増やす | `FRACTURE_WARM_BLEND`, `CHROMATIC_CODE_WARM_ACCENT_BLEND`, `WARM_ACCENT_ALPHA` | amber/gold/coral が増える |
| マゼンタをさっと強める | `MAGENTA_ACCENT_BOOST`, `FRACTURE_MAGENTA_BLEND`, `CHROMATIC_CODE_MAGENTA_BLEND` | プリズム割れと液晶色面に鮮やかなマゼンタが増える |
| 瞬間的な分光フラッシュを強める | `PRISM_FLASH_INTENSITY`, `PRISM_FLASH_ALPHA`, `PRISM_FLASH_REFRACTION_BOOST` | 一瞬の強い白光と、その後の色分解感が増える |
| バリっと画面が割れる感じを強める | `SHATTER_OFFSET_PIXELS`, `SHATTER_GAP_WIDTH`, `SHATTER_EDGE_GLOW` | 4破片のズレ、黒い割れ目、プリズムエッジが強くなる |
| 蝶の青を強める | `recolor_strength`, `structural_shimmer_strength`, `cyan_highlight_band_strength` | 羽の青・シアン感が強くなる |

## Display / Paths

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `project_root` | プロジェクトルート | 通常変更不要 |
| `frame_dir` | PNG連番フレームの場所 | 読み込む素材フォルダが変わる |
| `docs_dir` | GIFなどの出力先 | 出力先フォルダが変わる |
| `width`, `height` | 内部レンダリング解像度 | LED想定サイズ。基本は128固定 |
| `scale` | PCプレビュー倍率 | 画面表示だけ大きくなる。内部解像度は変わらない |
| `fps` | PCプレビューFPS | 動きの滑らかさ/負荷が変わる |
| `gif_fps` | GIF出力FPS | GIFの滑らかさ/ファイルサイズが変わる |
| `frame_names` | フレーム再生順 | 羽ばたき順が変わる |

## Background / Japanese Garden Material

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `background` | 背景の基礎色 | 基本背景色が変わる |
| `background_max_brightness_ratio` | 背景輝度の上限 | 大きいほど背景が明るくなれる |
| `background_noise_strength` | 背景の青い気配 | 大きいほど背景に薄い揺らぎが出る |
| `BACKGROUND_STONE_COLOR` | 濡れた石/墨黒の色 | 背景の石っぽい基調色が変わる |
| `BACKGROUND_MOSS_COLOR` | 苔の深緑 | 苔にじみの色が変わる |
| `BACKGROUND_SKY_REFLECTION_COLOR` | 空の映り込み色 | 淡い空色反射の色が変わる |
| `MOSS_INTENSITY` | 苔にじみの強さ | 大きいほど緑の局所にじみが増える |
| `STONE_TEXTURE_INTENSITY` | 石のざらつき | 大きいほど濡れ石の凹凸感が出る |
| `SKY_REFLECTION_INTENSITY` | 空色反射 | 大きいほど淡い青い反射線が増える |
| `JAPANESE_GARDEN_BG_BLEND` | 庭園素材背景の混合量 | 大きいほど黒背景から石/苔/空反射へ寄る |

## Water Ripple / Front Membrane

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_WATER_RIPPLE_OVERLAY` | 水面揺れレイヤーON/OFF | `False` で前面水膜と羽反射を消す |
| `WATER_RIPPLE_PRESET` | 水面プリセット名 | 現状は参照用。個別値が実際の調整ノブ |
| `WATER_RIPPLE_SPEED` | 水面の流れ速度 | 大きいほど反射模様が速く動く |
| `WATER_RIPPLE_SCALE` | 水面模様の細かさ | 大きいほど線間隔が細かくなる |
| `WATER_RIPPLE_INTENSITY` | 水面反射の明るさ | 大きいほど銀白の線が強くなる |
| `WATER_RIPPLE_ALPHA` | 前面水膜の透明度 | 大きいほど画面前の水膜が濃くなる |
| `WATER_RIPPLE_LINE_THICKNESS` | 水面反射線の太さ | 大きいほど128x128でも線が見えやすい |
| `WATER_RIPPLE_COLOR` | 水面反射色 | 銀/青/白の色味が変わる |
| `WATER_RIPPLE_SECONDARY_SPEED` | 副波の速度 | 干渉する細かい動きが変わる |
| `WATER_RIPPLE_SECONDARY_SCALE` | 副波の細かさ | 大きいほど副波が細かくなる |
| `WATER_RIPPLE_SECONDARY_INTENSITY` | 副波の強さ | 大きいほど複雑な水面感になる |
| `WATER_SURFACE_DISTORTION_STRENGTH` | 水面の歪み量 | 大きいほど線がゆがむ |
| `WING_REFLECTION_BLEND` | 羽表面への水面反射量 | 大きいほど羽に水面光が映る |
| `BACKGROUND_WATER_AMBIENCE` | 背景側の水気 | 大きいほど背景にも水の気配が出る |
| `LIGHT_DIRECTION_MODE` | 光の向きの解釈 | `"front"` で手前からの投影感を保つ |

## Flap Driven Water

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_FLAP_DRIVEN_WATER` | 羽ばたき連動ON/OFF | `False` で水面が羽ばたきに反応しなくなる |
| `FLAP_TO_RIPPLE_INTENSITY` | 羽ばたきが水面明るさへ与える量 | 大きいほど羽動作時に反射が強まる |
| `FLAP_TO_RIPPLE_ALPHA` | 羽ばたきが前面水膜へ与える量 | 大きいほど羽動作時に水膜が濃くなる |
| `FLAP_TO_DISTORTION` | 羽ばたきが歪みへ与える量 | 大きいほど羽動作時に水面が歪む |
| `FLAP_TO_FLOW_SHIFT` | 羽ばたきによる模様シフト | 大きいほど反射模様が押される |
| `FLAP_RESPONSE_SMOOTHING` | 反応のなめらかさ | 大きいほど速度変化に反応しやすい |
| `FLAP_RESPONSE_DECAY` | 反応の残り方 | 大きいほど反応が残りやすい |
| `FLAP_RESPONSE_DELAY_SEC` | 反応の遅れ | 大きいほど羽ばたき後に遅れて水面が反応する |

## Loop Phases

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `LOOP_TOTAL_DURATION_SEC` | ループ全体の秒数 | 全フェーズがまとめて長く/短くなる |
| `PHASE_WATER_ONLY_RATIO` | 庭園背景だけの比率 | 最初の静かな時間が長くなる |
| `PHASE_MERCURY_RATIO` | 水銀鏡面相の比率 | 液体鏡面だけを見る時間が長くなる |
| `PHASE_MERCURY_TO_MARBLE_RATIO` | 水銀からマーブルへの遷移比率 | 鏡面が崩れる過程が長くなる |
| `PHASE_MARBLE_BIRTH_RATIO` | マーブル安定表示の比率 | 蝶前のマーブル時間が長くなる |
| `PHASE_MARBLE_TO_BUTTERFLY_RATIO` | 蝶出現の比率 | 蝶が形成される時間が長くなる |
| `PHASE_VISIBLE_RATIO` | 蝶が最も見える比率 | 羽ばたき鑑賞時間が長くなる |
| `PHASE_BUTTERFLY_TO_MARBLE_RATIO` | 蝶消失の比率 | 蝶がほどける時間が長くなる |
| `PHASE_MARBLE_FADE_RATIO` | マーブルから水銀/背景へ戻る比率 | 終盤の溶け戻りが長くなる |
| `PHASE_EMERGENCE_RATIO` | 旧構成用の互換値 | 現在の8フェーズ構成では基本触らない |
| `PHASE_DISSOLUTION_RATIO` | 旧構成用の互換値 | 現在の8フェーズ構成では基本触らない |
| `PHASE_BACK_TO_WATER_RATIO` | 旧構成用の互換値 | 現在の8フェーズ構成では基本触らない |

## Butterfly Emergence / Dissolution

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_BUTTERFLY_EMERGENCE` | 蝶の出現/消失制御ON/OFF | `False` で蝶フェード制御を無効化 |
| `EMERGENCE_NOISE_SCALE` | 出現マスクの模様細かさ | 大きいほど出現ムラが細かくなる |
| `EMERGENCE_THRESHOLD_SOFTNESS` | 出現境界の柔らかさ | 大きいほどフェードが柔らかい |
| `EMERGENCE_EDGE_FIRST` | 輪郭先行の強さ | 大きいほど輪郭が先に見える |
| `COLOR_REVEAL_DELAY` | 青色が出る遅れ | 大きいほど青が後から乗る |
| `DISSOLUTION_WATER_BLEND` | 消失時に水/銀へ溶ける量 | 大きいほど青が銀色へ戻る |
| `WATER_ONLY_RIPPLE_INTENSITY` | 蝶がいない時の水面強度 | 大きいほど序盤/終盤の水面が強い |
| `VISIBLE_BUTTERFLY_RIPPLE_INTENSITY` | 蝶表示中の水面強度 | 大きいほど蝶表示中も水面が強い |

## Mercury Mirror Liquid

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_MERCURY_PHASE` | 水銀相ON/OFF | `False` で液体鏡面を消す |
| `MERCURY_BASE_COLOR` | 水銀の基礎銀色 | 金属面の中間色が変わる |
| `MERCURY_HIGHLIGHT_COLOR` | 鏡面ハイライト色 | 明るい反射の色が変わる |
| `MERCURY_SHADOW_COLOR` | 黒銀の陰影色 | 暗部の金属感が変わる |
| `MERCURY_REFLECTION_COLOR` | 映り込み色 | 淡い空色/青みの反射が変わる |
| `MERCURY_INTENSITY` | 水銀色の強さ | 大きいほど金属面が明るく強い |
| `MERCURY_ALPHA` | 水銀レイヤー透明度 | 大きいほど鏡面膜が濃くなる |
| `MERCURY_SMOOTHNESS` | 鏡面の滑らかさ | 大きいほどぬるっと滑らかになる |
| `MERCURY_FLOW_SPEED` | 水銀の流れ速度 | 大きいほど鏡面が速くたゆたう |
| `MERCURY_DISTORTION_STRENGTH` | 鏡面の変形量 | 大きいほど面が大きく歪む |
| `MERCURY_SPECULAR_STRENGTH` | 銀白ハイライト | 大きいほど鏡面の反射が強い |
| `MERCURY_TO_MARBLE_BLEND` | 水銀からマーブルへの崩れ | 大きいほど鏡面に筋が出てマーブルへ寄る |

## Marble Transition

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_MARBLE_TRANSITION` | マーブル相ON/OFF | `False` で銀灰マーブルを消す |
| `MARBLE_SCALE` | マーブル筋の細かさ | 大きいほど筋が細かくなる |
| `MARBLE_SPEED` | マーブルの流れ速度 | 大きいほど模様が速く流れる |
| `MARBLE_WARP_STRENGTH` | マーブルの歪み | 大きいほど流体的にうねる |
| `MARBLE_INTENSITY` | マーブル色の強さ | 大きいほど銀灰色が明るくなる |
| `MARBLE_ALPHA` | マーブル透明度 | 大きいほどマーブルが濃く出る |
| `MARBLE_COLOR` | マーブルの主色 | 銀/灰/白の色味が変わる |
| `MARBLE_SECONDARY_SCALE` | 副マーブル模様の細かさ | 大きいほど複雑な筋になる |
| `MARBLE_SECONDARY_SPEED` | 副マーブル模様の速度 | 大きいほど細かい流れが動く |
| `MARBLE_TO_BUTTERFLY_ATTRACTION` | 蝶形への収束 | 大きいほどマーブルが蝶シルエットへ寄る |
| `MARBLE_EDGE_REVEAL` | 輪郭の出やすさ | 大きいほど輪郭/端が先に見える |
| `MARBLE_COLOR_REVEAL_DELAY` | 青色出現の遅れ | 大きいほど青い蝶色が後から出る |
| `BUTTERFLY_TO_MARBLE_DISSOLVE` | 蝶からマーブルへの崩れ | 大きいほど蝶が銀灰マーブルへ戻る |
| `MARBLE_FADE_OUT` | マーブル終盤フェード | 大きいほど終盤でマーブルが消えやすい |

## Fracture / Prism Crack

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_FRACTURE_LAYER` | プリズム割れON/OFF | `False` で細いクラック光を消す |
| `FRACTURE_INTENSITY` | クラック色の強さ | 大きいほど鮮やかに光る |
| `FRACTURE_ALPHA` | クラック透明度 | 大きいほど線が濃く出る |
| `FRACTURE_LINE_THICKNESS` | クラック線の太さ | 大きいほど128x128で見えやすい |
| `FRACTURE_SCALE` | クラック間隔 | 大きいほどクラックが細かくなる |
| `FRACTURE_COLOR_PALETTE` | クラック寒色パレット | cyan/blue/violet/silver の色味が変わる |
| `FRACTURE_EMERGENCE_BOOST` | 出現時のクラック増幅 | 大きいほど蝶出現時に強い |
| `FRACTURE_DISSOLUTION_BOOST` | 消失時のクラック増幅 | 大きいほど蝶消失時に強い |
| `FRACTURE_VISIBLE_DECAY` | 蝶表示中の残り | 大きいほど蝶表示中にも線が残る |
| `FRACTURE_ATTRACTION_TO_BUTTERFLY` | 蝶形への引き寄せ | 大きいほど羽/輪郭に寄る |
| `FRACTURE_ANIMATION_SPEED` | クラックの動き速度 | 大きいほど線が動く |
| `FRACTURE_BLEND_MODE` | 合成方法 | `"screen"` は自然、`"add"` は強め、`"lighten"` は控えめ |
| `FRACTURE_EDGE_BIAS` | 輪郭寄りの強さ | 大きいほど蝶輪郭や境界に出る |

## Chromatic Code Marble

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_CHROMATIC_CODE_LAYER` | 色面レイヤーON/OFF | `False` で液晶発色層の色面を消す |
| `CHROMATIC_CODE_INTENSITY` | 色面の発色強度 | 大きいほど鮮やかになる |
| `CHROMATIC_CODE_ALPHA` | 色面の透明度 | 大きいほど色の島が濃く出る |
| `CHROMATIC_CODE_SCALE` | マーブル流れの大きさ | 大きいほど色帯が細かく動く |
| `CHROMATIC_CODE_CELL_SCALE` | セル状領域の細かさ | 大きいほどセルが細かくなる。128では上げすぎ注意 |
| `CHROMATIC_CODE_DRIFT_SPEED` | 色面の漂い速度 | 大きいほどゆらゆら動く速度が上がる |
| `CHROMATIC_CODE_WARP_STRENGTH` | 色面の溶け具合 | 大きいほどセル境界が流体的に崩れる |
| `CHROMATIC_CODE_COLOR_PALETTE` | 色面の寒色パレット | cyan/electric blue/violet/silver/magenta の色味が変わる |
| `CHROMATIC_CODE_WARM_ACCENT_BLEND` | 色面内の暖色量 | 大きいほど amber/gold/coral が混ざる |
| `CHROMATIC_CODE_EDGE_BLEND` | セル境界の強さ | 大きいほど色領域の境界が見える |
| `CHROMATIC_CODE_ATTRACTION_TO_BUTTERFLY` | 蝶形への引き寄せ | 大きいほど色面が羽/輪郭に寄る |
| `CHROMATIC_CODE_IN_MERCURY_TO_MARBLE` | 水銀からマーブル時の出方 | 大きいほどこのフェーズで色面が強い |
| `CHROMATIC_CODE_IN_MARBLE_BIRTH` | マーブル誕生時の出方 | 大きいほど蝶前の色面が強い |
| `CHROMATIC_CODE_IN_EMERGENCE` | 蝶出現時の出方 | 大きいほど蝶形成時に色面が強い |
| `CHROMATIC_CODE_IN_VISIBLE` | 蝶表示中の残り | 大きいほど蝶表示中にも色面が残る |
| `CHROMATIC_CODE_IN_DISSOLUTION` | 蝶消失時の出方 | 大きいほど蝶がほどける時に色面が強い |

## Warm Accents

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_WARM_ACCENTS` | 暖色アクセントON/OFF | `False` で amber/gold/coral を消す |
| `WARM_ACCENT_PALETTE` | 暖色パレット | amber/gold/orange/coral の色味が変わる |
| `WARM_ACCENT_INTENSITY` | 暖色の発色強度 | 大きいほど暖色が鮮やかになる |
| `WARM_ACCENT_ALPHA` | 暖色透明度 | 大きいほど暖色が濃く出る |
| `FRACTURE_WARM_BLEND` | クラック内の暖色量 | 大きいほどクラックに暖色が混ざる |
| `MARBLE_WARM_BLEND` | マーブル内の暖色量 | 大きいほど銀灰マーブルに暖色が混ざる |
| `WING_WARM_HIGHLIGHT_BLEND` | 羽表面の暖色反射 | 大きいほど羽に暖色ハイライトが乗る |
| `WARM_ACCENT_IN_EMERGENCE` | 出現時の暖色量 | 大きいほど蝶出現時に暖色が出る |
| `WARM_ACCENT_IN_VISIBLE` | 蝶表示中の暖色量 | 大きいほど表示中にも暖色が残る |
| `WARM_ACCENT_IN_DISSOLUTION` | 消失時の暖色量 | 大きいほど蝶消失時に暖色が出る |

## Magenta Quick Accent

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_MAGENTA_ACCENT` | マゼンタ強調ON/OFF | `False` で専用マゼンタ増幅を止める |
| `MAGENTA_ACCENT_COLOR` | 専用マゼンタ色 | 鮮やかなピンク/紫の色味が変わる |
| `MAGENTA_ACCENT_BOOST` | マゼンタ一発ブースト | 大きいほどプリズム割れと液晶色面のマゼンタが同時に強まる |
| `FRACTURE_MAGENTA_BLEND` | クラック線側のマゼンタ量 | 大きいほど細いプリズム割れにマゼンタが出る |
| `CHROMATIC_CODE_MAGENTA_BLEND` | 色面側のマゼンタ量 | 大きいほど液晶色面の島や帯にマゼンタが出る |
| `MAGENTA_ACCENT_IN_VISIBLE` | 蝶表示中のマゼンタ残り | 大きいほど蝶表示中にもマゼンタが残る |
| `MAGENTA_ACCENT_IN_TRANSITION` | 変形中のマゼンタ量 | 大きいほど出現/消失/マーブル遷移中にマゼンタが出る |

## Prism Flash

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_PRISM_FLASH` | 瞬間フラッシュON/OFF | `False` で白い入射光パルスを消す |
| `PRISM_FLASH_INTENSITY` | フラッシュの明るさ | 大きいほど瞬間的な白光が強い |
| `PRISM_FLASH_ALPHA` | フラッシュの透明度 | 大きいほど光帯が濃く出る |
| `PRISM_FLASH_COLOR` | 入射光の色 | 白/青白など光の色味が変わる |
| `PRISM_FLASH_WIDTH` | 光帯の幅 | 大きいほど広い帯で光る |
| `PRISM_FLASH_REFRACTION_BOOST` | 分光ブースト | 大きいほどフラッシュ時にクラック/色面が強く分光する |
| `PRISM_FLASH_FADE_SPEED` | フラッシュ帯の揺れ | 大きいほど光帯位置の変化が速くなる |
| `PRISM_LAYER_FRONTMOST` | プリズム層の合成順 | `True` で水面より手前に出て、割れた液晶感が強くなる |

## Shatter Transition

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `ENABLE_SHATTER_TRANSITION` | 4破片割れON/OFF | `False` でバリっと割れる演出を消す |
| `SHATTER_OFFSET_PIXELS` | 破片のズレ幅 | 大きいほど4つの破片が離れる |
| `SHATTER_GAP_WIDTH` | 割れ目の太さ | 大きいほど黒い隙間が太くなる |
| `SHATTER_EDGE_GLOW` | 割れ目の発光 | 大きいほどシアン/マゼンタのエッジが強い |
| `SHATTER_PRISM_COLOR_BLEND` | 割れ目のプリズム色量 | 大きいほど白ではなく色分解した割れ目になる |
| `SHATTER_HIT_FLASH` | 割れた瞬間の白光 | 大きいほど「バリ！」の瞬間光が強い |
| `SHATTER_JITTER_PIXELS` | 瞬間振動 | 大きいほど破片が割れた瞬間に震える |
| `SHATTER_DARKEN` | 破片隙間の暗さ | 大きいほど割れた後の黒い隙間が目立つ |
| `SHATTER_LEAK_ALPHA` | 液晶漏れ色面の透明度 | 大きいほど破片側からにじむ発色が濃くなる |
| `SHATTER_LEAK_INTENSITY` | 液晶漏れ色面の明るさ | 大きいほどシアン/マゼンタ/紫の漏れ光が強い |
| `SHATTER_LEAK_SPREAD` | 液晶漏れの広がり | 大きいほど割れ線の周囲へ色面が広がる |
| `SHATTER_CRACK_EROSION` | 割れ目の崩れ具合 | 大きいほど綺麗な線ではなく欠けた境界になる |
| `SHATTER_CRACK_SPREAD_PIXELS` | 割れ目の拡張幅 | 大きいほど割れ目が時間とともに太く広がる |
| `SHATTER_ASYMMETRY` | 割れ方の偏り | 大きいほど中心や割れ線がずれて不均一になる |
| `SHATTER_BRANCH_SPLIT` | 枝割れの出方 | 大きいほど小さい破片や斜めの枝割れが入りやすい |
| `SHATTER_UNEVEN_OFFSET` | 破片移動量のばらつき | 大きいほど破片ごとのズレ方が不揃いになる |
| `SHATTER_RADIAL_BURST` | 放射状の割れ感 | 大きいほど衝撃点から外へ走る不均一な割れになる |
| `SHATTER_GLASS_HARDNESS` | 硬質な割れ感 | 大きいほど波打つ線ではなく短く鋭い亀裂になる |
| `SHATTER_IMPACT_RING` | 衝撃点の傷 | 大きいほど中心に硬い打撃痕が出る |
| `SHATTER_BEVEL_SHADOW` | 破片エッジの陰影 | 大きいほど割れた面の影と銀白ハイライトが強くなる |
| `SHATTER_SPIDERWEB_INTENSITY` | 蜘蛛の巣状の割れ | 大きいほど衝撃点の周囲にリング状の亀裂が増える |
| `SHATTER_WEB_RING_SPACING` | 蜘蛛の巣リング間隔 | 大きいほどリング亀裂の間隔が広がる |
| `SHATTER_WEB_IRREGULARITY` | リング亀裂の歪み | 大きいほど完全な円ではなく欠けた不規則な割れになる |
| `SHATTER_WEB_LOPSIDEDNESS` | リングの偏心 | 大きいほどリングが中心からずれて歪む |
| `SHATTER_WEB_MISSING_ARCS` | 欠けたリング量 | 大きいほどリングの一部が抜けて不均質になる |
| `SHATTER_FRAME_EXIT_DRIFT` | 破片の画面外移動 | 大きいほど後半に破片が不均一にフレーム外へ逃げる |
| `SHATTER_FRAGMENT_TUMBLE` | 破片の回転崩れ | 大きいほど後半に破片ごとの回転差が強くなる |
| `SHATTER_OUTER_CRACK_THICKNESS` | 外側の割れ目の太さ | 大きいほど中心から離れた割れ目が太くなる |
| `SHATTER_CENTER_MICRO_CRACKS` | 中心の細かい亀裂 | 大きいほど衝撃点付近に短く細い割れが増える |
| `SHATTER_CRACK_RESIDUE_AFTER_EXIT` | 破片退出後の割れ残り | 小さいほど破片がフレームアウトする時に固定クラックが消える |

## Butterfly Color / Shader

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `use_shader` | コード着色ON/OFF | `False` でPNG寄りの見た目になる |
| `wing_color_mode` | 羽色の方式 | `"source"` は元画像、`"recolor"` はコード再着色 |
| `recolor_strength` | 再着色の強さ | 大きいほどコードの青グラデーションへ寄る |
| `wing_gradient_dark` | 羽の暗部色 | 深い青の色味が変わる |
| `wing_gradient_mid` | 羽の中間色 | 主体の青が変わる |
| `wing_gradient_light` | 羽の明部色 | シアンハイライトが変わる |
| `structural_shimmer_strength` | 構造色っぽい揺らぎ | 大きいほど羽のシアン輝きが増える |
| `structural_shimmer_color` | シマー色 | 構造色ハイライトの色が変わる |
| `cyan_highlight_band_strength` | 羽内部のシアン帯 | 大きいほど羽内側の明るい帯が出る |
| `pose_color_profiles` | ポーズ別の色/明るさ | open/closed などの明暗と色味が変わる |

## Flap Timing / Pose Shape / Natural Motion

| パラメータ | 役割 | 大きく/変更すると |
| --- | --- | --- |
| `frame_hold_seconds` | 各羽ばたきフレームの表示時間 | 各ポーズの滞在時間が変わる |
| `pose_width_ratios` | 各ポーズの横幅 | closed などを細く見せられる |
| `drift_x_amplitude` | 左右漂い幅 | 大きいほど左右に揺れる |
| `drift_y_amplitude` | 上下漂い幅 | 大きいほど上下に漂う |
| `drift_x_period_seconds` | 左右漂い周期 | 大きいほどゆっくり左右に揺れる |
| `drift_y_period_seconds` | 上下漂い周期 | 大きいほどゆっくり上下に漂う |
| `flap_bob_amplitude` | 羽ばたき連動の上下 | 大きいほど羽ばたきで体が上下する |
| `rotation_amplitude_degrees` | 回転揺れ幅 | 大きいほど体が傾く |
| `rotation_period_seconds` | 回転揺れ周期 | 大きいほどゆっくり回転する |
| `flap_brightness_strength` | 羽ばたき明暗変化 | 大きいほど開閉で明暗差が出る |
| `asymmetry_strength` | 左右差 | 大きいほど完全対称を崩す |
| `highlight_drift_strength` | ハイライト移動 | 大きいほど羽の輝き位置が動く |

## Presets

| プリセット | 意味 |
| --- | --- |
| `subtle` | 水面をかなり控えめにする参考値 |
| `ethereal` | 幻想感を少し出す参考値 |
| `silver_caustics` | 銀色の水面反射を強める参考値 |
| `visibility_check` | 128x128/GIFで水面を見えやすくする確認用 |
