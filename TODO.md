# 新增内容清单

以现有队伍（丝柯克 / 爱可菲 / 芙宁娜 / 沃雅妮莎）为核心挑选，按优先级排列。每完成一项，把 `[ ]` 改成 `[x]`，并在行尾写上完成日期。

**“完成”的标准**（按 [EXTENDING.md](EXTENDING.md) 的验收清单）：已在 `extensions/builtins.py` 注册，`validation.py` 不再有 TODO，测试通过，机制文档已重新生成（`scripts/generate_mechanism_docs.py`）；角色还要补齐 `battle_timings.json` 里的帧数据，能用于按帧战斗。

骨架生成：`python scripts/new_extension.py <character|weapon|artifact> <上游键> --register`

## 已有内容（参考）

- [x] 角色：爱可菲 `escoffier`、丝柯克 `skirk`、芙宁娜 `furina`、沃雅妮莎 `vodyanitsa`
- [x] 武器：香韵奏者 `symphonistofscents`、苍耀 `azurelight`、静水流涌之辉 `splendoroftranquilwaters`、西风剑 `favoniussword`、讨龙英杰谭 `thrillingtalesofdragonslayers`
- [x] 圣遗物：黄金剧团 `goldentroupe`、深廊终曲 `finaleofthedeepgalleries`、千岩牢固 `tenacityofthemillelith`、烬城勇者绘卷 `scrolloftheheroofcindercity`

## P0：冰水 / 冻结队常用队友

### 角色

- [x] 申鹤 `shenhe`（2026-11-19）
- [x] 茜特菈莉 `citlali`（2026-11-19）
- [x] 夜兰 `yelan`（2026-11-19）
- [x] 行秋 `xingqiu`（2026-11-19）
- [x] 枫原万叶 `kaedeharakazuha`（2026-11-19）

### 武器

- [x] 息灾 `calamityqueller`（申鹤，2026-11-19）
- [x] 祭星者之望 `starcallerswatch`（茜特菈莉，2026-11-19）
- [x] 若水 `aquasimulacra`（夜兰，2026-11-19）
- [x] 祭礼剑 `sacrificialsword`（行秋，2026-11-19）
- [x] 苍古自由之誓 `freedomsworn`（万叶，2026-11-19）

### 圣遗物

- [x] 冰风迷途的勇士 `blizzardstrayer`（2026-11-19）
- [x] 昔日宗室之仪 `noblesseoblige`（2026-11-19）
- [x] 翠绿之影 `viridescentvenerer`（2026-11-19）
- [x] 绝缘之旗印 `emblemofseveredfate`（2026-11-20）
- [x] 沉沦之心 `heartofdepth`（2026-11-20）

### 引擎能力

- [x] 按帧战斗自动产生「夜魂迸发」（队伍有纳塔角色时，元素伤害触发，18/12/9 秒冷却）（2026-11-20；`BattleRequest.auto_nightsoul_burst` 可关闭）

## P1：星反应（星扩散 / 星超导，配合沃雅妮莎）

### 角色

- [x] 奥黛塔 `odette`（2026-11-20）
- [x] 桑多涅 `sandrone`（2026-11-20）
- [x] 薇斯纳 `vesna`（2026-11-20）
- [x] 法尔伽 `varka`（2026-11-20）
- [x] 砂糖 `sucrose`（2026-11-20）

### 武器

- [x] 漩流颂歌 `hymnofthemaelstrom`（2026-11-20）
- [x] 蝶变 `beyondthechrysalis`（2026-11-20）
- [x] 超越之匙 `ateaspoonoftranscendence`（2026-11-20）
- [x] 星鹫赤羽 `astralvulturescrimsonplumage`（2026-11-20）
- [x] 寝正月初晴 `sunnymorningsleepin`（2026-11-20）

### 圣遗物

- [x] 血红之证 `scarletproof`（2026-11-20）
- [x] 影中沉凝的幻灭 `disenchantmentindeepshadow`（2026-11-20）
- [x] 天之美赐 `celestialgift`（2026-11-20）
- [x] 昔时之歌 `songofdayspast`（2026-11-20）

## P2：通用武器

- [x] 雾切之回光 `mistsplitterreforged`（2026-11-20）
- [x] 灰河渡手 `fleuvecendreferryman`（2026-11-20）
- [x] 狼牙 `wolffang`（2026-11-20）
- [x] 西风长枪 `favoniuslance`（2026-11-20）
- [x] 西风秘典 `favoniuscodex`（2026-11-20）
- [x] 祭礼残章 `sacrificialfragments`（2026-11-20）
- [x] 流浪乐章 `thewidsith`（2026-11-20）
- [x] 试作金珀 `prototypeamber`（2026-11-20）

## P3：经典队伍（可与 gcsim 对照）

对照队伍：永冻（神里绫华 / 申鹤 / 枫原万叶 / 珊瑚宫心海）、国家队（香菱 / 班尼特 / 行秋 / 砂糖）、丝柯克队（丝柯克 / 爱可菲 / 芙宁娜 / 茜特菈莉，均已实现）。三队角色 gcsim 都有，可用相同配装和手法对比。

### 角色

- [x] 神里绫华 `kamisatoayaka`（2026-11-21）
- [x] 珊瑚宫心海 `sangonomiyakokomi`（2026-11-21）
- [x] 香菱 `xiangling`（2026-11-21）
- [x] 班尼特 `bennett`（2026-11-21）

### 武器

- [x] 不灭月华 `everlastingmoonglow`（心海，2026-11-21）
- [x] 「渔获」 `thecatch`（香菱，2026-11-21）
- [x] 天空之刃 `skywardblade`（班尼特，2026-11-21）

### 圣遗物

- [x] 海染砗磲 `oceanhuedclam`（2026-11-21）
- [x] 炽烈的炎之魔女 `crimsonwitchofflames`（2026-11-21）
- [x] 角斗士的终幕礼 `gladiatorsfinale`（2026-11-21）

### gcsim 对照

- [x] 丝柯克队与 gcsim 对照（相同配装、手法，比较各角色伤害与能量），记录并修复差异（2026-11-21：总伤差 +0.2%）
- [x] 永冻队与 gcsim 对照（2026-11-21：总伤差 +0.35%）
- [x] 国家队与 gcsim 对照（2026-11-21：香菱、班尼特一致；第 596 帧同帧结算顺序不同导致行秋、砂糖的反应链分叉）
- [x] 法尔伽队（法尔伽 / 砂糖 / 班尼特 / 夜兰）与 gcsim 对照（2026-11-21：+0.3%）
- [x] 星烁队（奥黛塔 / 桑多涅 / 万叶 / 茜特菈莉）与 gcsim 对照（2026-11-21：总伤一致）
- [x] 其余四队全员 6 命与 gcsim 对照（2026-11-21：总伤差均在 ±1.1% 内；国家队本身即 6 命）
